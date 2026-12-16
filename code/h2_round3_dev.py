"""[amendment, round 3, DEV only, TEST unopened] Select and replay H2 on DEV."""

from collections import Counter
from dataclasses import replace
import gzip
import json
import math
import sys

import numpy as np

from . import h2_review_dev as old, h2_round3_methods as fixed


d, h, base, review = old.d, old.h, old.m, old.review
AMENDMENT = "[amendment, round 3, DEV only, TEST unopened]"
ROUND = "round_3"
COUNT_ROUND = "fusion_count_bug_fix"
COUNT_AMENDMENT = "[2026-12-07, joint freeze amendment, DEV only, TEST unopened]"
P_SHARES_BPS = (15, 20, 30, 40, 50, 60, 70, 80, 85)
REASONS = {
    "endpoint": "Require clean performance and allow time for more than one causal window to close.",
    "C2": "Repair calibration transfer and separate the per-signal reference from the threshold capture.",
    "F": "Calibrate the physical and timing branches directly under a shared ambient budget.",
    "primary": "F tests incremental value over a timing IDS by combining physical and timing evidence.",
    "freeze": "Pin the amended bundle and require exact serialized DEV replay before claiming a run.",
}


def ranked_c2(features, model, params):
    evidence = base.c2_evidence(features, model, params)
    return fixed.c2_score(evidence, params, model, vars(base), vars(review))


def configuration_result(method, number, params, rows, threshold, ambient, *, round_name=ROUND):
    endpoint = h.h2_capture_results(rows, {method: threshold}, ambient_by_method={method: ambient})
    attacks = [row for row in rows.values() if row.kind in h.H2_ATTACK_TYPES and h.h2_scorable(row)]
    pooled_tpr = h.rate(np.concatenate([row.scores[method][row.labels] > threshold for row in attacks]))
    masquerade_tpr = h.rate(np.concatenate([row.scores[method][row.labels] > threshold
                                            for row in attacks if row.kind == "masquerade"]))
    return {
        "label": d.LABEL, "amendment": AMENDMENT if round_name == ROUND else COUNT_AMENDMENT,
        "reason": REASONS[method], "round": round_name,
        "method": method, "number": number, "params": params, "threshold": threshold,
        "capture_hits": {kind: endpoint["by_type"][kind]["detected"][method] for kind in h.H2_ATTACK_TYPES},
        "scorable_captures": {kind: endpoint["by_type"][kind]["total"] for kind in h.H2_ATTACK_TYPES},
        "pooled_capture_hits": endpoint["pooled"]["detected"][method],
        "pooled_tpr": pooled_tpr, "masquerade_tpr": masquerade_tpr,
        "gate": endpoint["false_alarm_gate"][method],
    }


def c2_diagnosis(rows, params, model, threshold):
    selected = [row for row in rows.values() if row.kind == "masquerade"]
    clean = np.concatenate([review.c2_context(row.payload, params["context"])[~row.labels]
                            for row in selected])
    evidence = base.c2_evidence(clean, model, params)
    reference = np.asarray(model["reference"])
    sources = {}
    for can_id, signal in sorted(fixed.EXCLUDED_SIGNALS):
        idx = model["keys"].index([can_id, signal])
        observed = np.concatenate([review.c2_context(rows[name].payload, params["context"])[:, idx, :3]
                                   for name in h.H2_C2_CALIBRATION])
        sources[d.signal_name(can_id, signal)] = {
            "clean_masquerade_windows_above_reference_max": int((evidence[:, idx] > reference[idx, -1]).sum()),
            "finite_ambient_windows_per_feature": np.isfinite(observed).sum(axis=0).tolist(),
            "ambient_feature_maxima": np.nanmax(observed, axis=0).tolist(),
            "clean_masquerade_feature_maxima": np.nanmax(clean[:, idx, :3], axis=0).tolist(),
            "ambient_distinct_evidence_values": len(np.unique(reference[idx])),
            "target_id_in_any_dev_attack": any(can_id in row.target_ids for row in rows.values()),
        }
    clean_flags = ranked_c2(clean, model, params) > threshold
    return {"clean_masquerade_windows": len(clean_flags), "clean_masquerade_alarms": int(clean_flags.sum()),
            "reference_windows": reference.shape[1], "signals": sources}


def tune_c2(entries, previous, road_rows):
    old_config, old_model = old.read_model(previous, "C2")
    keys = old_model["keys"]
    records = d.load_entries(entries, sorted(entries), ([], keys, []))
    diagnosis = c2_diagnosis(records, old_config["params"], old_model, previous["thresholds"]["C2"])
    keep = [i for i, key in enumerate(keys) if tuple(key) not in fixed.EXCLUDED_SIGNALS]
    keys = [keys[i] for i in keep]
    fit_names = previous["split"]["c2_fit"]
    names = sorted(set(road_rows) | set(fit_names))
    for name, row in road_rows.items():
        np.testing.assert_array_equal(row.labels, records[name].labels)
    candidates = [row for row in previous["configuration_log"] if row["method"] == "C2"]
    if len(candidates) != previous["configuration_attempts"]["C2"]:
        raise h.EvaluationError("Incomplete historical C2 configuration grid")
    models, log = {}, []
    for context in dict.fromkeys(row["params"].get("context", "absolute") for row in candidates):
        features = {name: review.c2_context(records[name].payload[:, keep], context) for name in names}
        fit = np.concatenate([features[name] for name in fit_names])
        reference = features[h.H2_C2_REFERENCE]
        calibration = features[h.H2_C2_THRESHOLD]
        support = fixed.supported_features(fit) & fixed.supported_features(reference) & fixed.supported_features(calibration)
        envelopes = {}
        for original in candidates:
            params = original["params"] | {"method": "C2"}
            if params.get("context", "absolute") != context:
                continue
            tail = params["tail"]
            if tail not in envelopes:
                model = d.fit_c2(fit, keys, tail)
                model["valid"] = (np.asarray(model["valid"]) & support).tolist()
                envelopes[tail] = model
            model = dict(envelopes[tail])
            if "top" not in params:
                model["reference"] = np.sort(base.c2_evidence(reference, model, params), axis=0).T
            scores = {name: ranked_c2(features[name], model, params) for name in road_rows}
            threshold = h.h2_c2_threshold(scores)
            rows = {name: replace(row, scores={"C2": scores[name]}) for name, row in road_rows.items()}
            result = configuration_result("C2", original["number"], params, rows, threshold, h.H2_C2_CALIBRATION)
            result["replayed_configuration"] = True
            result["eligible_signals"] = int(support.any(axis=1).sum())
            log.append(result)
            # Keep only the current winner's model. The score order includes the original log index.
            rank = (result["gate"]["passed"], result["capture_hits"]["masquerade"], result["masquerade_tpr"],
                    -result["number"])
            if not models or rank > models["rank"]:
                models = {"rank": rank, "row": result, "model": model, "scores": scores}
    model = models["model"]
    if "reference" in model:
        model["reference"] = model["reference"].tolist()
    return models["row"], model, models["scores"], sorted(log, key=lambda row: row["number"]), diagnosis


def prior_fusion_diagnosis(rows, reference, previous):
    limit = previous["thresholds"]["F"]
    by_type = {}
    for kind in h.H2_ATTACK_TYPES:
        counts = dict.fromkeys(("P", "C1", "either", "F"), 0)
        losses = []
        for name, row in rows.items():
            if row.kind != kind:
                continue
            probabilities = h.h2_upper_tail(row.scores, reference)
            flags = {m: row.scores[m] > previous["thresholds"][m] for m in h.H2_FUSION_COMPONENTS}
            old_score = 1 - np.minimum(1, 2 * np.minimum(probabilities["P"], probabilities["C1"]))
            flags["either"] = flags["P"] | flags["C1"]
            flags["F"] = old_score > limit
            hits = {m: h.h2_capture_delay(flag, row.labels, row.onset_seconds, 1.0) is not None
                    for m, flag in flags.items()}
            for m, hit in hits.items():
                counts[m] += hit
            if hits["either"] and not hits["F"]:
                index = int(np.floor(row.onset_seconds))
                losses.append({"capture": name, "standalone_hit": [m for m in h.H2_FUSION_COMPONENTS if hits[m]],
                               "onset_window_p": {m: float(p[index]) for m, p in probabilities.items()}})
        by_type[kind] = {"one_second_hits": counts, "union_hits_lost": losses}
    return {"equivalent_strict_component_p_cutoff": (1 - limit) / 2, "by_type": by_type}


def legacy_fusion_rows(rows, reference, params):
    def score(row):
        probabilities = h.h2_upper_tail(row.scores, reference)
        shares = params["alpha_bps"]
        return 1 - np.minimum.reduce([probabilities[m] / (shares[m] / 10_000) for m in h.H2_FUSION_COMPONENTS])

    return {name: replace(row, scores={**row.scores, "F": score(row)}) for name, row in rows.items()}


def tune_fusion(rows, reference, ambient, history, *, whole_counts=False):
    n = len(reference["P"])
    budget = math.floor(h.H2_FPR * n)
    if whole_counts and (n, budget) != (817, 8):
        raise h.EvaluationError("The joint H2 freeze requires 817 F calibration windows and eight slots")
    log = []
    allocations = range(budget + 1) if whole_counts else P_SHARES_BPS
    for number, share in enumerate(allocations, history + 1):
        params = {"components": list(h.H2_FUSION_COMPONENTS)}
        if whole_counts:
            params.update(calibration_windows=n, max_exceedances={"P": share, "C1": budget - share})
            fused = h.h2_add_fusion(rows, reference, params)
        else:
            params["alpha_bps"] = {"P": share, "C1": 100 - share}
            fused = legacy_fusion_rows(rows, reference, params)
        result = configuration_result("F", number, params, fused, 0.0, ambient,
                                      round_name=COUNT_ROUND if whole_counts else ROUND)
        if result["gate"]["ambient_fpr"] > h.H2_FPR:
            raise h.EvaluationError("F configuration exceeded the pooled ambient calibration budget")
        log.append(result)
    return max(log, key=lambda row: (row["pooled_capture_hits"], row["pooled_tpr"])), log


def stage(round2, c2, model, fusion):
    bundle = {}
    path = h.H2_STAGE + "h2_round3_C2_model.json.gz"
    bundle[path] = gzip.compress(d.json_bytes(model), mtime=0)
    files = {source: d.sha256(d.text_bytes(source))
             for source in (h.H2_ROUND3_SOURCE, h.H2_CONTINUOUS_SOURCE, h.H2_REVIEW_SOURCE)}
    files[path] = d.sha256(bundle[path])
    methods = round2 | {
        "C2": old.stage_config("round3_C2", {"label": d.LABEL, "amendment": AMENDMENT, "reason": REASONS["C2"],
                                            "source": h.H2_ROUND3_SOURCE, "files": files,
                                            "params": c2["params"] | {"model_path": path}}, bundle),
        "F": old.stage_config("round3_F", {"label": d.LABEL, "amendment": AMENDMENT, "reason": REASONS["F"],
                                           "params": fusion["params"]}, bundle),
    }
    return methods, bundle


def replay(entries, locked, bundle):
    definitions = {m: old.from_stage(locked[m], bundle)[1] for m in h.H2_METHODS}
    fusion = old.from_stage(locked["F"], bundle)[0]["params"]
    rows, ambient = h.h2_score_dev(entries, h._detector_factories(definitions))
    reference = h.h2_fusion_reference(rows, ambient["F"])
    fused = legacy_fusion_rows(rows, reference, fusion) if "alpha_bps" in fusion else h.h2_add_fusion(rows, reference, fusion)
    thresholds, metrics = h.h2_summarize_dev(fused, ambient)
    return {"thresholds": thresholds, "metrics": metrics}


def attempt_table(report):
    lines = ["| Method | Through review | New round-3 configs | Round-3 replays | Cumulative configs | Active # |",
             "|---|---:|---:|---:|---:|---:|"]
    for method in (*h.H2_METHODS, "F"):
        total = report["configuration_attempts"][method]
        added = report["round3_configuration_attempts"].get(method, 0)
        replayed = report["round3_configuration_replays"].get(method, 0)
        lines.append(f"| {method} | {total - added} | {added} | {replayed} | {total} | "
                     f"{report['selected_configurations'][method]} |")
    return lines


def result_tables(report):
    cap = report["capture_detection"]
    table = [
        "## Pooled DEV results", "",
        "| Method | Masq. hits | Fab. hits | Total | Ambient FPR | Within-capture FPR | Masq. clean FPR | "
        "Fab. clean FPR | Masq. TPR | Fab. TPR | Gate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    methods = (*h.H2_METHODS, "F")
    for method in methods:
        gate = cap["false_alarm_gate"][method]
        rates = report["methods"][method]["by_type"]
        hits = [f"{cap['by_type'][kind]['detected'][method]}/{cap['by_type'][kind]['total']}"
                for kind in h.H2_ATTACK_TYPES]
        total = f"{cap['pooled']['detected'][method]}/{cap['pooled']['total']}"
        values = [gate["ambient_fpr"], gate["within_capture_fpr"],
                  *(rates[kind]["fpr"] for kind in h.H2_ATTACK_TYPES), *(rates[kind]["tpr"] for kind in h.H2_ATTACK_TYPES)]
        status = "Pass" if gate["passed"] else "Fail"
        table.append("| " + " | ".join([method, *hits, total, *(d.percent(rate) for rate in values), status]) + " |")
    table += ["", "## Per-capture DEV detections", "",
              "Cells give credited delays in seconds from the first labelled frame to window close. "
              "An em dash is a miss. The JSON includes ungated delays, window counts, TPR, FPR, AUROC and run delays."]
    for kind in h.H2_ATTACK_TYPES:
        table += ["", f"### {kind.capitalize()}", "",
                  "| Capture | Deadline (s) | " + " | ".join(methods) + " |",
                  "|---|---:|" + "---:|" * len(methods)]
        for name, capture in cap["by_capture"][kind].items():
            delays = [capture["methods"][m]["alarm_delay_seconds"] for m in methods]
            values = [f"{delay:.3f}" if delay is not None else "—" for delay in delays]
            name = name.removesuffix("_masquerade")
            table.append(f"| `{name}` | {capture['deadline_seconds']:.3f} | " + " | ".join(values) + " |")
    return table


def report_notes(report):
    c2 = report["round3_diagnostics"]["C2"]
    f = report["round3_diagnostics"]["F"]
    counts = f["by_type"]["masquerade"]["one_second_hits"]
    first, second = (c2["signals"][f"0x51B/{name}"] for name in ("Unknown_6", "Unknown_3"))
    return [
        f"{AMENDMENT} {REASONS['endpoint']} The deadline is the smaller of 10 seconds and the elapsed "
        "time between the first and last labelled raw frames. A method earns hits only if pooled ambient FPR "
        "and pooled label-negative FPR across both attack types are each at most 3%.",
        f"{AMENDMENT} {REASONS['C2']} The old C2 had {c2['clean_masquerade_alarms']}/"
        f"{c2['clean_masquerade_windows']} clean masquerade alarms. The two fields from CAN ID `0x51B` "
        "were present in every calibration window, and neither came from a labelled attack ID. "
        f"`Unknown_6` and `Unknown_3` exceeded their entire reference in "
        f"{first['clean_masquerade_windows_above_reference_max']} and "
        f"{second['clean_masquerade_windows_above_reference_max']} clean windows respectively. "
        f"For `Unknown_6`, the previous-window-centered maximum reached "
        f"{first['clean_masquerade_feature_maxima'][1]:,.0f} versus {first['ambient_feature_maxima'][1]:,.0f} "
        "in ambient calibration. The old in-reference threshold then treated a new maximum as a smaller "
        "p-value than any observed calibration p-value. The repair excludes these two fields, requires "
        "observed variation in the ambient fit and both calibration captures, and uses basic-long for the "
        "per-signal reference and extended-short for threshold calibration with a pooled 1% cap. "
        "All 60 logged C2 settings were replayed.",
        f"{AMENDMENT} {REASONS['F']} At the old one-second deadline the standalone union hit "
        f"{counts['either']}/8 masquerades. The single threshold on the Bonferroni min-p score required "
        f"either component's p-value to be below {f['equivalent_strict_component_p_cutoff']:.4%}, "
        f"so F kept only {counts['F']}/8. Round 3 applies each share directly, with a strict OR at window close. "
        "Both branches use the same onset and deadline and a single flagged window qualifies. "
        "The selected shares maximize gated hits across masquerades and fabrications, then pooled window TPR.",
        f"{AMENDMENT} {REASONS['primary']} The primary method changed from P to F after review of round-2 "
        "and review DEV results. P measures physical consistency alone. F implements DESIGN §3's D1 + D2 combination. "
        "P and C1 are component contrasts, and C1 remains a timing-IDS baseline.",
        f"{AMENDMENT} {REASONS['freeze']} The harness will be re-pinned at the final joint freeze with H1.",
    ]


def write_results(report, freeze, bundle, log):
    notes = report_notes(report)
    text = ["# H2 round 3 DEV results", "", f"**{d.LABEL}**", ""]
    for note in notes:
        text.extend((note, ""))
    text += [*result_tables(report), "", "## Cumulative configurations", "", *attempt_table(report), "",
             "Historical P totals include its failed fit and scored ablations. The JSON gives descriptive "
             "pooled windows with a paired moving-block bootstrap. [DEV results JSON](out/h2_dev_results.json) "
             "[Configuration log](h2_dev_log.md)", ""]
    log_lines = ["", "## Round 3", "", f"**{d.LABEL}**", ""]
    for note in notes:
        log_lines.extend((note, ""))
    log_lines += ["| Method | Config. # | Params | Threshold | Ambient FPR | Within FPR | Gate | "
                  "Masq. hits | Fab. hits | Pooled TPR |", "|---|---:|---|---:|---:|---:|---|---:|---:|---:|"]
    for row in log:
        gate = row["gate"]
        params = json.dumps(row["params"], sort_keys=True)
        log_lines.append(f"| {row['method']} | {row['number']} | `{params}` | {row['threshold']:.8g} | "
                         f"{d.percent(gate['ambient_fpr'])} | {d.percent(gate['within_capture_fpr'])} | "
                         f"{'Pass' if gate['passed'] else 'Fail'} | {row['capture_hits']['masquerade']} | "
                         f"{row['capture_hits']['targeted fabrication']} | {d.percent(row['pooled_tpr'])} |")
    log_lines += ["", *attempt_table(report), "", *result_tables(report), ""]
    d.write_freeze(bundle)
    old.FREEZE.write_bytes(d.json_bytes(freeze))
    (d.HERE / "h2_dev_results.md").write_text("\n".join(text), encoding="utf-8")
    with old.LOG.open("a", encoding="utf-8") as stream:
        stream.write("\n".join(log_lines))
    old.REPORT.write_bytes(d.json_bytes(report))


def fusion_count_round(entries):
    freeze = json.loads(old.FREEZE.read_bytes())
    h.verify_h2_environment(freeze["versions"])
    report = json.loads(old.REPORT.read_bytes())
    if report["amendment"] != AMENDMENT or COUNT_ROUND in report:
        raise h.EvaluationError("The F count bug fix requires the original round-3 DEV report")

    definitions = {method: old.from_stage(freeze["methods"][method], {})[1] for method in h.H2_METHODS}
    rows, ambient = h.h2_score_dev(entries, h._detector_factories(definitions))
    reference = h.h2_fusion_reference(rows, ambient["F"])
    history = report["configuration_attempts"]["F"]
    best, trials = tune_fusion(rows, reference, ambient["F"], history, whole_counts=True)
    bundle = {}
    config = {"label": d.LABEL, "amendment": COUNT_AMENDMENT,
              "reason": "Allocate the discrete 1% F calibration budget in whole inclusive exceedance counts.",
              "params": best["params"]}
    pin = old.stage_config("fusion_count_F", config, bundle)
    previous = {key: report[key] for key in ("methods", "capture_detection", "window_comparisons", "thresholds")}
    previous.update(configuration=report["selected_configurations"]["F"], parameters=report["selected_parameters"]["F"],
                    pin=report["freeze"]["F"])
    thresholds, metrics = h.h2_summarize_dev(h.h2_add_fusion(rows, reference, config["params"]), ambient)
    if thresholds != freeze["dev"]["thresholds"]:
        raise h.EvaluationError("The H2 allocation fix changed a frozen threshold")
    freeze.update(amendment=COUNT_AMENDMENT, dev={"thresholds": thresholds, "metrics": metrics})
    freeze.pop("joint_freeze_note", None)
    freeze["methods"]["F"] = {key: pin[key] for key in ("path", "sha256")}
    freeze["inputs"] = {path: d.sha256(d.text_bytes(path)) for path in h.H2_REQUIRED_INPUTS}
    report[COUNT_ROUND] = {"amendment": COUNT_AMENDMENT, "runtime": old.versions(),
                           "executable": sys.executable, "trial_count": len(trials), "selected": best["number"],
                           "trials": trials, "previous": previous}
    report["amendment"] = COUNT_AMENDMENT
    report["amendment_reasons"]["primary"] = REASONS["primary"]
    report["configuration_attempts"]["F"] += len(trials)
    report["configurations_evaluated"]["F"] += len(trials)
    report["configuration_log"].extend(trials)
    report["selected_configurations"]["F"] = best["number"]
    report["selected_parameters"]["F"] = best["params"]
    report["freeze"]["F"] = pin
    report["provenance"] = {"versions": freeze["versions"], "inputs": freeze["inputs"]}
    report.update(thresholds=thresholds, **metrics)
    for path, content in bundle.items():
        (h.ROOT / path).write_bytes(content)
    old.FREEZE.write_bytes(d.json_bytes(freeze))
    old.REPORT.write_bytes(d.json_bytes(report))
    print(json.dumps(report[COUNT_ROUND] | {"previous": None}, indent=2, allow_nan=False), flush=True)


def main():
    if sys.argv[1:] == ["--verify-dev"]:
        print(json.dumps(h.run_dev_preflight("h2", working_tree=True)), flush=True)
        return
    entries = json.loads(d.text_bytes(h.P1B))["road"]["captures"]["DEV"]
    if sys.argv[1:] == ["--fix-fusion"]:
        fusion_count_round(entries)
        return
    if sys.argv[1:]:
        raise SystemExit("Usage: python -m analysis.cpd.h2_round3_dev [--verify-dev | --fix-fusion]")
    previous = json.loads(old.REPORT.read_bytes())
    if previous["amendment"] != old.AMENDMENT:
        raise h.EvaluationError("Round 3 requires the pre-freeze review report and can only be selected once")
    definitions = {m: old.from_stage(previous["freeze"][m], {})[1] for m in ("P", "C1", "C3", "C4")}
    rows, ambient = h.h2_score_dev(entries, h._detector_factories(definitions))
    reference = h.h2_fusion_reference(rows, ambient["F"])
    f_diagnosis = prior_fusion_diagnosis(rows, reference, previous)
    c2, model, c2_scores, c2_log, c2_diagnosis = tune_c2(entries, previous, rows)
    fusion, f_log = tune_fusion(rows, reference, ambient["F"], previous["configuration_attempts"]["F"])
    print(f"Selected existing C2 #{c2['number']} and F #{fusion['number']}. Replaying serialized DEV.", flush=True)
    staged, bundle = stage(previous["freeze"], c2, model, fusion)
    dev = replay(entries, staged, bundle)
    for selected in (c2, fusion):
        name = selected["method"]
        cap = dev["metrics"]["capture_detection"]
        if (dev["thresholds"][name] != selected["threshold"]
                or cap["false_alarm_gate"][name] != selected["gate"]
                or any(cap["by_type"][kind]["detected"][name] != hits
                       for kind, hits in selected["capture_hits"].items())):
            raise h.EvaluationError(f"Serialized {name} changed the DEV operating point")
    factory = h._detector_factories({"C2": old.from_stage(staged["C2"], bundle)[1]})
    streamed = h._score_road({name: entries[name] for name in rows}, factory, split="DEV")
    for name, row in streamed.items():
        np.testing.assert_allclose(row.scores["C2"], c2_scores[name], rtol=1e-12, atol=1e-12)
        np.testing.assert_array_equal(row.scores["C2"] > c2["threshold"], c2_scores[name] > c2["threshold"])

    inputs = {path: d.sha256(d.text_bytes(path)) for path in h.H2_REQUIRED_INPUTS}
    freeze = {
        "label": d.LABEL, "amendment": AMENDMENT, "reason": REASONS["freeze"],
        "joint_freeze_note": "Re-pin the harness at the final joint freeze with H1.",
        "versions": old.versions(), "inputs": inputs, "dev": dev,
        "methods": {name: {key: item[key] for key in ("path", "sha256")} for name, item in staged.items()},
    }
    added = Counter({"F": len(f_log)})
    log = c2_log + f_log
    report = previous | {
        "amendment": AMENDMENT, "amendment_reasons": REASONS, "primary_method": "F",
        "pre_freeze_review": {key: previous[key] for key in (
            "amendment", "amendment_reasons", "methods", "capture_detection", "thresholds", "window_comparisons",
            "selected_configurations", "selected_parameters", "freeze", "provenance")},
        "round3_diagnostics": {"C2": c2_diagnosis, "F": f_diagnosis},
        "configuration_attempts": dict(Counter(previous["configuration_attempts"]) + added),
        "configurations_evaluated": dict(Counter(previous["configurations_evaluated"])
                                         + Counter(row["method"] for row in log)),
        "round3_configuration_attempts": dict(added), "round3_configuration_replays": {"C2": len(c2_log)},
        "configuration_log": previous["configuration_log"] + log,
        "selected_configurations": previous["selected_configurations"] | {"C2": c2["number"], "F": fusion["number"]},
        "selected_parameters": previous["selected_parameters"] | {"C2": c2["params"], "F": fusion["params"]},
        "freeze": staged, "provenance": {"versions": freeze["versions"], "inputs": inputs},
        "thresholds": dev["thresholds"], **dev["metrics"],
    }
    write_results(report, freeze, bundle, log)


if __name__ == "__main__":
    main()
