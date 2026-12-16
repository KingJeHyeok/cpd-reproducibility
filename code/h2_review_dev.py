"""[amendment, pre-freeze review, DEV only, TEST unopened] Fit the review baselines and stage the H2 freeze."""

from collections import Counter
import gzip
from itertools import product
import json
import platform
import sys

from . import h2_dev_run as d, h2_review_methods as review
import numpy as np


h, m = d.h, d.m
AMENDMENT = "[amendment, pre-freeze review, DEV only, TEST unopened]"
REPORT = d.HERE / "out" / "h2_dev_results.json"
LOG = d.HERE / "h2_dev_log.md"
FREEZE = d.HERE / "h2_freeze.json"
ROUND = "pre_freeze_review"
LEGACY_FUSION = {"components": ["P", "C1"], "bonferroni": 2}
REASONS = {
    "P": "Pin the embedded continuous scorer to its original source.",
    "C2": "Give each signal its own ambient exceedance calibration before aggregation.",
    "C4": "Test how much detection is possible from each signal's own history.",
    "F": "Measure the complementary physical and timing evidence at one ambient FPR.",
}
# The original Markdown log recorded this failed fit outside its tabular rows.
PREFLIGHT_ATTEMPT = {"method": "P", "number": 0, "round": 1, "stage": "Fit preflight",
                     "status": "failed", "params": {"method": "P", "fresh_seconds": 0.25, "lags": [0, 1, 5]},
                     "amendment": AMENDMENT, "reason": d.P_PREFLIGHT}


def stage_config(stem, config, bundle):
    path = h.H2_STAGE + f"h2_{stem}.json"
    data = bundle[path] = d.json_bytes(config)
    return {"path": path, "sha256": d.sha256(data), "files": config.get("files", {})}


def stage_model(method, params, model, bundle):
    path = h.H2_STAGE + f"h2_review_{method}_model.json.gz"
    data = bundle[path] = gzip.compress(d.json_bytes(model), mtime=0)
    return stage_config(f"review_{method}", {
        "label": d.LABEL, "amendment": AMENDMENT, "reason": REASONS[method],
        "source": h.H2_REVIEW_SOURCE, "params": dict(params, model_path=path),
        "files": {h.H2_REVIEW_SOURCE: d.sha256(d.text_bytes(h.H2_REVIEW_SOURCE)),
                  h.H2_CONTINUOUS_SOURCE: d.sha256(d.text_bytes(h.H2_CONTINUOUS_SOURCE)),
                  path: d.sha256(data)},
    }, bundle)


def from_stage(entry, bundle):
    config_path = entry["path"]
    config_bytes = bundle[config_path] if config_path in bundle else d.text_bytes(config_path)
    if d.sha256(config_bytes) != entry["sha256"]:
        raise h.EvaluationError(f"Staged H2 configuration hash mismatch for {config_path}")
    config = json.loads(config_bytes)
    if "source" not in config:
        return config, None
    source = config["source"]
    model = config["params"]["model_path"]
    files = {}
    for path, digest in config["files"].items():
        if path in bundle:
            data = bundle[path]
        else:
            data = (h.ROOT / path).read_bytes() if path == model else d.text_bytes(path)
        if d.sha256(data) != digest:
            raise h.EvaluationError(f"Staged H2 file hash mismatch for {path}")
        files[path] = data
    if config["params"]["method"] == "P" and h.H2_CONTINUOUS_SOURCE in files:
        h.verify_h2_continuous_source(files[model], files[h.H2_CONTINUOUS_SOURCE])
    return config, (source, files.pop(source), config["params"], files)


def read_model(previous, method):
    config, definition = from_stage(previous["freeze"][method], {})
    return config, json.loads(gzip.decompress(definition[3][config["params"]["model_path"]]))


def candidate(params, model, clean, records, scores, log, history):
    method = params["method"]
    number = history.get(method, 0) + 1 + sum(row["method"] == method for row in log)
    limit = h.calibrate_threshold(clean, h.H2_FPR)
    capture_hits = sum(h.h2_capture_delay(scores[name] > limit, row.labels, row.onset_seconds, 1.0) is not None
                       for name, row in records.items())
    attacked = np.concatenate([scores[name][row.labels] > limit for name, row in records.items()])
    clean_attack = np.concatenate([scores[name][~row.labels] > limit for name, row in records.items()])
    result = {"method": method, "number": number, "round": ROUND, "amendment": AMENDMENT,
              "reason": REASONS[method], "params": params, "threshold": limit,
              "calibration_fpr": h.rate(clean > limit), "masquerade_capture_hits": capture_hits,
              "masquerade_captures": len(records), "masquerade_hits": int(attacked.sum()),
              "masquerade_positive_windows": len(attacked), "masquerade_tpr": h.rate(attacked),
              "masquerade_clean_fpr": h.rate(clean_attack)}
    log.append(result)
    print(f"{method} #{number}: {capture_hits}/{len(records)} captures, {attacked.sum()}/{len(attacked)} windows",
          flush=True)
    return result, model


def tune_c2(ambient, selection, keys, fit_names, calibration_names, log, history):
    # [amendment, pre-freeze review, DEV only, TEST unopened] Spend the last six settings on level shifts.
    profiles = (
        ("absolute", (0.0, 0.005, 0.025, 0.05, 0.10, 0.20), (0.0, 0.5, 1.0, 2.0)),
        ("first", (0.005, 0.05), (1.0,)),
        ("previous", (0.005, 0.05), (1.0,)),
        ("window", (0.005, 0.05), (1.0,)),
    )
    candidates = []
    for mode, tails, weights in profiles:
        fit = np.concatenate([review.c2_context(ambient[name].payload, mode) for name in fit_names])
        clean = np.concatenate([review.c2_context(ambient[name].payload, mode) for name in calibration_names])
        test_payload = {name: review.c2_context(row.payload, mode) for name, row in selection.items()}
        for tail in tails:
            envelope = d.fit_c2(fit, keys, tail)
            for weight in weights:
                params = {"method": "C2", "tail": tail, "rate_weight": weight, "context": mode}
                evidence = m.c2_evidence(clean, envelope, params)
                reference = np.sort(evidence, axis=0).T.copy()
                scores = {name: review.c2_scores(m.c2_evidence(payload, envelope, params), reference)
                          for name, payload in test_payload.items()}
                model = dict(envelope, reference=reference)
                candidates.append(candidate(params, model, review.c2_scores(evidence, reference), selection,
                                            scores, log, history))
    winner, model = select(candidates, penalize_false_alarms=True)
    return winner, dict(model, reference=model["reference"].tolist())


def c4_fit(grids, keys, lags, alpha, scale_q):
    groups = []
    for column in range(len(keys)):
        # P's ridge and residual pipeline applied to strictly past samples of one signal.
        try:
            model = m.fit_signal(grids, column, [column], lags, alpha)
        except ValueError as exc:
            if str(exc) != "Correlated group has insufficient varying ridge fit rows":
                raise
            continue
        components = np.concatenate([m.residual_components(*m.predict_signal(grid, model, lags))
                                     for grid in grids])
        if not np.isfinite(components).any(axis=0).all():
            continue
        median, upper = np.nanquantile(components, [0.5, scale_q], axis=0)
        model["residual_center"] = median.tolist()
        model["residual_scale"] = np.maximum(upper - median, [0.01, 0.10, 0.10]).tolist()
        groups.append([model])
    if not groups:
        raise h.EvaluationError("C4 has no eligible signals in the ambient fit split")
    return {"keys": keys, "groups": groups}


def tune_c4(ambient, selection, keys, groups, log, history):
    fit = [ambient[name].grid for name in groups["fit"]]
    records = {name: ambient[name] for name in groups["calibration"]} | selection
    candidates = []
    for lags, alpha, scale_q in product(([1], [1, 5], [1, 5, 10]), (0.001, 0.01), (0.95, 0.99)):
        model = c4_fit(fit, keys, lags, alpha, scale_q)
        for weight in (0.35, 1.0):
            params = {"method": "C4", "lags": lags, "alpha": alpha, "scale_q": scale_q,
                      "temporal_weight": weight, "top": 1}
            scores = {name: m.p_scores(row.grid, model, params) for name, row in records.items()}
            clean = np.concatenate([scores[name] for name in groups["calibration"]])
            candidates.append(candidate(params, model, clean, selection, scores, log, history))
    return select(candidates)


def select(candidates, *, penalize_false_alarms=False):
    if not 1 <= len(candidates) <= 30:
        raise h.EvaluationError("H2 review baselines each allow at most 30 configurations")
    def rank(item):
        row = item[0]
        capture_tpr = row["masquerade_capture_hits"] / row["masquerade_captures"]
        if penalize_false_alarms:
            capture_tpr -= row["masquerade_clean_fpr"]
        return capture_tpr, row["masquerade_tpr"]

    return max(candidates, key=rank)


def frozen_dev(entries, methods, bundle):
    """Replay the review's one-second endpoint for historical results."""
    definitions = {method: from_stage(methods[method], bundle)[1] for method in h.H2_METHODS}
    fusion, _ = from_stage(methods["F"], bundle)
    if fusion["params"] != LEGACY_FUSION:
        raise h.EvaluationError("Unexpected staged H2 fusion parameters")
    rows, calibration = h.h2_score_dev(entries, h._detector_factories(definitions))
    reference = h.h2_fusion_reference(rows, calibration["F"])
    for row in rows.values():
        probabilities = h.h2_upper_tail(row.scores, reference)
        row.scores["F"] = 1 - np.minimum(1, 2 * np.minimum(probabilities["P"], probabilities["C1"]))
    thresholds = {method: h.h2_calibration({name: rows[name] for name in captures}, (method,))[method]
                  for method, captures in calibration.items()}
    by_capture, by_type, paired = {}, {}, []
    for kind in h.H2_ATTACK_TYPES:
        captures = {}
        counted = dict.fromkeys(thresholds, 0)
        for name, row in rows.items():
            if row.kind != kind:
                continue
            decisions = {}
            flags = {method: row.scores[method] > limit for method, limit in thresholds.items()}
            for method, alarm in flags.items():
                delay = h.h2_capture_delay(alarm, row.labels, row.onset_seconds, 1.0)
                counted[method] += delay is not None
                decisions[method] = {"detected": delay is not None, "alarm_delay_seconds": delay}
            captures[name] = {"onset_seconds": row.onset_seconds, "methods": decisions}
            if kind == "masquerade":
                differences = flags["P"][:, None].astype(int) - np.column_stack([flags[m] for m in h.H2_BASELINES])
                paired.append((differences, row.labels))
        by_capture[kind] = captures
        by_type[kind] = {"total": len(captures), "detected": counted}
    means = np.concatenate([differences[labels] for differences, labels in paired]).mean(axis=0)
    comparisons = h.comparison_report(means, h.moving_block_bootstrap(paired), h.H2_BASELINES, 0, 0)
    metrics = {"methods": h.h2_endpoints(rows, thresholds, ambient_by_method=calibration),
               "capture_detection": {"deadline_seconds": 1, "by_capture": by_capture, "by_type": by_type},
               "window_comparisons": {"comparisons": comparisons["comparisons"],
                                      "interpretation": "descriptive within these captures"}}
    return {"thresholds": thresholds, "metrics": metrics}


def summary_tables(dev, history, added, selected):
    metrics = dev["metrics"]
    capture = metrics["capture_detection"]
    methods = metrics["methods"]
    lines = [
        "## Pooled metrics and timely detection", "",
        "Capture hits use a one-second deadline from the first labelled frame. Delays in the pooled table "
        "are median seconds from the start of an attacked-window run to the start of its first flagged "
        "window, with misses out of all runs. AUROC gives half credit for ties.", "",
        "| Method | Masq. captures | Fab. captures | Masq. TPR | Fab. TPR | Cal. ambient FPR | Masq. AUROC | "
        "Fab. AUROC | Masq. delay | Fab. delay |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    def delay(data):
        observed = data["observed"]
        runs = len(observed) + data["misses"]
        misses = f"{data['misses']}/{runs} missed"
        return f"{np.median(observed):g} s · {misses}" if observed else misses

    for method, values in methods.items():
        by_type = values["by_type"]
        mask, fab = (by_type[kind] for kind in ("masquerade", d.FABRICATION))
        counts = [f"{item['detected'][method]}/{item['total']}" for item in capture["by_type"].values()]
        lines.append(f"| {method} | {' | '.join(counts)} | {d.percent(mask['tpr'])} | {d.percent(fab['tpr'])} | "
                     f"{d.percent(by_type['ambient']['fpr'])} | {d.auc(mask['auroc'])} | {d.auc(fab['auroc'])} | "
                     f"{delay(mask['delay_seconds'])} | {delay(fab['delay_seconds'])} |")

    lines += ["", "## Per-capture detections", "",
              "A number is the alarm delay in seconds from capture attack onset to window close. An em dash "
              "indicates a miss within one second. Capture names in the masquerade section omit the "
              "`_masquerade` suffix.", ""]
    for kind, heading in (("masquerade", "Masquerades"), (d.FABRICATION, "Real fabrications")):
        lines += [f"### {heading}", "", "| Capture | P | C1 | C2 | C3 | C4 | F |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for name, row in capture["by_capture"][kind].items():
            delays = (data["alarm_delay_seconds"] for data in row["methods"].values())
            cells = " | ".join("—" if value is None else f"{value:.3f}" for value in delays)
            lines.append(f"| `{name.removesuffix('_masquerade')}` | {cells} |")
        lines.append("")
    lines += ["## Alarms on clean windows", "",
              "| Method | Masq. negative-window FPR | Fab. negative-window FPR |",
              "|---|---:|---:|"]
    for method, values in methods.items():
        by_type = values["by_type"]
        lines.append(f"| {method} | {d.percent(by_type['masquerade']['fpr'])} | "
                     f"{d.percent(by_type[d.FABRICATION]['fpr'])} |")
    lines += ["", "## Cumulative configurations", "",
              "| Method | Historical attempts | Review attempts | Cumulative attempts | Active configuration |",
              "|---|---:|---:|---:|---:|"]
    for method in methods:
        prior, current = history.get(method, 0), added.get(method, 0)
        lines.append(f"| {method} | {prior} | {current} | {prior + current} | {selected[method]} |")
    return lines


def log_table(log):
    lines = ["| Method | Cumulative # | Configuration | Threshold | Cal. FPR | Masq. k/8 | Masq. TPR | "
             "Masq. negative-window FPR |", "|---|---:|---|---:|---:|---:|---:|---:|"]
    for row in log:
        settings = json.dumps({key: value for key, value in row["params"].items() if key != "method"},
                              sort_keys=True)
        lines.append(f"| {row['method']} | {row['number']} | `{settings}` | {row['threshold']:.9g} | "
                     f"{row['calibration_fpr']:.2%} | {row['masquerade_capture_hits']}/8 | "
                     f"{row['masquerade_tpr']:.2%} ({row['masquerade_hits']}/{row['masquerade_positive_windows']}) | "
                     f"{row['masquerade_clean_fpr']:.2%} |")
    return lines


def versions():
    return {"python": platform.python_version(), "numpy": np.__version__}


def main():
    previous = json.loads(REPORT.read_bytes())
    if "review_configuration_attempts" in previous:
        raise h.EvaluationError("H2 review tuning has already been recorded. Use --verify-dev.")
    entries = json.loads(d.text_bytes(h.P1B))["road"]["captures"]["DEV"]
    groups = h.h2_dev_groups(entries)
    p_config, p_model = read_model(previous, "P")
    _, legacy_c2 = read_model(previous, "C2")
    payload_keys = [tuple(key) for key in legacy_c2["keys"]]
    grid_keys = sorted({tuple(key) for role in ("continuous", "discrete") for key in p_model[role]["keys"]})
    inventory = ([], payload_keys, grid_keys)
    ambient = d.load_entries(entries, (*groups["fit"], *groups["calibration"]), inventory)
    selection = d.load_entries(entries, groups["selection"], inventory)
    history, log = previous["configuration_attempts"], []
    c2_fit = [name for name in groups["fit"] if name not in h.H2_C2_CALIBRATION]
    c2, c2_model = tune_c2(ambient, selection, payload_keys, c2_fit, h.H2_C2_CALIBRATION, log, history)
    c4, c4_model = tune_c4(ambient, selection, grid_keys, groups, log, history)
    del ambient, selection

    locked_methods, bundle = previous["freeze"].copy(), {}
    p_config["files"][h.H2_CONTINUOUS_SOURCE] = d.sha256(d.text_bytes(h.H2_CONTINUOUS_SOURCE))
    locked_methods["P"] = stage_config("review_P", dict(p_config, amendment=AMENDMENT, reason=REASONS["P"]), bundle)
    for row, model in ((c2, c2_model), (c4, c4_model)):
        method = row["method"]
        locked_methods[method] = stage_model(method, row["params"], model, bundle)
    locked_methods["F"] = stage_config("F", {"label": d.LABEL, "amendment": AMENDMENT,
                                            "reason": REASONS["F"], "params": LEGACY_FUSION}, bundle)
    dev = frozen_dev(entries, locked_methods, bundle)
    for row in (c2, c4):
        method = row["method"]
        mask = dev["metrics"]["capture_detection"]["by_type"]["masquerade"]
        pooled = dev["metrics"]["methods"][method]["by_type"]["masquerade"]
        if (not np.isclose(dev["thresholds"][method], row["threshold"], rtol=1e-12, atol=1e-12)
                or mask["detected"][method] != row["masquerade_capture_hits"]
                or pooled["tpr"] != row["masquerade_tpr"] or pooled["fpr"] != row["masquerade_clean_fpr"]):
            raise h.EvaluationError(f"Serialized {method} differs from DEV selection scores")
    for method in ("P", "C1", "C3"):
        for kind in ("masquerade", d.FABRICATION):
            if (dev["metrics"]["methods"][method]["by_type"][kind]["tpr"]
                    != previous["methods"][method]["by_type"][kind]["tpr"]):
                raise h.EvaluationError(f"Retained round-2 detector changed its pooled TPR for {method}")

    f = dev["metrics"]["methods"]["F"]["by_type"]
    log.append({"method": "F", "number": 1, "round": ROUND, "amendment": AMENDMENT, "reason": REASONS["F"],
                "params": LEGACY_FUSION, "threshold": dev["thresholds"]["F"], "calibration_fpr": f["ambient"]["fpr"],
                "masquerade_capture_hits": dev["metrics"]["capture_detection"]["by_type"]["masquerade"]["detected"]["F"],
                "masquerade_captures": 8, "masquerade_positive_windows": c2["masquerade_positive_windows"],
                "masquerade_tpr": f["masquerade"]["tpr"],
                "masquerade_clean_fpr": f["masquerade"]["fpr"],
                "masquerade_hits": round(c2["masquerade_positive_windows"] * f["masquerade"]["tpr"])})
    added = Counter(row["method"] for row in log)
    selected = previous["selected_configurations"] | {"C2": c2["number"], "C4": c4["number"], "F": 1}
    inputs = {path: d.sha256(d.text_bytes(path)) for path in h.H2_REQUIRED_INPUTS}
    freeze = {"label": d.LABEL, "amendment": AMENDMENT,
              "reason": "Pin the complete evaluation and require deterministic DEV replay before TEST access.",
              "versions": versions(), "inputs": inputs,
              "methods": {name: {key: item[key] for key in ("path", "sha256")}
                          for name, item in locked_methods.items()},
              "dev": dev}
    report = previous | {
        "label": d.LABEL, "amendment": AMENDMENT, "amendment_reasons": REASONS,
        "round2_before_review": {key: previous[key] for key in (
            "configuration_attempts", "methods", "freeze", "provenance", "stream_verification")},
        "methods": dev["metrics"]["methods"], "capture_detection": dev["metrics"]["capture_detection"],
        "window_comparisons": dev["metrics"]["window_comparisons"], "thresholds": dev["thresholds"],
        "configuration_attempts": dict(Counter(history) + added),
        "configurations_evaluated": dict(Counter(previous["configurations_evaluated"]) + added),
        "review_configuration_attempts": dict(added),
        "configuration_log": [PREFLIGHT_ATTEMPT, *previous["configuration_log"], *log],
        "selected_configurations": selected, "selected_parameters": previous["selected_parameters"] | {
            "C2": c2["params"], "C4": c4["params"], "F": LEGACY_FUSION},
        "freeze": locked_methods, "provenance": {"versions": versions(), "inputs": inputs},
        "split": previous["split"] | {
            "c2_fit": c2_fit,
            "c2_calibration": h.H2_C2_CALIBRATION},
    }
    # Earlier ablations and timing diagnostics belong to rounds 1–2.
    report["round2_before_review"].update({key: report.pop(key) for key in (
        "p_ablations", "fit_ambient_diagnostics", "c1_timing_attribution", "stream_verification")})
    tables = summary_tables(dev, history, added, selected)
    lines = ["# H2 DEV results after pre-freeze review", "", f"**{d.LABEL}**", "",
             f"{AMENDMENT} Report the capture endpoint, repaired C2, temporal-only C4 and fixed fusion F.", "",
             "**Real fabrication.** P flagged 39.38% of attacked windows and C1 flagged 98.96%. "
             "The fabrication captures were scored after selection.", "",
             "P, C1 and C3 carry forward the selected round-2 scorers. C2 uses the basic-long and extended-short "
             "ambient captures for calibration. The other methods use the original two ambient calibration "
             "captures. Pooled ambient FPR is measured on each method's threshold-calibration captures. "
             "The JSON also reports per-capture ambient FPR, attack window metrics and the descriptive "
             "within-capture bootstrap. [DEV results JSON](out/h2_dev_results.json)", "",
             *tables, "", "The historical C2 had 30 attempts with zero positive DEV masquerade windows. Its "
             "30 review attempts use per-signal min-p scoring. The first 24 review settings alarmed on almost "
             "every clean masquerade window. The final six settings centered each signal to assess that effect. "
             "P's historical count includes its failed fit and ablations. F "
             "has one fixed specification and no tuning. [Configuration log](h2_dev_log.md)", ""]
    log_lines = ["", "## Pre-freeze review", "", f"**{d.LABEL}**", "",
                 f"{AMENDMENT} Log the separate C2 and C4 budgets and the fixed F evaluation.", "",
                 *(f"- {method}. {REASONS[method]}" for method in ("C2", "C4", "F")), "",
                 *log_table(log), "", *tables, ""]
    d.write_freeze(bundle)
    FREEZE.write_bytes(d.json_bytes(freeze))
    (d.HERE / "h2_dev_results.md").write_text("\n".join(lines), encoding="utf-8")
    with LOG.open("a", encoding="utf-8") as stream:
        stream.write("\n".join(log_lines))
    REPORT.write_bytes(d.json_bytes(report))
    print("Wrote pre-freeze review DEV reports and H2 freeze manifest", flush=True)


def verify_dev():
    freeze = json.loads(FREEZE.read_bytes())
    from . import h2_round3_dev

    if freeze["amendment"] == h2_round3_dev.AMENDMENT:
        entries = json.loads(d.text_bytes(h.P1B))["road"]["captures"]["DEV"]
        h2_round3_dev.verify_dev(entries)
        return
    h.verify_h2_environment(freeze["versions"])
    for path, digest in freeze["inputs"].items():
        if d.sha256(d.text_bytes(path)) != digest:
            raise h.EvaluationError(f"H2 input hash mismatch for {path}")
    entries = json.loads(d.text_bytes(h.P1B))["road"]["captures"]["DEV"]
    actual = frozen_dev(entries, freeze["methods"], {})
    if actual != freeze["dev"]:
        raise h.EvaluationError("Recomputed H2 DEV thresholds or metrics differ from the freeze")
    print("Verified H2 runtime, hashes and exact DEV thresholds and metrics", flush=True)


if __name__ == "__main__":
    if not sys.argv[1:]:
        main()
    elif sys.argv[1:] == ["--verify-dev"]:
        verify_dev()
    else:
        raise SystemExit("Usage: python -m analysis.cpd.h2_review_dev [--verify-dev]")
