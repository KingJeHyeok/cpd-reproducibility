"""Fit, tune, verify and freeze H2 on the P1b ROAD DEV archives only."""

from collections import defaultdict
from dataclasses import dataclass
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import platform

# The ridge problems are small. Use one BLAS thread for repeatable fitting.
os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np

if __package__:
    from . import h2_methods as m, harness as h
    from .p1b_prepare import correlation_groups
else:
    import h2_methods as m
    import harness as h
    from p1b_prepare import correlation_groups


LABEL = "DEV, development; not confirmatory"
HERE = Path(__file__).resolve().parent
SOURCE = h.PREFIX + "h2_methods.py"
FABRICATION = "targeted fabrication"
SEED = 2026120603
MAX_CONFIGS = 30
P_PREFLIGHT = ("P0 used a 0.25-second freshness limit with 0, 0.1 and 0.5 s ridge inputs. "
               "One discovered three-signal group had fewer than 30 complete, varying fit rows per "
               "predictor. No threshold or attack score was produced. P1–P3 use P1b's 1-second "
               "freshness limit, which supports the group.")


@dataclass
class Archive:
    times: np.ndarray
    ids: np.ndarray
    labels: np.ndarray
    decoded: dict


@dataclass
class Features:
    kind: str
    labels: np.ndarray
    target_ids: tuple
    timing: np.ndarray
    payload: np.ndarray
    grid: np.ndarray
    # [amendment, pre-freeze review, DEV only, TEST unopened] Use the actual labelled onset for DEV selection.
    onset_seconds: float | None = None


@dataclass
class Candidate:
    number: int
    params: dict
    model: dict
    threshold: float
    tpr: float


def read_archive(name, entry):
    path = h.checked_archive(entry, "road", name)
    metadata = h.archive_metadata(path)
    if metadata["capture"] != name or metadata["capture_type"] != entry["type"]:
        raise h.EvaluationError(f"Unexpected DEV metadata for {name}")
    with np.load(path, allow_pickle=False) as data:
        decoded = {info["can_id"]: (data[key + "_frame"], tuple(info["signals"]), data[key + "_values"])
                   for key, info in metadata["signals_by_id"].items()}
        times, ids, labels = (data[key] for key in ("frame_t", "frame_id", "frame_label"))
    if (not len(times) or len(times) != len(ids) or len(times) != len(labels)
            or times[0] != 0 or not np.isfinite(times).all() or (times[1:] < times[:-1]).any()
            or ((labels != 0) & (labels != 1)).any()
            or (entry["type"] == "ambient" and labels.any())):
        raise h.EvaluationError(f"Invalid DEV frame time base or labels for {name}")
    for can_id, (ordinals, names, values) in decoded.items():
        if (values.shape != (len(ordinals), len(names)) or not len(ordinals)
                or len(set(names)) != len(names) or ordinals[-1] >= len(times)
                or (ordinals[1:] <= ordinals[:-1]).any() or (ids[ordinals] != can_id).any()):
            raise h.EvaluationError(f"Invalid DEV signal rows for {name}/{can_id}")
    return Archive(times, ids, labels, decoded)


def signal_name(can_id, name):
    return f"0x{can_id:03X}/{name}"


def signal_key(label):
    can_id, name = label.split("/", 1)
    return int(can_id, 16), name


def pearson_edges(columns, min_overlap):
    if not columns:
        return {}
    names = sorted(columns)
    data = np.column_stack([columns[name] for name in names])
    available = np.isfinite(data).astype(float)
    data = np.nan_to_num(data - np.nanmean(data, axis=0), nan=0)
    overlap = available.T @ available
    divisor = np.maximum(overlap, 1)
    sums = data.T @ available
    variance = (data ** 2).T @ available - sums ** 2 / divisor
    covariance = data.T @ data - sums * sums.T / divisor
    norm = np.sqrt(np.maximum(variance, 0) * np.maximum(variance.T, 0))
    r = np.divide(covariance, norm, out=np.zeros_like(covariance), where=norm > 0)
    matches = np.triu((overlap >= min_overlap) & (np.abs(r) >= 0.90), k=1)
    return {(names[i], names[j]): float(np.clip(r[i, j], -1, 1)) for i, j in zip(*np.where(matches))}


def discover(fit_entries):
    """Apply the P1b recurrence rule anew using the five H2 fit captures."""
    keys, ids = set(), set()
    evidence = defaultdict(list)
    discovery = {}
    for name, entry in fit_entries.items():
        archive = read_archive(name, entry)
        ids.update(map(int, np.unique(archive.ids)))
        spacing = max(1, math.ceil(archive.times[-1] / 512))
        grid = np.arange(spacing, math.floor(archive.times[-1]) + 1, spacing)
        rows = np.searchsorted(archive.times, grid, side="right") - 1
        grid = grid[(rows >= 0) & (grid - archive.times[rows] <= 1)]
        required = max(30, math.ceil(0.8 * len(grid)))
        columns = {}
        for can_id, (ordinals, names, values) in archive.decoded.items():
            keys.update((can_id, signal) for signal in names)
            samples = m.sample_grid(archive.times[ordinals], values, grid, 1, side="right")
            for signal, series in zip(names, samples.T):
                observed = series[np.isfinite(series)]
                if len(observed) >= required and observed.min() < observed.max():
                    columns[signal_name(can_id, signal)] = series
        edges = pearson_edges(columns, required)
        for pair, r in edges.items():
            evidence[pair].append((name, r))
        discovery[name] = {"grid_points": len(grid), "spacing_s": spacing,
                           "eligible_signals": len(columns), "qualifying_pairs": len(edges)}
        print(f"Discovery {name}: {len(edges)} qualifying pairs", flush=True)
        del archive
    groups = {
        "all_pairs": correlation_groups(evidence),
        "cross_id": correlation_groups({pair: values for pair, values in evidence.items()
                                         if signal_key(pair[0])[0] != signal_key(pair[1])[0]}),
    }
    grid_keys = sorted({signal_key(label) for group_set in groups.values()
                        for group in group_set for label in group["signals"]})
    return sorted(ids), sorted(keys), grid_keys, groups, discovery


def extract(archive, kind, ids, keys, grid_keys):
    count = math.floor(archive.times[-1]) + 1
    starts = np.searchsorted(archive.times, np.arange(count + 1))
    # Mark every positive raw row's window, including undecoded traffic.
    positive = archive.labels != 0
    labels = np.zeros(count, dtype=bool)
    labels[archive.times[positive].astype(int)] = True
    if starts[-1] != len(archive.times):
        raise h.EvaluationError("DEV feature windows do not cover the capture")
    targets = tuple(map(int, np.unique(archive.ids[positive])))
    timing = np.full((count, len(ids), m.TIMING_WIDTH), np.nan)
    id_index = {can_id: column for column, can_id in enumerate(ids)}
    for can_id, indices in m.id_partitions(archive.ids):
        if can_id in id_index:
            seconds, features = m.timing_features(archive.times[indices])
            timing[seconds, id_index[can_id]] = features
    payload = np.full((count, len(keys), m.PAYLOAD_WIDTH), np.nan)
    grid = np.full((count * m.GRID_HZ, len(grid_keys)), np.nan)
    close = np.arange(1, len(grid) + 1) / m.GRID_HZ
    payload_columns = m.signal_columns(keys)
    grid_columns = m.signal_columns(grid_keys)
    for can_id, (ordinals, names, values) in archive.decoded.items():
        times = archive.times[ordinals]
        destinations, sources = m.columns_present(payload_columns.get(can_id, ()), names)
        if destinations:
            seconds, features = m.payload_features(times, values[:, sources].astype(float))
            payload[seconds[:, None], destinations] = features
        destinations, sources = m.columns_present(grid_columns.get(can_id, ()), names)
        if destinations:
            grid[:, destinations] = m.sample_grid(times, values[:, sources], close)
    onset = float(archive.times[np.argmax(positive)]) if positive.any() else None
    return Features(kind, labels, targets, timing, payload, grid, onset)


def load_entries(entries, names, inventory):
    result = {}
    for name in names:
        entry = entries[name]
        result[name] = extract(read_archive(name, entry), entry["type"], *inventory)
        print(f"Prepared DEV {name}: {len(result[name].labels)} windows", flush=True)
    return result


def quantiles(features, probabilities):
    result = np.zeros((len(probabilities), *features.shape[1:]))
    valid = np.zeros(features.shape[1:], dtype=bool)
    for index in np.ndindex(features.shape[1:]):
        values = features[(slice(None), *index)]
        observed = values[np.isfinite(values)]
        if len(observed) >= 30:
            result[(slice(None), *index)] = np.quantile(observed, probabilities)
            valid[index] = True
    return result, valid


def fit_c1(timing, ids, tail):
    (low, q25, q75, high), valid = quantiles(timing, [tail, 0.25, 0.75, 1 - tail])
    return {"ids": ids, "low": low.tolist(), "high": high.tolist(), "valid": valid.tolist(),
            "scale": np.maximum(q75 - q25, 0.10).tolist()}


def fit_c2(payload, keys, tail):
    (low, q10, q50, q90, high), valid = quantiles(payload[:, :, :3], [tail, 0.10, 0.50, 0.90, 1 - tail])
    scale = np.maximum(q90 - q10, np.maximum(1.0, np.abs(q50) * 0.001))
    scale[:, 2] = np.maximum(q90[:, 2] - q10[:, 2], 0.50)
    return {"keys": keys, "low": low.tolist(), "high": high.tolist(), "valid": valid.tolist(),
            "scale": scale.tolist()}


def run_scores(params, model, captures):
    name = params["method"]
    forest = m.ForestScorer(model) if name == "C3" else None
    result = {}
    for capture_name, record in captures.items():
        if name == "P":
            scores = m.p_scores(record.grid, model, params)
        elif name == "C1":
            scores = m.top_mean(m.c1_evidence(record.timing, model, params), params["top"])
        elif name == "C2":
            scores = m.top_mean(m.c2_evidence(record.payload, model, params), params["top"])
        else:
            scores = forest(m.c3_features(record.payload, record.timing, params["features"]))
        if scores.shape != record.labels.shape or not np.isfinite(scores).all():
            raise h.EvaluationError(f"Invalid DEV scores for {name}/{capture_name}")
        result[capture_name] = scores
    return result


class Tuning:
    def __init__(self, calibration, selection):
        self.calibration = calibration
        self.selection = selection
        self.log = []
        self.counts = defaultdict(int)
        self.path = HERE / "h2_dev_log.md"
        self.path.write_text(
            f"# H2 tuning log\n\n**{LABEL}**\n\n"
            "Each row uses a threshold from the two held-out ambient captures and pooled TPR "
            "on the eight DEV masquerades. The first configuration wins ties. The fabrication "
            "captures are evaluated after selection. Ablations count toward P's budget and are "
            "excluded from full-method selection.\n\n"
            f"{P_PREFLIGHT}\n\n"
            "| Method | # | Stage | Configuration | Threshold | Cal. FPR | Masq. TPR |\n"
            "|---|---:|---|---|---:|---:|---:|\n", encoding="utf-8")

    def evaluate(self, params, model, stage):
        name = params["method"]
        self.counts[name] += 1
        number = self.counts[name]
        if number > MAX_CONFIGS:
            raise h.EvaluationError(f"Configuration budget exceeded for {name}")
        clean = run_scores(params, model, self.calibration)
        threshold = h.calibrate_threshold(np.concatenate(list(clean.values())), h.H2_FPR)
        fpr = float(np.mean(np.concatenate(list(clean.values())) > threshold))
        attack = run_scores(params, model, self.selection)
        hits = np.concatenate([score[self.selection[capture].labels] > threshold
                               for capture, score in attack.items()])
        tpr = float(hits.mean())
        row = {"method": name, "number": number, "stage": stage, "params": params,
               "threshold": threshold, "calibration_fpr": fpr, "masquerade_tpr": tpr,
               "masquerade_hits": int(hits.sum()), "masquerade_positive_windows": len(hits)}
        self.log.append(row)
        settings = json.dumps({k: v for k, v in params.items() if k != "method"}, sort_keys=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(f"| {name} | {number} | {stage} | `{settings}` | {threshold:.8g} | "
                         f"{fpr:.2%} | {tpr:.2%} ({hits.sum()}/{len(hits)}) |\n")
        print(f"{name} #{number} {stage}: {tpr:.2%} DEV masquerade TPR", flush=True)
        return Candidate(number, params, model, threshold, tpr)


def best(candidates):
    return h.select_candidate(candidates, lambda item: item.tpr)


def tune_physical(tuning, fit, grid_keys, groups):
    grids = [record.grid for record in fit.values()]
    positions = {key: i for i, key in enumerate(grid_keys)}
    cache = {}

    def evaluate(stage, *, group_mode="all_pairs", lags=(0, 1, 5), alpha=0.001,
                 scale_q=0.95, temporal_weight=1.0, top=1, single_group=None):
        signature = (group_mode, lags, alpha, scale_q)
        if signature not in cache:
            cache[signature] = [m.fit_group(grids, [positions[signal_key(label)] for label in group["signals"]],
                                            lags, alpha, scale_q) for group in groups[group_mode]]
        fitted = cache[signature]
        if single_group is not None:
            fitted = [fitted[single_group - 1]]
        params = {"method": "P", "group_mode": group_mode, "lags": list(lags), "alpha": alpha,
                  "scale_q": scale_q, "temporal_weight": temporal_weight, "top": top}
        if single_group is not None:
            params["single_group"] = single_group
        model = {"keys": grid_keys, "groups": fitted}
        return tuning.evaluate(params, model, stage)

    iteration1 = [evaluate("P1 complete-link", **settings) for settings in (
        {}, {"top": 3}, {"temporal_weight": 0.35}, {"lags": (0, 1)},
    )]
    iteration2 = [evaluate("P2 cross-ID evidence", group_mode="cross_id", **settings) for settings in (
        {}, {"top": 3}, {"temporal_weight": 0.35}, {"lags": (0, 1)},
    )] if groups["cross_id"] else []
    seed = best(iteration1 + iteration2)
    settings = {k: v for k, v in seed.params.items() if k != "method"}
    settings["lags"] = tuple(settings["lags"])
    iteration3 = [evaluate("P3 fit scaling and ridge", **(settings | change)) for change in (
        {"scale_q": 0.90}, {"scale_q": 0.99}, {"alpha": 0.01}, {"alpha": 0.0001},
    )]
    chosen = best(iteration1 + iteration2 + iteration3)
    settings = {k: v for k, v in chosen.params.items() if k != "method"}
    settings["lags"] = tuple(settings["lags"])
    no_lags = evaluate("Ablation no lags", **(settings | {"lags": (0,)}))
    no_temporal = evaluate("Ablation no temporal", **(settings | {"temporal_weight": 0.0}))
    group_set = groups[settings["group_mode"]]
    available = MAX_CONFIGS - tuning.counts["P"] - 1  # Include the failed P0 fit in the budget.
    # correlation_groups orders by recurrence support and then |r| on clean fit.
    group_ids = range(1, min(len(group_set), available) + 1)
    singles = [evaluate("Ablation single group", **(settings | {"top": 1, "single_group": i}))
               for i in group_ids]
    return chosen, {"no_lags": no_lags, "no_temporal": no_temporal, "single_best_group": best(singles)}, {
        "single_groups_considered": len(singles), "single_groups_available": len(group_set),
        "iteration_winners": {"P1": best(iteration1).number,
                              "P2": best(iteration2).number if iteration2 else None,
                              "P3": best(iteration3).number},
    }


def tune_baselines(tuning, fit, ids, keys):
    timing = np.concatenate([record.timing for record in fit.values()])
    payload = np.concatenate([record.payload for record in fit.values()])
    c1, c2, c3 = [], [], []
    for tail in (0.01, 0.05, 0.0):
        model = fit_c1(timing, ids, tail)
        for top, center in ((1, True), (3, False)):
            c1.append(tuning.evaluate({"method": "C1", "tail": tail, "top": top, "use_center": center},
                                      model, "Timing limits"))
    for tail in (0.0, 0.005, 0.025):
        model = fit_c2(payload, keys, tail)
        for top, rate_weight in ((1, 1.0), (3, 0.5)):
            c2.append(tuning.evaluate({"method": "C2", "tail": tail, "top": top, "rate_weight": rate_weight},
                                      model, "Range and rate limits"))
    for mode in ("payload", "mixed"):
        data = m.c3_features(payload, timing, mode)
        for trees, size in ((64, 128), (96, 256), (128, 512)):
            model = m.fit_forest(data, trees, size, SEED)
            model.update({"ids": ids, "keys": keys})
            c3.append(tuning.evaluate({"method": "C3", "features": mode, "trees": trees,
                                      "sample_size": size, "seed": SEED}, model, "Isolation Forest"))
    return {"C1": best(c1), "C2": best(c2), "C3": best(c3)}


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def text_bytes(relative):
    return (h.ROOT / relative).read_bytes().replace(b"\r\n", b"\n")


def prepare_freeze(chosen, groups):
    source = text_bytes(SOURCE)
    bundle, definitions, hashes = {}, {}, {}
    for method, candidate in chosen.items():
        base = f"{h.PREFIX}frozen/h2_{method}"
        config_path, model_path = base + ".json", base + "_model.json.gz"
        model = candidate.model
        if method == "P":
            model = model | {"discovery": groups[candidate.params["group_mode"]]}
        model_bytes = gzip.compress(json_bytes(model), mtime=0)
        params = candidate.params | {"model_path": model_path}
        config = {"params": params, "source": SOURCE,
                  "files": {SOURCE: sha256(source), model_path: sha256(model_bytes)}}
        bundle[model_path] = model_bytes
        bundle[config_path] = config_bytes = json_bytes(config)
        hashes[method] = {"path": config_path, "sha256": sha256(config_bytes), "files": config["files"]}
        definitions[method] = (SOURCE, source, params, {model_path: model_bytes})
    return bundle, definitions, hashes


def collect(captures, chosen):
    scores = {method: run_scores(candidate.params, candidate.model, captures)
              for method, candidate in chosen.items()}
    return {capture: h.RoadScores(features.kind, features.labels,
                                  {method: values[capture] for method, values in scores.items()})
            for capture, features in captures.items()}


def verify_stream(entries, expected, thresholds, definitions):
    factories = h._detector_factories(definitions)
    streamed = h._score_road({name: entries[name] for name in expected}, factories, split="DEV")
    for name, scores in streamed.items():
        np.testing.assert_array_equal(scores.labels, expected[name].labels, err_msg=name)
        for method, stream_score in scores.scores.items():
            expected_score = expected[name].scores[method]
            np.testing.assert_allclose(stream_score, expected_score, rtol=1e-10, atol=1e-10,
                                       err_msg=f"{method}/{name}")
            np.testing.assert_array_equal(stream_score > thresholds[method], expected_score > thresholds[method],
                                          err_msg=f"Decision mismatch for {method}/{name}")
    return {"captures": len(streamed), "windows": sum(len(row.labels) for row in streamed.values()),
            "methods": list(factories)}


def timing_attribution(captures, candidate):
    model, params, threshold = candidate.model, candidate.params, candidate.threshold
    diagnostics = {}
    for name, record in captures.items():
        if not record.target_ids:
            continue
        timing = record.timing[record.labels]
        evidence = m.c1_evidence(timing, model, params)
        flags = m.top_mean(evidence, params["top"]) > threshold
        columns = [model["ids"].index(i) for i in record.target_ids if i in model["ids"]]
        without_target = evidence.copy()
        without_target[:, columns] = 0
        target_needed = flags & (m.top_mean(without_target, params["top"]) <= threshold)
        limits = np.asarray(model["low"])[columns, 0]
        valid = np.asarray(model["valid"])[columns, 0]
        short = ((timing[:, columns, 0] < limits) & valid).any(axis=1)
        diagnostics[name] = {"type": record.kind, "positive_windows": len(flags),
                             "flagged_positive_windows": int(flags.sum()),
                             "target_id_required_for_flag": int(target_needed.sum()),
                             "target_id_required_with_short_min_gap": int((target_needed & short).sum())}
    return diagnostics


def score_summary(rows, chosen):
    endpoints = h.h2_endpoints(rows, {key: value.threshold for key, value in chosen.items()})
    by_type = defaultdict(list)
    for row in rows.values():
        by_type[row.kind].append(row.labels)
    for method in endpoints.values():
        label_sets = {"by_type": {name: np.concatenate(labels) for name, labels in by_type.items()},
                      "by_capture": {name: row.labels for name, row in rows.items()}}
        for level, sets in label_sets.items():
            for name, labels in sets.items():
                metrics = method[level][name]
                metrics["positive_windows"] = int(labels.sum())
                metrics["negative_windows"] = int((~labels).sum())
                observed = metrics["delay_seconds"]["observed"]
                metrics["delay_seconds"]["median"] = float(np.median(observed)) if observed else None
                metrics["delay_seconds"]["runs"] = len(observed) + metrics["delay_seconds"]["misses"]
    return endpoints


def percent(value):
    return "—" if value is None else f"{value:.2%}"


def number(value, precision=3):
    return "—" if value is None else f"{value:.{precision}g}"


def delay(metrics):
    timing = metrics["delay_seconds"]
    if not timing["runs"]:
        return "—"
    missed = f"{timing['misses']}/{timing['runs']} missed"
    return missed if timing["median"] is None else f"{number(timing['median'])} s · {missed}"


def auc(value):
    return "—" if value is None else f"{value:.5f}"


def pooled_table(metrics):
    lines = ["| Method | Masq. TPR | Fabrication TPR | Cal. ambient FPR | Masq. AUROC | Fab. AUROC | "
             "Masq. delay | Fab. delay |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for method, data in metrics.items():
        types = data["by_type"]
        masquerade, fabrication = types["masquerade"], types[FABRICATION]
        lines.append(f"| {method} | {percent(masquerade['tpr'])} | {percent(fabrication['tpr'])} | "
                     f"{percent(types['ambient']['fpr'])} | {auc(masquerade['auroc'])} | "
                     f"{auc(fabrication['auroc'])} | {delay(masquerade)} | {delay(fabrication)} |")
    return lines


def short_capture_cell(metrics):
    return (f"{percent(metrics['tpr'])} / {percent(metrics['fpr'])} / {auc(metrics['auroc'])} / "
            f"{delay(metrics)}")


def report_md(report):
    methods = report["methods"]
    ablations = report["p_ablations"]
    roles = report["split"]
    iterations = report["p_iterations"]
    discovery = report["correlation_discovery"]
    c1 = report["c1_timing_attribution"]
    labels = {"no_lags": "P without lags", "no_temporal": "P without temporal features",
              "single_best_group": "P with the best single group"}
    counts = methods["P"]["by_type"]
    lines = ["# H2 detector development", "", f"**{LABEL}**", "",
             f"Calibration used {counts['ambient']['negative_windows']} windows from the two specified "
             f"ambient captures. Selection used {counts['masquerade']['positive_windows']} attacked "
             "masquerade windows. Fabrication was scored after selection. AUROC pools positive and "
             "negative windows within each attack type. Delays show the median among detected runs "
             "and the number of missed runs. A dash indicates an undefined metric.", "",
             *pooled_table(methods), "", "## P ablations", "",
             "Each ablation uses the full P configuration with the stated component removed "
             "and recalibrates the threshold on the same ambient windows.", "",
             *pooled_table({labels[key]: value for key, value in ablations.items()}), ""]
    group = iterations["single_best_group_signals"]
    lines += [f"The single-group ablation tested {iterations['single_groups_considered']} of "
              f"{iterations['single_groups_available']} groups in the selected group set. The shortlist "
              "used clean fit edge support and absolute correlation in P1b order. DEV masquerade TPR "
              f"selected group {iterations['single_best_group_id']} ({', '.join(f'`{s}`' for s in group)}).", "",
              "## Development iterations", "",
              f"1. {P_PREFLIGHT}",
              f"2. P1 used {discovery['group_counts']['all_pairs']} complete-link groups. It tried different "
              f"lag lengths, group aggregation and temporal weights. The stage winner was configuration "
              f"{iterations['iteration_winners']['P1']}.",
              f"3. P2 repeated the same comparison with {discovery['group_counts']['cross_id']} groups whose "
              f"members have distinct CAN IDs. The stage winner was configuration "
              f"{iterations['iteration_winners']['P2']}.",
              "4. P3 varied the residual scale quantile and ridge penalty around the winner of P1 and P2. "
              f"The stage winner was configuration {iterations['iteration_winners']['P3']} and full P "
              f"froze configuration {report['selected_configurations']['P']}.", "",
              "P uses a causal 10 Hz grid, "
              "fresh decoded values, ridge fits from other group members, and clean-fit residual scales. "
              "Temporal features score disagreement in rates and a flat target while peer-predicted values "
              "move. Anonymous DBC names and replicated correlations establish statistical consistency. "
              "Their physical meaning remains unverified. [Configuration log](h2_dev_log.md)", "",
              "C1 learns per-ID inter-arrival envelopes. C2 learns per-signal ranges and absolute rate "
              "limits. C3 uses random-feature, random-cut isolation trees with fitted median imputation "
              "and the expected path-length correction. All detectors reset at the capture boundary.", "",
              "## C1 timing artefacts", "",
              "The attribution count requires a flagged attacked window to fall below the cutoff when "
              "the labelled CAN ID's timing evidence is removed from the score. The short-gap count adds "
              "the requirement that the ID's minimum observed gap falls below its fitted envelope. Timing "
              "alarms outside this attribution can reflect other traffic or ordinary changes in cadence.", "",
              "| Capture | Flagged attacked windows | Target timing required | With short gap |",
              "|---|---:|---:|---:|"]
    for name, metrics in c1.items():
        lines.append(f"| `{name}` | {metrics['flagged_positive_windows']}/{metrics['positive_windows']} | "
                     f"{metrics['target_id_required_for_flag']} | "
                     f"{metrics['target_id_required_with_short_min_gap']} |")
    lines += [""]
    for kind, title in (("masquerade", "masquerades"), (FABRICATION, "fabrications")):
        attributable = [f"`{name}`" for name, metric in c1.items()
                        if metric["type"] == kind and metric["target_id_required_for_flag"]]
        if attributable:
            subset = [metric for metric in c1.values() if metric["type"] == kind]
            flagged = sum(metric["flagged_positive_windows"] for metric in subset)
            attributed = sum(metric["target_id_required_for_flag"] for metric in subset)
            lines.append(f"C1's target-ID timing evidence was necessary for {attributed} of {flagged} "
                         f"flagged attacked windows in these DEV {title} — {', '.join(attributable)}.")
        else:
            lines.append(f"No DEV {title} had an attacked window flagged specifically because of "
                         "the labelled ID's timing evidence.")
    lines += ["", "## Per-capture results", "",
              "Each attack-capture cell shows TPR / FPR on its own negative windows / AUROC / delay. "
              "The JSON includes counts and every observed run delay, plus per-capture ablations.", ""]
    for role, heading in (("selection", "Masquerade selection"), ("fabrication", "Real fabrication")):
        lines += [f"### {heading}", "", "| Capture | Positive / negative | P | C1 | C2 | C3 |",
                  "|---|---:|---|---|---|---|"]
        for name in roles[role]:
            reference = methods["P"]["by_capture"][name]
            cells = " | ".join(short_capture_cell(methods[key]["by_capture"][name]) for key in methods)
            lines.append(f"| `{name}` | {reference['positive_windows']} / {reference['negative_windows']} | {cells} |")
        lines.append("")
    lines += ["### Ambient captures", "", "| Capture | Role | Windows | P FPR | C1 FPR | C2 FPR | C3 FPR |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for role, dataset in (("Calibration", methods), ("Fit, in sample", report["fit_ambient_diagnostics"])):
        captures = roles["calibration" if role == "Calibration" else "fit"]
        for name in captures:
            reference = dataset["P"]["by_capture"][name]
            cells = " | ".join(percent(dataset[key]["by_capture"][name]["fpr"]) for key in methods)
            lines.append(f"| `{name}` | {role} | {reference['negative_windows']} | {cells} |")
    verified = report["stream_verification"]
    lines += ["", "## Protocol and freeze handoff", "",
              f"Frozen window scorers matched the tuning scores and threshold decisions on every DEV "
              f"evaluation window ({verified['windows']} windows from {verified['captures']} captures). "
              "The existing harness supports these factories.", "",
              "The P1b descriptive groups used all seven DEV ambient captures. H2 rediscovered groups "
              "on the five fit captures to preserve the calibration split. Fabrication labels follow P1b "
              "metadata and those decodes lack an independent publisher CSV. The pooled ambient FPR here "
              "is the calibration FPR.", "",
              "The protocol treats masquerade as the timing-preserving analogue. The target-ID timing "
              "diagnostic above found short gaps in labelled DEV masquerade windows. Interpret C1's "
              "masquerade detections in light of those artefacts.", "",
              "The four working-tree freeze configurations and model artifacts are hashed. Before a "
              "later confirmatory run, the coordinator needs to pin the settled harness, protocol, P1b "
              "manifest and four configuration hashes in `h2_freeze.json` and commit the bundle together.", ""]
    return "\n".join(lines)


def write_freeze(bundle):
    for relative, data in bundle.items():
        path = h.ROOT / relative
        if path.exists() and path.read_bytes() != data:
            raise h.EvaluationError(f"Existing freeze differs: {relative}")
    for relative, data in bundle.items():
        path = h.ROOT / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)


def main():
    manifest_bytes = text_bytes(h.P1B)
    entries = json.loads(manifest_bytes)["road"]["captures"]["DEV"]
    roles = h.h2_dev_groups(entries)
    roles["fabrication"] = tuple(sorted(name for name, entry in entries.items() if entry["type"] == FABRICATION))
    if len(roles["selection"]) != 8 or len(roles["fabrication"]) != 8 or len(entries) != 23:
        raise h.EvaluationError("Unexpected P1b DEV ROAD capture inventory")
    ids, keys, grid_keys, groups, discovery = discover({name: entries[name] for name in roles["fit"]})
    inventory = (ids, keys, grid_keys)
    fit = load_entries(entries, roles["fit"], inventory)
    calibration = load_entries(entries, roles["calibration"], inventory)
    selection = load_entries(entries, roles["selection"], inventory)
    tuning = Tuning(calibration, selection)
    physical, ablations, iterations = tune_physical(tuning, fit, grid_keys, groups)
    chosen = {"P": physical, **tune_baselines(tuning, fit, ids, keys)}
    thresholds = {method: candidate.threshold for method, candidate in chosen.items()}
    fit_metrics = score_summary(collect(fit, chosen), chosen)
    del fit
    fabrication = load_entries(entries, roles["fabrication"], inventory)
    evaluation = {**calibration, **selection, **fabrication}
    rows = collect(evaluation, chosen)
    if h.h2_calibration({name: rows[name] for name in calibration}, chosen) != thresholds:
        raise h.EvaluationError("Final DEV thresholds changed after selection")
    bundle, definitions, hashes = prepare_freeze(chosen, groups)
    print("Checking serialized scorers against the DEV window stream", flush=True)
    verification = verify_stream(entries, rows, thresholds, definitions)
    single = ablations["single_best_group"].params["single_group"]
    iterations["single_best_group_id"] = single
    iterations["single_best_group_signals"] = groups[physical.params["group_mode"]][single - 1]["signals"]
    iterations["fit_preflight"] = P_PREFLIGHT
    report = {
        "label": LABEL, "split": roles, "methods": score_summary(rows, chosen),
        "p_ablations": score_summary(collect(evaluation, ablations), ablations),
        "fit_ambient_diagnostics": fit_metrics,
        "c1_timing_attribution": timing_attribution(evaluation, chosen["C1"]),
        "correlation_discovery": {"captures": discovery, "group_counts": {k: len(v) for k, v in groups.items()},
                                  "groups": groups},
        "p_iterations": iterations,
        "selected_configurations": {key: candidate.number for key, candidate in chosen.items()},
        "selected_ablation_configurations": {key: candidate.number for key, candidate in ablations.items()},
        "configurations_evaluated": dict(tuning.counts), "configuration_log": tuning.log,
        "configuration_attempts": dict(tuning.counts) | {"P": tuning.counts["P"] + 1},
        "freeze": hashes, "stream_verification": verification,
        "provenance": {"python": platform.python_version(), "numpy": np.__version__,
                       "p1b_manifest_sha256_lf": sha256(manifest_bytes),
                       "protocol_sha256_lf": sha256(text_bytes(h.PREFIX + "h2_protocol.md"))},
    }
    write_freeze(bundle)
    (HERE / "h2_dev_results.md").write_text(report_md(report), encoding="utf-8")
    (HERE / "out" / "h2_dev_results.json").write_bytes(json_bytes(report))
    with tuning.path.open("a", encoding="utf-8") as stream:
        stream.write("\nFrozen full configurations " + ", ".join(f"{key} #{value.number}"
                     for key, value in chosen.items()) + ".\n")
    print("Wrote DEV reports and hashed detector bundles", flush=True)


if __name__ == "__main__":
    main()
