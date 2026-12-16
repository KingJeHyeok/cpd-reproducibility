"""Tune, evaluate and stage H1 on DEV. This entry point has no TEST mode."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

if __package__:
    from . import harness as h, h1_methods as methods, selim_audit
else:
    import harness as h
    import h1_methods as methods
    import selim_audit


LABEL = "DEV, development; not confirmatory"
OUTPUT = h.HERE / "out" / "h1_dev_results.json"
LOG = h.HERE / "h1_dev_log.md"
SOURCE = h.PREFIX + "h1_methods.py"


def json_file(path, obj, *, pretty=True, final_newline=True, staging=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = (staging or path.parent) / (path.name + ".tmp")
    try:
        content = json.dumps(obj, indent=2 if pretty else None, allow_nan=False)
        temporary.write_bytes((content + ("\n" if final_newline else "")).encode("utf-8"))
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def normalized_sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load_dev():
    p1b = json.loads((h.ROOT / h.P1B).read_bytes())
    families, envelope = h._attack_families(json.loads((h.ROOT / h.FAMILY_MANIFEST).read_bytes()), "DEV",
                                           include_envelope=True)
    conditions = json.loads((h.ROOT / h.H1_CONDITIONS["DEV"]).read_bytes())
    if set(conditions) != set(p1b["evtol"]["cells"]["DEV"]) or h.TEST_CELLS.intersection(conditions):
        raise h.EvaluationError("H1 DEV condition inventory differs from P1b")
    return h._load_evtol(p1b, "DEV", h.load_h1_conditions(conditions, "DEV")), families, envelope



REVIEW = "## A6–A9 pre-freeze review"
PRE_REVIEW_COMMIT = "fbfaacc"


@dataclass(frozen=True)
class Record:
    copy: h.H1Copy
    features: methods.Features
    position: int
    in_envelope: bool


def historical_results():
    return json.loads(h._git("show", f"{PRE_REVIEW_COMMIT}:{h.PREFIX}out/h1_dev_results.json"))


class DevData:
    def __init__(self, *, original=False, inputs=None):
        self.dev, self.families, self.envelope = inputs if inputs is not None else load_dev()
        self.groups = h.h1_dev_groups(self.dev)
        self.original = original
        self.fleet = self.groups["fit"] + (self.groups["selection"] if original else ())
        self.features = {(m.cell, m.index): methods.extract(m.segment)
                         for missions in self.dev.values() for m in missions}
        self.records, self.audit = {}, {}
        self.counts = {}
        for cell, missions in self.dev.items():
            self.counts[cell] = h.h1_population_counts(missions, "DEV", self.envelope)
            positions = {m.index: j for j, m in enumerate(missions)}
            by_mission = []
            in_envelope = False
            for copy in h.iter_h1_copies(missions, self.families, split="DEV", envelope=self.envelope,
                                         population="original" if original else "full", restore=not original):
                m = copy.mission
                if copy.family is None:
                    in_envelope = h.h1_inside_envelope(m.segment, self.envelope)
                    by_mission.append([])
                else:
                    h.h1_copy_audit(self.audit, copy)
                    if cell not in self.groups["selection"]:
                        continue
                feature = self.feature(m) if copy.family is None else methods.extract(m.segment)
                by_mission[-1].append(Record(copy, feature, positions[m.index], in_envelope or original))
            self.records[cell] = by_mission

    def feature(self, mission):
        return self.features[mission.cell, mission.index]

    def context(self, mission, history, fleet):
        return h.H1Context(mission.cell, mission.index, mission.chamber_setpoint_c,
                           history, fleet, mission.flight_conditions)

    def records_for(self, cell, tuning):
        return [r for grid in self.records[cell] for r in grid
                if not tuning or (r.in_envelope and r.copy.severity in (None, .5))]

    def training(self):
        """Use W-qualified calibration-cell missions outside the scored clean grid."""
        keys, rows = [], []
        for cell in self.groups["calibration"]:
            missions = self.dev[cell]
            sampled = {grid[0].position for grid in self.records[cell]}
            positions = [j for j in range(h.H1_HISTORY_WINDOW, len(missions)) if j not in sampled]
            values = self.forest_values(cell)
            for j in positions[:40]:
                keys.append([cell, missions[j].index])
                standardizer = methods.forest_standardizer(values[j - h.H1_HISTORY_WINDOW:j])
                rows.append(methods.forest_standardize(values[j], *standardizer))
        return keys, np.stack(rows)

    def forest_values(self, cell):
        return np.stack([methods.forest_features(self.feature(m), m.flight_conditions) for m in self.dev[cell]])


def forest_matrix(data, cell, records):
    if data.original:
        return np.stack([r.features.summary for r in records])
    history = data.forest_values(cell)
    values, position = [], -1
    for record in records:
        j = record.position
        if j != position:
            standardizer = methods.forest_standardizer(history[max(0, j - h.H1_HISTORY_WINDOW):j])
            position = j
        feature = methods.forest_features(record.features, record.copy.mission.flight_conditions)
        values.append(methods.forest_standardize(feature, *standardizer))
    return np.stack(values)


def raw_retrieval(data, params, cell, records, fleet):
    detector = methods.Retrieval(params, data.feature)
    missions = data.dev[cell]
    historic = []
    current = []
    for j, mission in enumerate(missions):
        ctx = data.context(mission, missions[:j], fleet)
        historic.append(detector.raw_components(data.feature(mission), ctx))
    position = -1
    for record in records:
        if record.position != position:
            position = record.position
            ctx = data.context(missions[position], missions[:position], fleet)
        current.append(historic[position] if record.copy.family is None
                       else detector.raw_components(record.features, ctx))
    return np.stack(historic), np.stack(current)


def rank_retrieval(params, history, current, positions):
    detector = methods.Retrieval(params)
    settings = params.get("per_cell_calibration")
    rank_components = settings is not None or bool(params.get("calibration"))
    if rank_components:
        weight = settings["component_tail"] if settings else 0.
        historical = np.zeros_like(history)
        for j in range(1, min(h.H1_HISTORY_WINDOW, len(history))):
            historical[j] = methods.fixed_rank(history[j], history[:j], weight=weight)
        w = h.H1_HISTORY_WINDOW
        if len(history) > w:
            windows = np.lib.stride_tricks.sliding_window_view(history[:-1], w, axis=0).transpose(2, 0, 1)
            historical[w:] = methods.fixed_rank(history[w:], windows, weight=weight)
        windows = history[positions[None, :] - np.arange(w, 0, -1)[:, None]]
        current = methods.fixed_rank(current, windows, weight=weight)
        history = historical
    combine = detector.aggregate_batch
    previous = combine(history)[positions[None, :] - np.arange(h.H1_HISTORY_WINDOW, 0, -1)[:, None]]
    return methods.fixed_rank(combine(current), previous, weight=settings["mission_tail"] if settings else 0.,
                              upper=methods.RANK_CEILING if rank_components else None)


class Evaluator:
    def __init__(self, data, *, tuning=False):
        self.data = data
        cells = sorted(set(data.dev) - set(data.groups["fit"])) if tuning else sorted(data.dev)
        self.records = {cell: data.records_for(cell, tuning) for cell in cells}
        self.positions = {cell: np.asarray([r.position for r in recs]) for cell, recs in self.records.items()}
        self.forest_matrices = {}
        self.raw = {}
        self.training = None

    def score(self, params, artifact=None, *, delays=False):
        data = self.data
        name = params.get("method", "B1")
        if name == "B5":
            if not self.forest_matrices:
                self.forest_matrices = {cell: forest_matrix(data, cell, r) for cell, r in self.records.items()}
            if artifact is None:
                if self.training is None:
                    self.training = data.training()
                forest = methods.IsolationForest(params, self.training[1])
            else:
                forest = methods.IsolationForest.__new__(methods.IsolationForest)
                forest.normalizer, forest.trees = artifact["normalizer"], artifact["trees"]
            return {c: forest.score_batch(x) for c, x in self.forest_matrices.items()}, {}, forest
        if name == "B1":
            return {c: np.zeros(len(r)) for c, r in self.records.items()}, {}, None
        if name == "B4":
            return self.ekf(params, delays=delays)
        if not data.original:
            key = json.dumps({k: v for k, v in params.items() if k not in
                              {"combine", "calibration", "per_cell_calibration", "fixed_rank", "method"}}, sort_keys=True)
            if key not in self.raw:
                self.raw[key] = {
                    cell: raw_retrieval(data, params, cell, records, self.fleet(params, cell))
                    for cell, records in self.records.items()
                }
            return {cell: rank_retrieval(params, *raw, self.positions[cell])
                    for cell, raw in self.raw[key].items()}, {}, None
        detector = methods.Retrieval(params, data.feature)
        return {cell: np.array([detector.score(r.features, data.context(r.copy.mission, r.copy.history,
                                                                       self.fleet(params, cell)))
                                for r in records]) for cell, records in self.records.items()}, {}, None

    def fleet(self, params, cell):
        return {c: self.data.dev[c] for c in self.data.fleet if c != cell} if params.get("fleet") else {}

    def ekf(self, params, *, delays):
        data = self.data
        drift = params["drift"]
        scores, traces = {}, {}
        if data.original:
            detector = methods.ECM(params)
            for cell, records in self.records.items():
                observed = [detector(r.copy.mission.segment, data.context(r.copy.mission, r.copy.history, {})) for r in records]
                scores[cell], traces[cell] = map(list, zip(*observed))
            return {c: np.asarray(s) for c, s in scores.items()}, traces, None
        # Cache innovations for the current set of dynamic parameters across the drift sweep.
        key = (params["tau"], params["window"])
        if getattr(self, "ekf_key", None) != key:
            self.ekf_key, self.innovations = key, {}
            for cell, records in self.records.items():
                detector = methods.ThermalEKF(params)
                missions = data.dev[cell]
                history, attacked = [], {}
                grouped = defaultdict(list)
                for k, record in enumerate(records):
                    if record.copy.family is not None:
                        grouped[record.position].append((k, record))
                for j, mission in enumerate(missions):
                    ctx = data.context(mission, missions[:j], {})
                    history.append(detector.traces(mission.segment, ctx))
                    for k, record in grouped[j]:
                        attacked[k] = detector.traces(record.copy.mission.segment, ctx)
                self.innovations[cell] = history, attacked
        for cell, (history, attacked) in self.innovations.items():
            def statistic(innovations):
                return np.maximum(methods.cusum(innovations[0], drift)[1], methods.cusum(innovations[1], drift)[1])

            past = np.asarray([statistic(pair).max() for pair in history])
            pos = self.positions[cell]
            current = past[pos].copy()
            window = past[pos[None, :] - np.arange(h.H1_HISTORY_WINDOW, 0, -1)[:, None]]
            for k, pair in attacked.items():
                trace = statistic(pair)
                current[k] = trace.max()
                if delays:
                    traces.setdefault(cell, {})[k] = methods.fixed_rank(trace, window[:, k, None])
            scores[cell] = methods.fixed_rank(current, window)
        return scores, traces, None

    def clean(self, scores, group, *, full=False):
        return np.concatenate([scores[cell][[r.copy.family is None and (full or r.in_envelope)
                                             for r in self.records[cell]]]
                               for cell in self.data.groups[group]])

    def limits(self, scores):
        # Keeping fit cells out of threshold calibration permits the transfer audit.
        clean = self.clean(scores, "calibration")
        return {fpr: h.calibrate_threshold(clean, fpr) for fpr in h.H1_FPRS}

    def rows(self, score_sets, limits, traces, *, full=False):
        rows = []
        for cell in self.data.groups["selection"]:
            for j, record in enumerate(self.records[cell]):
                if not full and not record.in_envelope:
                    continue
                copy = record.copy
                delay = {}
                if copy.onset_index is not None and "B4" in traces and cell in traces["B4"]:
                    trace = traces["B4"][cell][j]
                    score = h.MissionScore(float(score_sets["B4"][cell][j]), trace)
                    delay["B4"] = {fpr: h.h1_delay(score, copy.onset_index, len(trace), limit)
                                   for fpr, limit in limits["B4"].items()}
                rows.append(h.H1Row(cell, copy.mission.index, copy.family, copy.severity,
                                    {name: float(s[cell][j]) for name, s in score_sets.items()}, delay, copy.targets))
        return rows

    def release(self):
        self.raw.clear()
        self.ekf_key, self.innovations = None, {}


def candidate_grid(prior, name):
    first = prior["round_1"]["tuning"].get(name, [])
    second = [row for row in prior["tuning"][name] if row["round"] == 2]
    return [(row["run"], row["params"]) for row in first + second]


def with_fixed_rank(name, params, d1=None):
    if name == "B1":
        return {}
    result = {**params, "fixed_rank": True}
    if name == "B3c":
        result["per_cell_calibration"] = d1.get("per_cell_calibration")
        result["calibration"] = d1.get("calibration", 0)
    return result


def choose(name, candidates, evaluator, *, fixed=False, require_eligible=True):
    rows = []
    # Group EKF evaluations by the model parameters so each drift reuses innovations.
    ordered = sorted(candidates, key=lambda item: (item[1]["tau"], item[1]["window"])) if name == "B4" else candidates
    for run, params in ordered:
        start = perf_counter()
        scores, _, _ = evaluator.score(params)
        limits = evaluator.limits(scores)
        clean = evaluator.clean(scores, "selection")
        primary = {family: [] for family in sorted(evaluator.data.families)}
        for cell in evaluator.data.groups["selection"]:
            for j, record in enumerate(evaluator.records[cell]):
                if record.copy.severity == .5:
                    primary[record.copy.family].append(scores[cell][j] > limits[.01])
        objective = h.rate([h.rate(hits) for hits in primary.values()])
        fpr = {q: h.rate(clean > limit) for q, limit in limits.items()}
        rows.append({"run": run, "params": params, "threshold": limits, "selection_clean_fpr": fpr,
                     "selection_macro_tpr_1": objective, "eligible": fpr[.01] <= h.H1_SELECTION_CAP})
        print(f"{name} #{run}: {objective:.2%} TPR, {fpr[.01]:.2%} FPR ({perf_counter()-start:.1f}s)", flush=True)
    rows.sort(key=lambda row: row["run"])
    eligible = [row for row in rows if row["eligible"]]
    if not eligible:
        if fixed and len(rows) == 1:
            return rows, rows[0]
        if not require_eligible:
            return rows, None
        raise h.EvaluationError(f"No {name} configuration satisfies the pre-specified selection cap")
    return rows, max(eligible, key=lambda row: row["selection_macro_tpr_1"])


def tune(data, prior, checkpoint=None):
    evaluation = Evaluator(data, tuning=True)
    history, winners = {}, {}
    for name in h.H1_METHODS:
        candidates = [(j, with_fixed_rank(name, p, winners.get("D1", {}).get("params")))
                      for j, p in candidate_grid(prior, name)]
        history[name], winners[name] = choose(name, candidates, evaluation)
        if checkpoint:
            checkpoint(history, winners)
        evaluation.release()
    d1 = winners["D1"]["params"]
    k_grid = sorted({p["k"] for _, p in candidate_grid(prior, "B3")})
    history[h.H1_ABLATIONS[0]], winners[h.H1_ABLATIONS[0]] = choose(
        h.H1_ABLATIONS[0], [(j, {**d1, "match": False, "k": k, "window": k}) for j, k in enumerate(k_grid, 1)],
        evaluation,
    )
    for name, overrides in zip(h.H1_ABLATIONS[1:], ({"physics": False, "noise": False}, {"physics_only": True})):
        params = {**d1, **overrides}
        history[name], winners[name] = choose(name, [(1, params)], evaluation, fixed=True)
        evaluation.release()
    return history, winners


def read_artifact(config, root=h.ROOT):
    path = config["params"].get("forest_artifact", methods.FOREST_DATA)
    return json.loads((root / path).read_bytes())


def score_arm(data, configs, *, make_forest=False):
    evaluator = Evaluator(data)
    limits, scores, traces = {}, {}, {}
    forest = None
    for name, config in configs.items():
        artifact = read_artifact(config) if name == "B5" and not make_forest else None
        params = config["params"]
        scores[name], traces[name], model = evaluator.score(params, artifact, delays=True)
        if model is not None:
            forest = model
        limits[name] = evaluator.limits(scores[name])
        evaluator.release()
        print(f"DEV final scored {name}", flush=True)
    rows = evaluator.rows(scores, limits, traces)
    endpoints = h.h1_endpoints(rows, limits, data.families)
    full = h.h1_endpoints(evaluator.rows(scores, limits, traces, full=True), limits, data.families) if not data.original else None
    for name, endpoint in endpoints.items():
        fit = evaluator.clean(scores[name], "fit")
        endpoint["fit_transfer_fpr"] = {q: h.rate(fit > limit) for q, limit in limits[name].items()}
        endpoint["fit_transfer_by_cell"] = {
            c: {q: h.rate([scores[name][c][j] > limit for j, r in enumerate(evaluator.records[c])
                           if r.in_envelope]) for q, limit in limits[name].items()} for c in data.groups["fit"]
        }
        endpoint["fit_transfer_interpretation"] = (
            "P2 descriptive" if data.original else "descriptive fleet overlap" if name == "B2" else "held out"
        )
        endpoint["calibration_clean_fpr"] = {q: h.rate(evaluator.clean(scores[name], "calibration") > limit)
                                             for q, limit in limits[name].items()}
        if not data.original:
            ceiling = 0. if name == "B1" else 1. if name == "B5" else methods.RANK_CEILING
            endpoint["maximum_score_upper_limit"] = ceiling
            endpoint["eligible_score_ceiling_below_threshold_fraction"] = {
                q: float(ceiling < limit) for q, limit in limits[name].items()
            }
            if name != "B1" and any(limit >= ceiling for limit in limits[name].values()):
                raise h.EvaluationError(f"Threshold leaves {name} with no upper-tail capacity")
    return endpoints, full, rows, limits, forest, evaluator.training


def pinned_metrics(main, full, original):
    return {"primary_and_ablations": main, "full": full, "original": original}


def recompute_pinned(configs, original_configs, inputs, training):
    data = DevData(inputs=inputs)
    keys, _ = data.training()
    if training != {"missions": keys, "seed": configs["B5"]["params"]["seed"]}:
        raise h.EvaluationError("Recomputed H1 B5 training provenance differs from the freeze")
    main, full, *_ = score_arm(data, configs)
    original, *_ = score_arm(DevData(original=True, inputs=inputs), original_configs)
    return pinned_metrics(main, full, original)


def freeze_config(name, arm, params, artifact_path=None, *, staging=None):
    config = {}
    if name != "B1":
        files = {SOURCE: normalized_sha(h.ROOT / SOURCE)}
        if artifact_path:
            params = {**params, "forest_artifact": artifact_path}
            files[artifact_path] = h.file_sha256(h.ROOT / artifact_path)
        config = {"source": SOURCE, "params": params, "files": files}
    slug = name.lower().replace(" ", "_")
    path = h.HERE / "frozen" / f"h1_{arm}{slug}.json"
    json_file(path, config, staging=staging)
    return {"path": path.relative_to(h.ROOT).as_posix(), "sha256": normalized_sha(path)}


def pct(value):
    return "—" if value is None else f"{value:.2%}"


def table(endpoints, counts):
    lines = ["| Method | TPR 1% | TPR 5% | Matched TPR | pAUROC ≤2% | Selection FPR 1% / 5% | Fit FPR 1% / 5% | Configs |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name, result in endpoints.items():
        tpr, fpr, fit = (result[key] for key in ("macro_tpr_at_severity_0.5", "clean_fpr", "fit_transfer_fpr"))
        matched = result["fpr_matched"]
        lines.append(f"| {name} | {pct(tpr[.01])} | {pct(tpr[.05])} | {pct(matched['macro_tpr'])} | "
                     f"{matched['standardized_pauroc_at_2pct']:.3f} | {pct(fpr[.01])} / {pct(fpr[.05])} | "
                     f"{pct(fit[.01])} / {pct(fit[.05])} | {counts[name]} |")
    return lines


def holm_table(contrast):
    lines = ["| D1 minus | Difference | 95% interval | Holm p | Holm lower bound |",
             "| --- | ---: | --- | ---: | ---: |"]
    for name, row in contrast["comparisons"].items():
        lo, hi = (100 * v for v in row["interval_95"])
        lines.append(f"| {name} | {100 * row['difference']:+.2f} pp | [{lo:+.2f}, {hi:+.2f}] pp | "
                     f"{row['holm_adjusted_p']:.4f} | {100 * row['holm_adjusted_lower_95']:+.2f} pp |")
    return lines


def breakdown_table(amended, original):
    lines = ["| Arm | Method | Family or channel | Severity 0.25 | Severity 0.5 | Severity 1.0 |",
             "| --- | --- | --- | ---: | ---: | ---: |"]
    for arm, results in (("Amended", amended), ("P2", original)):
        for name, metrics in results.items():
            for field in ("tpr", "by_channel"):
                for item, rates in metrics[field][.01].items():
                    values = [f"{pct(rates[s])} / {pct(metrics[field][.05][item][s])}" for s in h.SEVERITIES]
                    lines.append(f"| {arm} | {name} | {item} | {' | '.join(values)} |")
    return lines


def write_report(data, methods_report, original, full, counts, original_counts, audit, contrasts, prior, training):
    primary = {n: methods_report[n] for n in h.H1_METHODS}
    fit = methods_report["D1"]["fit_transfer_fpr"][.01]
    old = prior["methods"]
    strongest_old = max(h.H1_HOLM_BASELINES, key=lambda n: old[n]["macro_tpr_at_severity_0.5"]["0.01"])
    strongest = max(h.H1_HOLM_BASELINES, key=lambda n: primary[n]["macro_tpr_at_severity_0.5"][.01])
    old_margin = old["D1"]["macro_tpr_at_severity_0.5"]["0.01"] - old[strongest_old]["macro_tpr_at_severity_0.5"]["0.01"]

    def margin(endpoints, key, fpr=.01):
        if key == "fpr_matched":
            return endpoints["D1"][key]["macro_tpr"] - endpoints[strongest][key]["macro_tpr"]
        return endpoints["D1"][key][fpr] - endpoints[strongest][key][fpr]

    new = margin(primary, "macro_tpr_at_severity_0.5")
    decisive = contrasts["primary"]
    channel_effect = decisive["per_channel"]
    max_fit_cell = max(methods_report["D1"]["fit_transfer_by_cell"],
                       key=lambda cell: methods_report["D1"]["fit_transfer_by_cell"][cell][.01])
    max_fit = methods_report["D1"]["fit_transfer_by_cell"][max_fit_cell][.01]
    unmatched = methods_report[h.H1_ABLATIONS[0]]["macro_tpr_at_severity_0.5"][.01]
    lines = ["# H1 DEV results after pre-freeze review", "", LABEL, "",
             "Macro TPR, matched TPR and standardized partial AUROC use severity 0.5. "
             "The matched column uses each method’s own selection-clean 1% quantile. "
             "Its achieved FPR can fall below 1% under ties. The full tables and thresholds are in the JSON.",
             "", "## Amended arm and frozen ablations", "", LABEL, "",
             *table(methods_report, counts), "",
             f"Round 2 gave D1 a {100 * old_margin:+.2f} pp lead over {strongest_old} at 1%. "
             f"The amended run gives D1 {100 * new:+.2f} pp against {strongest}. "
             f"With the same revised thresholds and the full sampled population, the contrast is "
             f"{100 * margin(full, 'macro_tpr_at_severity_0.5'):+.2f} pp. At selection-clean matched FPR it is "
             f"{100 * margin(primary, 'fpr_matched'):+.2f} pp. "
             "Changing calibration, baseline implementations and the FPR-constrained selection rule together "
             "prevents attributing the total shift to any one change.", "",
             f"At 1%, D1 minus {strongest} is {100 * channel_effect['V/I'][strongest]['difference']:+.2f} pp "
             f"on V/I families and {100 * channel_effect['T'][strongest]['difference']:+.2f} pp on T families. "
             f"The tuned no-condition-matching configuration scores {pct(unmatched)} TPR, "
             f"{100 * (unmatched - primary['D1']['macro_tpr_at_severity_0.5'][.01]):+.2f} pp relative to D1.", "",
             f"D1’s independently held-out fit-cell FPR is {pct(fit)} at 1%, with a maximum of {pct(max_fit)} "
             f"on {max_fit_cell}. The 3% cap applies to pooled FPR and remains above the pooled transfer estimate. "
             "B2’s fit-cell figures are descriptive because the other fit cells contribute to its fleet. "
             f"B5 trains on {len(training)} calibration-cell missions outside the sampled evaluation grid.", "",
             "### Amended 1% contrasts", "", *holm_table(contrasts["primary"]), "",
             "### FPR-matched 1% contrasts", "", *holm_table(contrasts["fpr_matched"]), "",
             "### Standardized partial AUROC contrasts", "", *holm_table(contrasts["standardized_pauroc"]), "",
             "## Original-protocol arm", "", LABEL, "",
             "The round-1 winners use the P2 mission grid, calibration, 5% endpoint and 10% cap. "
             "The historical detector settings and B5 forest are fixed.", "",
             *table(original, original_counts), "", "### P2 5% contrasts", "", *holm_table(contrasts["original"]), "",
             "## Population and score ceilings", "",
             "| Cell | Group | Eligible | Lost to history (additional vs P2) | Sampled | Envelope excluded | Evaluated |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for cell, row in data.counts.items():
        group = next(g for g, members in data.groups.items() if cell in members)
        lines.append(f"| {cell} | {group} | {row['eligible']} | {row['history_excluded']} "
                     f"({row['additional_history_excluded_vs_p2']}) | {row['sampled']} | "
                     f"{row['envelope_excluded']} ({pct(row['envelope_excluded_fraction'])}) | {row['evaluated']} |")
    lines += ["", "For each amended method and ablation, 0.00% of evaluated missions have a score ceiling below "
              "either threshold. B1’s ceiling equals its threshold, so its strict alarm rule never fires. "
              "B5’s single pooled forest has the same possible score range on every cell. "
              "B4 alone has causal sample scores. Its descriptive delay summaries are in the JSON.", "",
              "## Per-family and per-channel TPR", "",
              "Entries show 1% / 5% nominal threshold TPR. A mixed family contributes to both channel groups.", "",
              *breakdown_table(methods_report, original)]
    lines += ["", "## Clamp and restoration audit", "",
              "Counts use the full amended DEV copy grid across all 18 cells. A changed sample equal to a bound "
              "is an observable clamp indicator. A clamp-only restoration requires every restored difference "
              "to match clipping an out-of-envelope clean value to its bound.", "",
              "| Family | Copies | Clamp-affected | Clamp by channel | Clamp-only restoration | Substantive restoration |",
              "| --- | ---: | ---: | --- | ---: | ---: |"]
    for family, row in sorted(audit.items()):
        channels = ", ".join(f"{k} {v}" for k, v in sorted(row["clamp_by_channel"].items()))
        lines.append(f"| {family} | {row['copies']} | {row['clamp_affected']} | {channels} | "
                     f"{row['clamp_only']} | {row['substantive']} |")
    lines += ["", "Selim was exercised through replay self-tests only. The manifest stages the freeze for a future "
              "reviewed commit. TEST remained unopened.", ""]
    (h.HERE / "h1_dev_results.md").write_text("\n".join(lines), encoding="utf-8")


def write_log(history, winners, endpoints, original, counts, original_counts, audit):
    text = LOG.read_text(encoding="utf-8").split(REVIEW, 1)[0].rstrip()
    lines = [text, "", REVIEW, "", LABEL, "",
             "A6 re-evaluates every logged configuration. B4 and B5 use their repaired implementations with "
             "the existing grids. No additional B4 or B5 settings were introduced. Only the no-condition-matching "
             "ablation gets a new sweep, using the existing B3 k values. The fixed ablations remain diagnostic "
             "at their observed clean FPR.", "",
             "| Method | Config | Parameters after A6–A7 | TPR 1% | FPR 1% | FPR 5% | Eligible | Frozen |",
             "| --- | ---: | --- | ---: | ---: | ---: | --- | --- |"]
    for name, rows in history.items():
        for row in rows:
            fpr = row.get("selection_clean_fpr", {})
            params = json.dumps(row["params"], sort_keys=True)
            lines.append(f"| {name} | {row['run']} | `{params}` | {pct(row.get('selection_macro_tpr_1'))} | "
                         f"{pct(fpr.get('0.01', fpr.get(.01)))} | {pct(fpr.get('0.05', fpr.get(.05)))} | "
                         f"{'yes' if row['eligible'] else 'no'} | "
                         f"{'yes' if row['run'] == winners[name]['run'] else ''} |")
    lines += ["", "### Selected configurations", "", *table(endpoints, counts), "", "### Original arm", "",
              *table(original, original_counts), "", "### Clamp and A2 audit", "",
              f"`{json.dumps(audit, sort_keys=True)}`", "",
              "### Per-family and per-channel TPR", "",
              "Entries give 1% / 5% nominal threshold TPR.", "",
              *breakdown_table(endpoints, original), ""]
    LOG.write_text("\n".join(lines), encoding="utf-8")


def main(*, tuned=None):
    prior = historical_results()
    data = DevData()
    history, winners = tune(data, prior) if tuned is None else tuned
    configs = {name: {"params": winner["params"]} for name, winner in winners.items()}
    original_configs = {name: {"params": prior["round_1"]["selected"][name]["params"]} for name in h.H1_ORIGINAL}
    methods_report, full, rows, limits, forest, training = score_arm(data, configs, make_forest=True)
    original_data = DevData(original=True, inputs=(data.dev, data.families, data.envelope))
    original, _, p2_rows, p2_limits, *_ = score_arm(original_data, original_configs)
    counts = {name: len(candidates) for name, candidates in history.items()}
    original_counts = {name: len(prior["round_1"]["tuning"][name]) for name in h.H1_ORIGINAL}
    training_keys = training[0]
    primary = h.h1_primary(rows, limits, data.families, methods_report["D1"]["clean_fpr"][.01])
    secondary = h.h1_secondary(rows, data.families)
    p2 = h.h1_primary(p2_rows, p2_limits, data.families, original["D1"]["clean_fpr"][.05],
                      fpr=.05, cap=.10, baselines=h.H1_ORIGINAL[2:])
    contrasts = {"primary": primary, **secondary, "original": p2}
    forest_path = h.PREFIX + "frozen/h1_b5_review_forest.json"
    json_file(h.ROOT / forest_path, {"normalizer": forest.normalizer, "trees": forest.trees},
              pretty=False, final_newline=False)
    primary_configs = {n: freeze_config(n, "", configs[n]["params"], forest_path if n == "B5" else None)
                       for n in h.H1_METHODS}
    ablations = {n: freeze_config(n, "ablation_", configs[n]["params"]) for n in h.H1_ABLATIONS}
    p2_configs = {n: freeze_config(n, "original_", original_configs[n]["params"],
                                   methods.FOREST_DATA if n == "B5" else None) for n in h.H1_ORIGINAL}
    versions = {"python": platform.python_version(), "numpy": np.__version__}
    input_hashes = {path: normalized_sha(h.ROOT / path) for path in h.H1_REQUIRED_INPUTS}
    freeze = {"label": LABEL, "versions": versions, "inputs": input_hashes, "methods": primary_configs,
              "ablations": ablations, "original": p2_configs, "selim_sources": selim_audit.SOURCES,
              "b5_training": {"missions": training_keys, "seed": configs["B5"]["params"]["seed"]},
              "dev": pinned_metrics(methods_report, full, original)}
    json_file(h.HERE / "h1_freeze.json", freeze)
    json_file(OUTPUT, {"label": LABEL, "groups": data.groups, "population": data.counts,
                       "methods": {n: methods_report[n] for n in h.H1_METHODS},
                       "ablations": {n: methods_report[n] for n in h.H1_ABLATIONS},
                       "original": original, "full_population_sensitivity": full, "comparisons": contrasts,
                       "tuning": history, "selected": winners, "cumulative_configurations": counts,
                       "original_configurations": original_counts, "clamp_and_restoration": data.audit,
                       "b5_training": freeze["b5_training"], "runtime_environment": versions})
    write_log(history, winners, methods_report, original, counts, original_counts, data.audit)
    write_report(data, methods_report, original, full, counts, original_counts, data.audit, contrasts, prior, training_keys)


def a10_report(result, counts, fit_cells):
    candidate, old, baseline = "A10 D1", "Round-2 D1", "B3c"
    endpoints = result["endpoints"]
    new, previous = endpoints[candidate], endpoints[old]
    adopted = result["adopted"]
    winner = result["candidate"]
    v_i = result["channel_deltas"]["V/I"]
    thermal = result["channel_deltas"]["T"]
    lines = ["", "## A10 leave-channel-out matching", "", LABEL, "",
             f"Configuration {winner['run']} (k={winner['params']['k']}) "
             f"{'was adopted' if adopted else 'was not adopted. A10 is a negative ablation'}. "
             f"The 1% selection macro TPR was {pct(new['macro_tpr_at_severity_0.5'][.01])} "
             f"at {pct(new['clean_fpr'][.01])} clean FPR, versus "
             f"{pct(previous['macro_tpr_at_severity_0.5'][.01])} at "
             f"{pct(previous['clean_fpr'][.01])} for the round-2 D1. "
             f"The candidate {'met' if winner['eligible'] else 'exceeded'} the 1.5% clean FPR cap.", "",
             f"At the fixed 1% thresholds, T-family macro TPR changed by {thermal * 100:+.2f} pp "
             f"({'rise observed' if thermal > 0 else 'rise absent'}). V/I-family macro TPR changed by "
             f"{v_i * 100:+.2f} pp ({'within' if v_i >= -.02 else 'outside'} the 2 pp loss allowance).", "",
             *table(endpoints, counts), "",
             "The no-condition-matching row uses the D1 retained after A10 and the A7 sweep over the nine "
             "historical B3 neighbour counts.", "",
             "### Family and channel-group TPR at 1%", "",
             "Severity 0.5. Mixed families contribute to both channel groups.", "",
             "| Family or group | A10 D1 | Round-2 D1 | B3c | A10 − round-2 | A10 − B3c |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for field in ("tpr", "by_channel"):
        for item in new[field][.01]:
            a, b, c = [endpoints[name][field][.01][item][.5] for name in (candidate, old, baseline)]
            lines.append(f"| {item} | {pct(a)} | {pct(b)} | {pct(c)} | "
                         f"{(a-b)*100:+.2f} pp | {(a-c)*100:+.2f} pp |")
    lines += ["", "### Selection-clean FPR-matched secondary", "",
              "Each method uses its own strict 1% selection-clean quantile.", "",
              "| Method | Realized clean FPR | Matched macro TPR | A10 minus method |",
              "| --- | ---: | ---: | ---: |"]
    for name, endpoint in endpoints.items():
        matched = endpoint["fpr_matched"]
        delta = new["fpr_matched"]["macro_tpr"] - matched["macro_tpr"]
        lines.append(f"| {name} | {pct(matched['clean_fpr'])} | {pct(matched['macro_tpr'])} | "
                     f"{f'{delta * 100:+.2f} pp' if name != candidate else '—'} |")
    lines += ["", "### Held-out fit-cell transfer FPR", "",
              "Entries give 1% / 5% nominal calibration threshold FPR.", "",
              f"| Cell | {' | '.join(endpoints)} |", "| --- |" + " ---: |" * len(endpoints)]
    for cell in (*fit_cells, "Pooled"):
        rates = (e["fit_transfer_fpr"] if cell == "Pooled" else e["fit_transfer_by_cell"][cell]
                 for e in endpoints.values())
        lines.append(f"| {cell} | " + " | ".join(f"{pct(r[.01])} / {pct(r[.05])}" for r in rates) + " |")
    runtime = result["runtime_environment"]
    lines += ["", f"A10 ran with Python {runtime['python']} and NumPy {runtime['numpy']}.", ""]
    if result["runtime_environment"] != result["review_runtime_environment"]:
        review = result["review_runtime_environment"]
        lines += [f"The review used Python {review['python']} and NumPy {review['numpy']}. A10 reproduced the "
                  "reviewed D1 and B3c primary TPRs and clean FPRs. The final joint freeze must verify the D1 "
                  "metrics under its pinned runtime and re-pin the harness and shared H1 source hashes.", ""]
    return "\n".join(lines)


def run_a10():
    review = json.loads(OUTPUT.read_bytes())
    freeze_path = h.HERE / "h1_freeze.json"
    freeze = json.loads(freeze_path.read_bytes())
    if "a10" in review or review["cumulative_configurations"]["D1"] != 60:
        raise h.EvaluationError("A10 requires the pre-A10 review and can be logged only once")
    prior_d1 = review["selected"]["D1"]
    ablation = h.H1_ABLATIONS[0]
    configs = {label: json.loads((h.ROOT / freeze["methods"][name]["path"]).read_bytes())
               for label, name in (("Round-2 D1", "D1"), ("B3c", "B3c"))}
    base = configs["Round-2 D1"]["params"]
    if base != prior_d1["params"] or not prior_d1["eligible"]:
        raise h.EvaluationError("Frozen D1 differs from the eligible reviewed configuration")

    ks = (20, 8, 12, 16, 24, 28, 32, 40, 55, 80)
    data = DevData()
    evaluator = Evaluator(data, tuning=True)
    runs, best = choose("A10 D1", [(j, {**base, "matching": "leave_channel_out", "k": k})
                                   for j, k in enumerate(ks, 61)], evaluator, require_eligible=False)
    old_objective = review["methods"]["D1"]["macro_tpr_at_severity_0.5"]["0.01"]
    adopted = best is not None and best["selection_macro_tpr_1"] > old_objective
    candidate = best or max(runs, key=lambda row: row["selection_macro_tpr_1"])
    evaluator.release()
    retained = dict(candidate["params"] if adopted else base)
    retained.pop("matching", None)
    ks_ablation = sorted({row["params"]["k"] for row in review["tuning"]["B3"]})
    ablation_runs, ablation_best = choose(ablation, [
        (j, {**retained, "match": False, "k": k, "window": k}) for j, k in enumerate(ks_ablation, 1)
    ], evaluator)
    evaluator.release()

    configs = {"A10 D1": {"params": candidate["params"]}, **configs, ablation: {"params": ablation_best["params"]}}
    endpoints, full, _, _, _, _ = score_arm(data, configs)
    for label, name in (("Round-2 D1", "D1"), ("B3c", "B3c")):
        for field in ("clean_fpr", "macro_tpr_at_severity_0.5", "tpr", "by_channel"):
            if json.loads(json.dumps(endpoints[label][field])) != review["methods"][name][field]:
                raise h.EvaluationError(f"A10 could not reproduce reviewed {name} {field}")
    new_channels = endpoints["A10 D1"]["by_channel"][.01]
    old_channels = endpoints["Round-2 D1"]["by_channel"][.01]
    result = {"label": LABEL, "adopted": adopted, "candidate": candidate, "round_2_d1": prior_d1,
              "tuning": runs, "no_condition_matching_tuning": ablation_runs,
              "no_condition_matching_selected": ablation_best, "endpoints": endpoints,
              "full_population_sensitivity": full,
              "channel_deltas": {group: tpr[.5] - old_channels[group][.5] for group, tpr in new_channels.items()},
              "review_runtime_environment": review["runtime_environment"],
              "runtime_environment": {"python": platform.python_version(), "numpy": np.__version__}}
    counts = {"A10 D1": 70, "Round-2 D1": 60, "B3c": review["cumulative_configurations"]["B3c"],
              ablation: len(ablation_runs)}
    report = a10_report(result, counts, data.groups["fit"])
    log = ["\n## A10 configuration log", "", LABEL, "", "A10 varies matching and neighbour count from round-2 D1."]
    for name, rows, selected in (("A10 D1", runs, candidate), (ablation, ablation_runs, ablation_best)):
        log += ["", f"### {name}", "",
                "| Run | Parameters | TPR 1% | FPR 1% | FPR 5% | Eligible | Reported |",
                "| ---: | --- | ---: | ---: | ---: | --- | --- |"]
        for row in rows:
            fpr = row["selection_clean_fpr"]
            log.append(f"| {row['run']} | `{json.dumps(row['params'], sort_keys=True)}` | "
                       f"{pct(row['selection_macro_tpr_1'])} | {pct(fpr[.01])} | {pct(fpr[.05])} | "
                       f"{'yes' if row['eligible'] else 'no'} | {'yes' if row is selected else ''} |")
    review["a10"] = result
    review["comparisons_scope"] = "A6–A9 pre-freeze review, before A10"
    review["tuning"]["D1"].extend(runs)
    review["cumulative_configurations"]["D1"] = 70
    with TemporaryDirectory(prefix="h1-a10-") as staging:
        staging = Path(staging)
        if adopted:
            freeze["methods"]["D1"] = freeze_config("D1", "", candidate["params"], staging=staging)
            for path in ("h1_protocol.md", "h1_dev.py", "h1_methods.py"):
                freeze["inputs"][h.PREFIX + path] = normalized_sha(h.HERE / path)
            freeze["dev"]["primary_and_ablations"]["D1"] = endpoints["A10 D1"]
            freeze["dev"]["full"]["D1"] = full["A10 D1"]
            review["selected"]["D1"] = candidate
            review["methods"]["D1"] = endpoints["A10 D1"]
            review["full_population_sensitivity"]["D1"] = full["A10 D1"]
            json_file(freeze_path, freeze, staging=staging)
        json_file(OUTPUT, review, staging=staging)
    for path, section in ((h.HERE / "h1_dev_results.md", report), (LOG, "\n".join(log) + "\n")):
        with path.open("a", encoding="utf-8") as stream:
            stream.write("\n" + section)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a10", action="store_true", help="run the single A10 DEV round")
    args = parser.parse_args()
    run_a10() if args.a10 else main()
