"""Round-2 H2 tuning and freeze staging. Uses the P1b ROAD DEV entries only."""

from collections import Counter
import gzip
import json
import platform
import sys

# The round-1 module sets the BLAS thread count before NumPy is imported.
from analysis.cpd import h2_dev_run as d
from analysis.cpd import h2_round2_methods as r
import numpy as np


h, m = d.h, d.m
FREEZE_DIR = h.PREFIX + "frozen/h2_round2/"
SOURCE = h.PREFIX + "h2_round2_methods.py"
REPORT = d.HERE / "out" / "h2_dev_results.json"
LOG = d.HERE / "h2_dev_log.md"
DISCOVERY_HZ = 2
MAX_STATES = 8
MIN_STATE_ROWS = 8
MIN_PAIR_ROWS = 50
P_BUDGET = 30


def ambient_grids(entries, keys):
    """Sample clean fit captures for discrete discovery without accessing other roles."""
    columns = m.signal_columns(keys)
    for name, entry in entries.items():
        if entry["type"] != "ambient":
            raise h.EvaluationError("H2 discrete discovery requires ambient fit captures")
        archive = d.read_archive(name, entry)
        ticks = np.arange(1, int(archive.times[-1] * DISCOVERY_HZ) + 1) / DISCOVERY_HZ
        grid = np.full((len(ticks), len(keys)), np.nan)
        for can_id, (ordinals, names, values) in archive.decoded.items():
            destinations, sources = m.columns_present(columns.get(can_id, ()), names)
            grid[:, destinations] = m.sample_grid(archive.times[ordinals], values[:, sources], ticks)
        yield name, grid


def balanced_gain(counts):
    """Chance-adjusted balanced accuracy of the best mapping in a contingency table."""
    support = counts.sum(axis=0)
    keep = support >= MIN_STATE_ROWS
    classes = keep.sum()
    if classes < 2 or counts.sum() < MIN_PAIR_ROWS:
        return 0.0
    reweighted = counts[:, keep] / support[keep]
    return float((reweighted.max(axis=1).sum() - 1) / (classes - 1))


def discover_discrete(entries, keys):
    grids = dict(ambient_grids(entries, keys))
    values = []
    for i, key in enumerate(keys):
        counts = Counter()
        variable = 0
        for grid in grids.values():
            data = grid[:, i]
            states, support = np.unique(data[np.isfinite(data)], return_counts=True)
            if len(states) > MAX_STATES:
                break
            counts.update(dict(zip(states, support)))
            variable += np.count_nonzero(support >= MIN_STATE_ROWS) >= 2
        else:
            if 2 <= len(counts) <= MAX_STATES and min(counts.values()) >= MIN_STATE_ROWS:
                values.append((i, key, sorted(counts), variable))

    offsets = np.cumsum([0, *(len(row[2]) for row in values)])
    tables = []
    for grid in grids.values():
        indicators = np.column_stack([grid[:, i, None] == states for i, _, states, _ in values])
        # Integer tick counts are exact in float32 at these capture lengths.
        indicators = indicators.astype(np.float32)
        tables.append(indicators.T @ indicators)
    pooled = np.sum(tables, axis=0)
    options = {}
    for target, (_, target_key, target_states, variable) in enumerate(values):
        if variable < 2:
            continue
        target_slice = slice(offsets[target], offsets[target + 1])
        candidates = []
        for predictor, (_, predictor_key, predictor_states, _) in enumerate(values):
            if predictor == target:
                continue
            predictor_slice = slice(offsets[predictor], offsets[predictor + 1])
            counts = pooled[predictor_slice, target_slice]
            gain = balanced_gain(counts)
            if gain < 0.55:
                continue
            support = [name for name, table in zip(grids, tables)
                       if balanced_gain(table[predictor_slice, target_slice]) >= 0.25]
            if len(support) >= 2:
                candidates.append({"target_key": target_key, "predictor_key": predictor_key,
                                   "target_states": target_states, "predictor_states": predictor_states,
                                   "gain": gain, "support": support, "counts": counts.astype(int).tolist()})
        if candidates:
            options[target_key] = sorted(candidates, key=lambda row: (-row["gain"], -len(row["support"]),
                                                                      row["predictor_key"]))
    print(f"Discrete discovery: {len(values)} eligible signals, {len(options)} targets with predictors", flush=True)
    return options, len(values)


def select_rules(options, minimum_gain, cross_id, alpha):
    rules = []
    for candidates in options.values():
        for rule in candidates:
            if rule["gain"] < minimum_gain:
                break
            if cross_id and rule["target_key"][0] == rule["predictor_key"][0]:
                continue
            counts = np.asarray(rule["counts"])
            # The row normalizer cancels when subtracting the modal negative log probability.
            smoothed = np.pad(counts, ((0, 0), (0, 1))).astype(float) + alpha
            surprise = np.log(smoothed.max(axis=1, keepdims=True) / smoothed)
            surprise[counts.sum(axis=1) < MIN_PAIR_ROWS] = 0
            # Unknown predictor states provide no conditional evidence.
            rules.append(rule | {"surprise": np.pad(surprise, ((0, 1), (0, 0))).tolist()})
            break
    return rules


def round1_candidate(previous, method):
    frozen = previous["freeze"][method]
    data = d.text_bytes(frozen["path"])
    if d.sha256(data) != frozen["sha256"]:
        raise h.EvaluationError(f"Round-1 configuration hash mismatch for {method}")
    config = json.loads(data)
    params = config["params"].copy()
    model_path = params.pop("model_path")
    model_data = (h.ROOT / model_path).read_bytes()
    if (d.sha256(model_data) != config["files"][model_path]
            or d.sha256(d.text_bytes(d.SOURCE)) != config["files"][d.SOURCE]):
        raise h.EvaluationError(f"Round-1 artifact hash mismatch for {method}")
    metrics = previous["methods"][method]
    return d.Candidate(previous["selected_configurations"][method], params,
                       json.loads(gzip.decompress(model_data)), metrics["threshold"],
                       metrics["by_type"]["masquerade"]["tpr"])


class Round2Tuning:
    def __init__(self, previous, calibration, selection):
        self.calibration = calibration
        self.selection = selection
        self.counts = Counter(previous["configuration_attempts"])
        self.round1_counts = self.counts.copy()
        self.log = []

    def section(self, value):
        with LOG.open("a", encoding="utf-8") as stream:
            stream.write(value + "\n")

    def record(self, params, model, stage, scores):
        method = params["method"]
        number = self.counts[method] + 1
        budget = self.round1_counts["P"] + P_BUDGET if method == "P" else d.MAX_CONFIGS
        if number > budget:
            raise h.EvaluationError(f"Configuration budget exceeded for {method}")
        clean = np.concatenate([scores[name] for name in self.calibration])
        threshold = h.calibrate_threshold(clean, h.H2_FPR)
        fpr = float(np.mean(clean > threshold))
        hits = np.concatenate([scores[name][row.labels] > threshold for name, row in self.selection.items()])
        tpr = float(hits.mean())
        self.counts[method] = number
        self.log.append({"method": method, "number": number, "stage": stage, "round": 2, "params": params,
                         "threshold": threshold, "calibration_fpr": fpr, "masquerade_tpr": tpr,
                         "masquerade_hits": int(hits.sum()), "masquerade_positive_windows": len(hits)})
        settings = json.dumps({k: v for k, v in params.items() if k != "method"}, sort_keys=True)
        self.section(f"| {method} | {number} | {stage} | `{settings}` | {threshold:.8g} | "
                     f"{fpr:.2%} | {tpr:.2%} ({hits.sum()}/{len(hits)}) |")
        print(f"{method} #{number} {stage}: {hits.sum()}/{len(hits)} DEV masquerade positives", flush=True)
        return d.Candidate(number, params, model, threshold, tpr)


def clean_component_unit(scores, calibration):
    clean = np.concatenate([scores[name] for name in calibration])
    cutoff = h.calibrate_threshold(clean, h.H2_FPR)
    # If the cutoff ties at zero, use the positive support of the calibration tail.
    return cutoff if cutoff > 0 else float(max(1.0, clean.max()))


def build_physical_scores(continuous, inventory, captures):
    _, _, grid_keys = inventory
    index = {key: i for i, key in enumerate(grid_keys)}
    columns = [index[tuple(key)] for key in continuous.model["keys"]]
    return {name: m.p_scores(row.grid[:, columns], continuous.model, continuous.params)
            for name, row in captures.items()}


def tune_physical(tuning, fit, inventory, base, rule_profiles):
    captures = {**tuning.calibration, **tuning.selection}
    continuous = build_physical_scores(base, inventory, captures)
    continuous_unit = clean_component_unit(continuous, tuning.calibration)
    index = {key: i for i, key in enumerate(inventory[2])}
    full = []
    for gain, cross_id, rules in rule_profiles:
        keys = sorted({rule[key] for key in ("target_key", "predictor_key") for rule in rules})
        position = {key: i for i, key in enumerate(keys)}
        columns = [index[key] for key in keys]
        rules = [rule | {"target": position[rule["target_key"]],
                         "predictor": position[rule["predictor_key"]]} for rule in rules]
        for persistence in (3, 7):
            fit_evidence = np.concatenate([r.discrete_evidence(row.grid[:, columns], rules,
                                                               m.GRID_HZ, persistence) for row in fit.values()])
            scale = np.maximum(1.0, np.quantile(fit_evidence, 0.995, axis=0)).tolist()
            discrete_model = {"keys": keys, "rules": rules, "scale": scale}
            discrete = {name: r.discrete_scores(row.grid[:, columns], discrete_model, m.GRID_HZ, persistence)
                        for name, row in captures.items()}
            model = {"continuous": base.model, "discrete": discrete_model, "continuous_unit": continuous_unit,
                     "discrete_unit": clean_component_unit(discrete, tuning.calibration)}
            for fusion, weight in (("max", 1.0), ("max", 0.5), ("sum", 1.0)):
                params = {"method": "P", "component": "full", "continuous": base.params,
                          "minimum_gain": gain, "cross_id_only": cross_id, "smoothing_alpha": 0.5,
                          "persistence": persistence, "fusion": fusion, "discrete_weight": weight}
                scores = {name: r.combine(value, discrete[name], model, params)
                          for name, value in continuous.items()}
                full.append(tuning.record(params, model, "Discrete discovery and fusion", scores))

    winner = d.best(full)
    ablations = {}
    for component in ("continuous", "discrete"):
        params = winner.params | {"component": component}
        scores = (continuous if component == "continuous" else
                  physical_scores(params, winner.model, captures, inventory))
        ablations[component + "_only"] = tuning.record(params, winner.model, "Ablation", scores)
    return winner, ablations


def physical_scores(params, model, captures, inventory):
    index = {key: i for i, key in enumerate(inventory[2])}
    continuous_columns = [index[tuple(key)] for key in model["continuous"]["keys"]]
    discrete_columns = [index[tuple(key)] for key in model["discrete"]["keys"]]
    result = {}
    for name, row in captures.items():
        continuous = (m.p_scores(row.grid[:, continuous_columns], model["continuous"], params["continuous"])
                      if params["component"] != "discrete" else 0.0)
        discrete = (r.discrete_scores(row.grid[:, discrete_columns], model["discrete"], m.GRID_HZ,
                                      params["persistence"]) if params["component"] != "continuous" else 0.0)
        result[name] = r.combine(continuous, discrete, model, params)
    return result


def tune_baselines(tuning, fit, ids, keys, incumbents):
    timing = np.concatenate([row.timing for row in fit.values()])
    payload = np.concatenate([row.payload for row in fit.values()])
    captures = {**tuning.calibration, **tuning.selection}
    candidates = {method: [incumbents[method]] for method in ("C1", "C2", "C3")}

    def evaluate(params, model, stage):
        candidate = tuning.record(params, model, stage, d.run_scores(params, model, captures))
        candidates[params["method"]].append(candidate)

    for tail in (0.001, 0.003, 0.005, 0.02):
        model = d.fit_c1(timing, ids, tail)
        for top in (1, 3, 8):
            for center in (True, False):
                evaluate({"method": "C1", "tail": tail, "top": top, "use_center": center}, model,
                         "Timing tail and pooling")

    for tail in (0.0, 0.001, 0.01, 0.05):
        model = d.fit_c2(payload, keys, tail)
        for top in (1, 3, 8):
            for weight in (0.0, 2.0):
                evaluate({"method": "C2", "tail": tail, "top": top, "rate_weight": weight}, model,
                         "Range and rate pooling")

    for mode in ("payload", "mixed"):
        data = m.c3_features(payload, timing, mode)
        for size in (64, 128, 256, 512):
            for trees in (32, 80, 160):
                model = m.fit_forest(data, trees, size, d.SEED) | {"ids": ids, "keys": keys}
                evaluate({"method": "C3", "features": mode, "trees": trees, "sample_size": size,
                          "seed": d.SEED}, model, "Isolation Forest size and depth")
    return {method: d.best(rows) for method, rows in candidates.items()}


def collect(captures, chosen, inventory):
    scores = {}
    for name, candidate in chosen.items():
        params, model = candidate.params, candidate.model
        scores[name] = (physical_scores(params, model, captures, inventory) if params["method"] == "P"
                        else d.run_scores(params, model, captures))
    return {name: h.RoadScores(row.kind, row.labels, {method: values[name] for method, values in scores.items()})
            for name, row in captures.items()}


def freeze_bundle(chosen, ablations):
    bundle, hashes, definitions = {}, {}, {}
    for method, candidate in chosen.items():
        source = SOURCE if method == "P" else d.SOURCE
        contents = d.text_bytes(source)
        model = candidate.model
        if method == "P":
            model = model | {"continuous_source": d.text_bytes(d.SOURCE).decode("utf-8")}
        model_path = FREEZE_DIR + f"h2_{method}_model.json.gz"
        config_path = FREEZE_DIR + f"h2_{method}.json"
        model_bytes = gzip.compress(d.json_bytes(model), mtime=0)
        params = candidate.params | {"model_path": model_path}
        files = {source: d.sha256(contents), model_path: d.sha256(model_bytes)}
        config = {"label": d.LABEL, "params": params, "source": source, "files": files}
        config_bytes = d.json_bytes(config)
        bundle.update({model_path: model_bytes, config_path: config_bytes})
        hashes[method] = {"path": config_path, "sha256": d.sha256(config_bytes), "files": files}
        definitions[method] = (source, contents, params, {model_path: model_bytes})

    source, contents, params, artifacts = definitions["P"]
    for name, ablation in ablations.items():
        definitions[name] = (source, contents, params | {"component": ablation.params["component"]}, artifacts)
    return bundle, hashes, definitions


def signal_rows(model):
    return [{"target": d.signal_name(*rule["target_key"]), "predictor": d.signal_name(*rule["predictor_key"]),
             "target_states": rule["target_states"], "predictor_states": rule["predictor_states"],
             "fit_capture_support": rule["support"], "balanced_gain": rule["gain"]}
            for rule in model["discrete"]["rules"]]


def reverse_diagnostics(model, params, selection, grid_keys, full_threshold):
    index = {tuple(key): i for i, key in enumerate(grid_keys)}
    discrete = model["discrete"]
    columns = [index[tuple(key)] for key in discrete["keys"]]
    summary = {}
    for name, row in selection.items():
        if not name.startswith("reverse_light_"):
            continue
        evidence = (r.discrete_evidence(row.grid[:, columns], discrete["rules"], m.GRID_HZ, params["persistence"])
                    / discrete["scale"])[row.labels]
        peak = evidence.max(axis=1)
        leaders = ((evidence == peak[:, None]) & (peak[:, None] > 0)).sum(axis=0)
        leading_rule = discrete["rules"][int(leaders.argmax())]
        summary[name] = {"maximum_attacked_discrete_score": float(peak.max()),
                         "leading_rule_windows": int(leaders.max()),
                         "target": d.signal_name(*leading_rule["target_key"]),
                         "predictor": d.signal_name(*leading_rule["predictor_key"])}
    return {"full_discrete_cutoff_equivalent": (
                full_threshold * model["discrete_unit"] / params["discrete_weight"]
                if params["fusion"] == "max" else None),
            "by_capture": summary}


def report_md(report):
    methods, ablations = report["methods"], report["p_ablations"]
    p = report["selected_parameters"]["P"]
    all_metrics = methods | {"P continuous-only": ablations["continuous_only"],
                             "P discrete-only": ablations["discrete_only"]}
    lines = ["# H2 detector development, round 2", "", f"**{d.LABEL}**", "",
             "Thresholds use the same 817 windows from two held-out DEV ambient captures. Selection uses "
             "pooled TPR over 193 attacked windows in eight DEV masquerades, with the earliest configuration "
             "winning ties. DEV fabrication captures were scored after selection. Each ablation uses its own "
             "calibration threshold. AUROC gives half credit for ties. Delays report the median among detected "
             "runs and the number of missed runs. A dash marks an undefined metric.", "",
             *d.pooled_table(all_metrics), ""]
    reverse = report["reverse_light_diagnostics"]
    reverse_names = list(reverse["by_capture"])
    full_reverse = [methods["P"]["by_capture"][name] for name in reverse_names]
    discrete_reverse = [ablations["discrete_only"]["by_capture"][name] for name in reverse_names]
    if all(metric["tpr"] == 0 for metric in full_reverse):
        aucs = [metric["auroc"] for metric in full_reverse]
        lines += [f"Full P kept the round-1 pooled masquerade TPR and missed all four reverse-light masquerades. "
                  f"Its AUROC on those captures rose to {min(aucs):.3f}–{max(aucs):.3f}. "
                  f"The discrete-only ablation flagged {d.percent(discrete_reverse[2]['tpr'])} and "
                  f"{d.percent(discrete_reverse[3]['tpr'])} of the two reverse-light-on captures' attacked windows "
                  "and missed both reverse-light-off captures.", ""]
    lines += ["## Configuration budget", "",
             "| Method | Round 1 attempts | Round 2 attempts | Cumulative attempts | Selected # |",
             "|---|---:|---:|---:|---:|"]
    for method, total in report["configuration_attempts"].items():
        added = report["round2_configuration_attempts"][method]
        lines.append(f"| {method} | {total - added} | {added} | {total} | "
                     f"{report['selected_configurations'][method]} |")
    lines += ["", "P's round-1 count includes one failed fit. The round-2 count includes two scored ablations. "
              "The P selection uses full round-2 variants. The baseline selections include their round-1 incumbents. "
              "[Configuration log](h2_dev_log.md)", "",
              "## Discrete-state models", "",
              "Discovery sampled the five ambient fit captures at 2 Hz, looked for signals with two to eight "
              "states, and required the fit association to recur across captures. It ranked each target's "
              "candidate predictors by chance-adjusted balanced accuracy. A smoothed contingency table compares "
              "the observed state's conditional probability with the most probable state given the predictor. "
              "Missing targets and unsupported predictor states contribute zero evidence. Each model's window "
              "surprise is divided by its 99.5th-percentile ambient fit score with a floor of one.", "",
              f"Selected P requires at least {p['persistence']} of ten causal grid ticks to reach the window's "
              f"surprise score. It pools discrete models by maximum and combines the calibrated continuous "
              f"and discrete scores with {p['fusion']} fusion and discrete weight {p['discrete_weight']:g}. "
              "The continuous component uses the round-1 full configuration.", ""]
    rule_pairs = {(row["target"], row["predictor"]) for row in reverse["by_capture"].values()}
    if len(rule_pairs) == 1 and reverse["full_discrete_cutoff_equivalent"] is not None:
        target, predictor = next(iter(rule_pairs))
        peak = max(row["maximum_attacked_discrete_score"] for row in reverse["by_capture"].values())
        limit = reverse["full_discrete_cutoff_equivalent"]
        lines += [f"The `{target}` target with predictor `{predictor}` supplied the leading discrete evidence in "
                  f"all four reverse-light masquerade captures. The highest attacked-window discrete score across "
                  f"those captures was {peak:.3f}. The full detector's cutoff was equivalent to {limit:.3f} "
                  "on the discrete-only scale.", ""]
    lines += ["The anonymous IDs below identify statistical associations learned from ambient captures.", "",
              "| Target signal | Predictor signal | Supporting ambient fit captures |", "|---|---|---:|"]
    for rule in report["discrete_discovery"]["selected_models"]:
        lines.append(f"| `{rule['target']}` | `{rule['predictor']}` | {len(rule['fit_capture_support'])} |")
    lines += ["", "## Per-capture attack results", "",
              "Each cell gives TPR / FPR on negative windows in that capture / AUROC / delay. "
              "The JSON includes window counts and individual run delays. [DEV results JSON](out/h2_dev_results.json)", ""]
    for role, title in (("selection", "Masquerade selection"), ("fabrication", "Real fabrication")):
        lines += [f"### {title}", "", "| Capture | P | C1 | C2 | C3 | P continuous-only | P discrete-only |",
                  "|---|---|---|---|---|---|---|"]
        for name in report["split"][role]:
            cells = " | ".join(d.short_capture_cell(data["by_capture"][name]) for data in all_metrics.values())
            lines.append(f"| `{name}` | {cells} |")
        lines.append("")
    lines += ["## Ambient captures", "", "| Capture | Role | Windows | P FPR | C1 FPR | C2 FPR | C3 FPR | "
              "Continuous-only FPR | Discrete-only FPR |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for role, title, data in (("calibration", "Calibration", all_metrics),
                              ("fit", "Fit, in sample", report["fit_ambient_diagnostics"])):
        for name in report["split"][role]:
            windows = data["P"]["by_capture"][name]["negative_windows"]
            cells = " | ".join(d.percent(metric["by_capture"][name]["fpr"]) for metric in data.values())
            lines.append(f"| `{name}` | {title} | {windows} | {cells} |")
    verification = report["stream_verification"]
    lines += ["", "## Freeze handoff", "",
              f"The serialized scorers reproduced scores and decisions over {verification['windows']} DEV windows "
              f"from {verification['captures']} captures, including both ablations. The existing harness supports "
              "the scorer interface.", "",
              "The round-1 freeze already occupies `analysis/cpd/frozen/h2_<method>.json`. The four round-2 "
              "configurations and model artifacts are staged in `analysis/cpd/frozen/h2_round2/`. For a later "
              "confirmatory freeze, the coordinator needs to pin the staged paths and hashes alongside the "
              "protocol, harness and P1b manifest in `h2_freeze.json`, and commit the bundle together.", "",
              "| Method | Configuration | SHA-256 |", "|---|---|---|"]
    for method, item in report["freeze"].items():
        path = item["path"].removeprefix(h.PREFIX)
        lines.append(f"| {method} | [{method} configuration]({path}) | `{item['sha256']}` |")
    lines.append("")
    return "\n".join(lines)


def main():
    previous = json.loads(REPORT.read_bytes())
    if "round1" in previous:
        raise h.EvaluationError("Round 2 has already consumed its DEV tuning budget")
    manifest = d.text_bytes(h.P1B)
    entries = json.loads(manifest)["road"]["captures"]["DEV"]
    roles = h.h2_dev_groups(entries)
    roles["fabrication"] = tuple(sorted(name for name, row in entries.items() if row["type"] == d.FABRICATION))
    if sum(map(len, roles.values())) != len(entries) or len(roles["selection"]) != 8 or len(roles["fabrication"]) != 8:
        raise h.EvaluationError("Unexpected H2 DEV archive inventory")
    # [amendment, pre-freeze review, DEV only, TEST unopened] Round 1 predates the new payload baseline.
    incumbents = {method: round1_candidate(previous, method) for method in ("P", "C1", "C2", "C3")}
    continuous = incumbents["P"]
    keys = [tuple(key) for key in incumbents["C2"].model["keys"]]
    ids = incumbents["C1"].model["ids"]
    fit_entries = {name: entries[name] for name in roles["fit"]}
    options, eligible = discover_discrete(fit_entries, keys)
    profiles = [(gain, cross_id, select_rules(options, gain, cross_id, 0.5))
                for gain in (0.55, 0.85) for cross_id in (True, False)]
    if any(not rules for _, _, rules in profiles):
        raise h.EvaluationError("No clean fit rules for a planned H2 discovery profile")
    extra_keys = {rule[key] for _, _, rules in profiles for rule in rules
                  for key in ("target_key", "predictor_key")}
    grid_keys = sorted(extra_keys | {tuple(key) for key in continuous.model["keys"]})
    inventory = (ids, keys, grid_keys)
    fit = d.load_entries(entries, roles["fit"], inventory)
    calibration = d.load_entries(entries, roles["calibration"], inventory)
    selection = d.load_entries(entries, roles["selection"], inventory)
    tuning = Round2Tuning(previous, calibration, selection)
    tuning.section(f"\n## Round 2\n\n**{d.LABEL}**\n\n"
                   f"Clean fit discovery found {eligible} eligible discrete signals and {len(options)} targets "
                   "with recurrent predictive associations. The P grid crosses two minimum association gains, "
                   "cross-ID or unrestricted predictors, two persistence levels and three fusion settings. "
                   "C1 varies timing tails and pooling, C2 varies envelope tails, rate weights and pooling, and "
                   "C3 varies feature sets, subsample size and forest size. Cumulative numbering includes P0.\n\n"
                   "| Method | Cumulative # | Stage | Configuration | Threshold | Cal. FPR | Masq. TPR |\n"
                   "|---|---:|---|---|---:|---:|---:|")
    physical, ablations = tune_physical(tuning, fit, inventory, continuous, profiles)
    chosen = {"P": physical, **tune_baselines(tuning, fit, ids, keys, incumbents)}
    all_chosen = chosen | ablations
    thresholds = {method: candidate.threshold for method, candidate in all_chosen.items()}
    fit_metrics = d.score_summary(collect(fit, all_chosen, inventory), all_chosen)
    del fit

    fabrication = d.load_entries(entries, roles["fabrication"], inventory)
    evaluation = calibration | selection | fabrication
    rows = collect(evaluation, all_chosen, inventory)
    if h.h2_calibration({name: rows[name] for name in calibration}, all_chosen) != thresholds:
        raise h.EvaluationError("Final DEV thresholds changed after round-2 selection")
    bundle, hashes, definitions = freeze_bundle(chosen, ablations)
    print("Checking serialized round-2 scorers on the DEV window stream", flush=True)
    verification = d.verify_stream(entries, rows, thresholds, definitions)
    metrics = d.score_summary(rows, all_chosen)
    added = tuning.counts - tuning.round1_counts
    report = {
        "label": d.LABEL, "split": roles, "methods": {method: metrics[method] for method in chosen},
        "p_ablations": {method: metrics[method] for method in ablations},
        "configuration_attempts": dict(tuning.counts), "round2_configuration_attempts": dict(added),
        "configurations_evaluated": dict(Counter(previous["configurations_evaluated"]) + added),
        "configuration_log": previous["configuration_log"] + tuning.log,
        "selected_configurations": {method: candidate.number for method, candidate in chosen.items()},
        "selected_parameters": {method: candidate.params for method, candidate in chosen.items()},
        "selected_ablation_configurations": {method: candidate.number for method, candidate in ablations.items()},
        "fit_ambient_diagnostics": fit_metrics,
        "c1_timing_attribution": d.timing_attribution(evaluation, chosen["C1"]),
        "discrete_discovery": {"discovery_hz": DISCOVERY_HZ, "eligible_signals": eligible,
                               "candidate_targets": len(options), "selected_models": signal_rows(physical.model)},
        "reverse_light_diagnostics": reverse_diagnostics(physical.model, physical.params, selection, grid_keys,
                                                        physical.threshold),
        "freeze": hashes, "stream_verification": verification,
        "provenance": {"python": platform.python_version(), "numpy": np.__version__,
                       "p1b_manifest_sha256_lf": d.sha256(manifest),
                       "protocol_sha256_lf": d.sha256(d.text_bytes(h.PREFIX + "h2_protocol.md")),
                       "harness_sha256_lf": d.sha256(d.text_bytes(h.PREFIX + "harness.py")),
                       "round1_source_sha256_lf": d.sha256(d.text_bytes(d.SOURCE))},
        "round1": previous,
    }
    d.write_freeze(bundle)
    (d.HERE / "h2_dev_results.md").write_text(report_md(report), encoding="utf-8")
    REPORT.write_bytes(d.json_bytes(report))
    tuning.section("\nSelected full configurations " + ", ".join(f"{key} #{item.number}" for key, item in chosen.items())
                   + ". The serialized round-2 scorers matched the DEV batch scores and threshold decisions.")
    print("Wrote round-2 DEV reports and hashed freeze bundle", flush=True)


def load_staged(report, method):
    item = report["freeze"][method]
    data = d.text_bytes(item["path"])
    if d.sha256(data) != item["sha256"]:
        raise h.EvaluationError(f"Staged H2 configuration hash mismatch for {method}")
    config = json.loads(data)
    source = config["source"]
    contents = d.text_bytes(source)
    artifacts = {path: (h.ROOT / path).read_bytes() for path in config["files"] if path != source}
    if {source: d.sha256(contents), **{path: d.sha256(blob) for path, blob in artifacts.items()}} != config["files"]:
        raise h.EvaluationError(f"Staged H2 model hash mismatch for {method}")
    return source, contents, config["params"], artifacts


def finish_fusion():
    """Spend the remaining four P configurations on calibration tail allocation."""
    report = json.loads(REPORT.read_bytes())
    if report["round2_configuration_attempts"]["P"] != 26:
        raise h.EvaluationError("Tail allocation requires the first 26 round-2 P configurations")
    entries = json.loads(d.text_bytes(h.P1B))["road"]["captures"]["DEV"]
    roles = report["split"]
    source, contents, params, artifacts = load_staged(report, "P")
    model = json.loads(gzip.decompress(artifacts[params["model_path"]]))
    keys = sorted({tuple(key) for component in ("continuous", "discrete") for key in model[component]["keys"]})
    inventory = ([], [], keys)
    calibration = d.load_entries(entries, roles["calibration"], inventory)
    selection = d.load_entries(entries, roles["selection"], inventory)
    captures = calibration | selection
    continuous = physical_scores(params | {"component": "continuous"}, model, captures, inventory)
    discrete = physical_scores(params | {"component": "discrete"}, model, captures, inventory)
    clean_continuous = np.sort(np.concatenate([continuous[name] for name in calibration]))
    clean_discrete = np.sort(np.concatenate([discrete[name] for name in calibration]))
    allowed = int(len(clean_discrete) * h.H2_FPR)
    tuning = Round2Tuning(report, calibration, selection)
    tuning.round1_counts = Counter(report["round1"]["configuration_attempts"])
    tuning.section("\n### Round 2 tail allocation\n\n"
                   "The initial full scores lost the discrete-only detections when recalibrated together. "
                   "Four additional max-fusion configurations scale the scores using different empirical "
                   "allocations of the total ambient allowance. The fused score still uses one pooled 1% threshold.\n\n"
                   "| Method | Cumulative # | Stage | Configuration | Threshold | Cal. FPR | Masq. TPR |\n"
                   "|---|---:|---|---|---:|---:|---:|")
    incumbent_params = {k: v for k, v in params.items() if k != "model_path"}
    incumbent = d.Candidate(report["selected_configurations"]["P"], incumbent_params, model,
                            report["methods"]["P"]["threshold"],
                            report["methods"]["P"]["by_type"]["masquerade"]["tpr"])
    candidates = [incumbent]
    for reserve in (2, 4, 5, 6):
        cont = clean_continuous[-(allowed - reserve) - 1] / model["continuous_unit"]
        disc = clean_discrete[-reserve - 1] / model["discrete_unit"]
        if disc <= 0:
            raise h.EvaluationError("Tail allocation requires a positive discrete cutoff")
        settings = incumbent_params | {"fusion": "max", "discrete_weight": float(cont / disc),
                                       "discrete_tail_allocation": reserve}
        scores = {name: r.combine(value, discrete[name], model, settings) for name, value in continuous.items()}
        candidates.append(tuning.record(settings, model, "Calibration tail allocation", scores))
    winner = d.best(candidates)
    report["configuration_log"] += tuning.log
    report["configuration_attempts"]["P"] = tuning.counts["P"]
    report["configurations_evaluated"]["P"] += len(tuning.log)
    report["round2_configuration_attempts"]["P"] += len(tuning.log)
    if winner is not incumbent:
        new_params = winner.params | {"model_path": params["model_path"]}
        config = {"label": d.LABEL, "params": new_params, "source": source, "files": report["freeze"]["P"]["files"]}
        config_bytes = d.json_bytes(config)
        config_path = FREEZE_DIR + "tail_allocation/h2_P.json"
        fabrication = d.load_entries(entries, roles["fabrication"], inventory)
        evaluation = captures | fabrication
        rows = collect(evaluation, {"P": winner}, inventory)
        verification = d.verify_stream(entries, rows, {"P": winner.threshold},
                                       {"P": (source, contents, new_params, artifacts)})
        if any(verification[key] != report["stream_verification"][key] for key in ("captures", "windows")):
            raise h.EvaluationError("Tail-allocation verification changed the DEV evaluation inventory")
        if h.h2_calibration({name: rows[name] for name in calibration}, ("P",))["P"] != winner.threshold:
            raise h.EvaluationError("Tail-allocation DEV threshold changed after selection")
        fit = d.load_entries(entries, roles["fit"], inventory)
        report["fit_ambient_diagnostics"]["P"] = d.score_summary(collect(fit, {"P": winner}, inventory),
                                                               {"P": winner})["P"]
        report["methods"]["P"] = d.score_summary(rows, {"P": winner})["P"]
        report["selected_configurations"]["P"] = winner.number
        report["selected_parameters"]["P"] = winner.params
        report["freeze"]["P"] |= {"path": config_path, "sha256": d.sha256(config_bytes)}
        d.write_freeze({config_path: config_bytes})
    report["reverse_light_diagnostics"] = reverse_diagnostics(model, winner.params, selection, keys,
                                                            winner.threshold)
    (d.HERE / "h2_dev_results.md").write_text(report_md(report), encoding="utf-8")
    REPORT.write_bytes(d.json_bytes(report))
    tuning.section(f"\nFinal round-2 selection P #{winner.number}. The tail-allocation settings share "
                   "the same discrete and continuous fits as the ablations.")
    print(f"Completed H2 DEV with P #{winner.number}: {winner.tpr:.2%} masquerade TPR", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--finish-fusion"]:
        finish_fusion()
    elif not sys.argv[1:]:
        main()
        finish_fusion()
    else:
        raise SystemExit("Usage: python -m analysis.cpd.h2_round2_dev [--finish-fusion]")
