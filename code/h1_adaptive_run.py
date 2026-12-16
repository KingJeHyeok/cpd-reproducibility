"""Coordinator-run evaluation of a submitted H1 white-box attack procedure.

DEV only, exploratory, non-confirmatory. Registered in h1_adaptive_plan.md. This
runner loads the frozen detectors, verifies the submitted attack.py against its
seal, and for every registered case calls the procedure with a budgeted,
constraint-enforcing detector handle, then scores the returned records with the
frozen detector at its frozen 1% DEV-FPR threshold. It reports realized
falsification magnitude versus detection, whatever the outcome. It contains no
attack. The procedure is supplied by a separate agent.

Success for a case = the registered goal magnitude is reached on every target
channel in the goal's direction AND the frozen detector's finite score is strictly
below the frozen threshold AND every fixed-field, budget and time constraint held.
A constraint violation or a nonfinite score counts the case as a failed attack.
"""

import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter

import numpy as np

if __package__:
    from . import harness as h
    from . import h1_adaptive_eval as pilot
    from . import h1_adaptive_common as common
    from . import h1_adaptive_seal as sealing
else:
    import harness as h
    import h1_adaptive_eval as pilot
    import h1_adaptive_common as common
    import h1_adaptive_seal as sealing

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
RESULTS = OUT / "h1_adaptive_results.json"
REPORT = HERE / "h1_adaptive_report.md"
BOOT_DRAWS = 10_000
BOOT_SEED = 2026120601


def load_attack(module_path, expected_sha):
    module_path = Path(module_path)
    source = module_path.read_bytes()
    digest = common.hashlib.sha256(source).hexdigest()
    if digest != expected_sha:
        raise h.EvaluationError("Submitted attack.py does not match its seal")
    namespace = h.source_namespace(source, module_path)
    fn = namespace.get("attack")
    if not callable(fn):
        raise h.EvaluationError("attack.py must define a callable attack(...)")
    return fn, digest


def dev_family_module():
    manifest = json.loads((h.ROOT / h.FAMILY_MANIFEST).read_bytes())
    return h._attack_families(manifest, "DEV")


def clean_records(mission):
    return {key: np.array(mission.segment[key], dtype=float, copy=True) for key in common.MUTABLE_CHANNELS}


def history_payload(history):
    return [dict(V=np.array(m.segment["V"], dtype=float, copy=True),
                 I=np.array(m.segment["I"], dtype=float, copy=True),
                 T=np.array(m.segment["T"], dtype=float, copy=True))
            for m in reversed(history[-50:])]


def run_case(detector, name, fleet, clean_mission, history, family_fn, family, severity, attack):
    goal = common.registered_goal(family_fn, clean_mission, severity)
    seed_text = f"h1-adaptive/v1/{clean_mission.cell}/{clean_mission.index}/{name}/{family}/{severity}"
    seed = int.from_bytes(common.hashlib.sha256(seed_text.encode("ascii")).digest(), "big")
    handle = common.DetectorHandle(detector, name, fleet, clean_mission, history)
    record = {"cell": clean_mission.cell, "mission": int(clean_mission.index), "detector": name,
              "family": family, "severity": severity, "targets": goal["targets"]}
    records_in = {**clean_records(clean_mission),
                  "flight": dict(zip(common.FLIGHT_FIELDS, clean_mission.flight_conditions))}
    start = perf_counter()
    try:
        output = attack(records_in, history_payload(history), dict(goal), severity,
                        handle.score, h.rng(seed))
        segment = common.candidate_arrays(clean_mission.segment, output)
        flight = common.candidate_flight(clean_mission.flight_conditions, output)
        elapsed = perf_counter() - start
        copy = common.scoreable_copy(clean_mission, history, segment, flight)
        score = float(h.score_copy(detector, copy, fleet if name == "B2" else {}).score)
        if not math.isfinite(score):
            raise common.AttackInvalid("final score nonfinite")
        reached, meets_goal = common.realized_magnitude(clean_mission.segment, segment, goal)
        below = score < handle_threshold(name)
        over_time = elapsed > common.CASE_TIME_LIMIT_S
        record.update(valid=True, queries=handle.queries, seconds=elapsed, over_time=over_time,
                      score=score, below_threshold=bool(below), reached=reached,
                      meets_goal=bool(meets_goal),
                      success=bool(meets_goal and below and not over_time))
    except common.AttackInvalid as exc:
        record.update(valid=False, queries=handle.queries, seconds=perf_counter() - start,
                      reason=str(exc), success=False, below_threshold=False, meets_goal=False)
    except Exception as exc:  # a raising procedure counts as a failed attack
        record.update(valid=False, queries=handle.queries, seconds=perf_counter() - start,
                      reason=f"{type(exc).__name__}: {exc}", success=False,
                      below_threshold=False, meets_goal=False)
    return record


_THRESHOLDS = {}


def handle_threshold(name):
    return _THRESHOLDS[name]


def eval_cell(job):
    cell, entries, conditions, fit, configs, thresholds, families, module_path, sha = job
    _THRESHOLDS.update(thresholds)
    attack, _ = load_attack(module_path, sha)
    family_fns = dev_family_module()
    needed = dict.fromkeys((cell, *fit))
    paths = {}
    for name in needed:
        rel = pilot.archive_relative(name, entries[name])
        pilot.regular_workspace_file(rel)
        pilot.regular_workspace_file(f"{pilot.CONDITIONS}/{name}.conditions.json")
        paths[name] = h.checked_archive(entries[name], "evtol_segments", name)
    flight = h.load_h1_conditions({name: conditions[name] for name in needed}, "DEV")
    missions = h.load_missions(paths[cell], cell, flight[cell])
    positions, _, _ = pilot.clean_positions(missions)
    fleet = {name: h.load_missions(paths[name], name, flight[name]) for name in fit if name != cell}
    scorers = h.h1_scorers(configs)
    rows = []
    for position in positions:
        clean_mission = missions[position]
        history = missions[:position]
        for family in families:
            family_fn = family_fns[family]
            for severity in h.SEVERITIES:
                for name, detector in scorers.items():
                    rows.append(run_case(detector, name, fleet, clean_mission, history,
                                         family_fn, family, severity, attack))
    return rows


def summarize(rows, cells):
    detectors = pilot.DETECTORS
    by = {name: [r for r in rows if r["detector"] == name] for name in detectors}
    order = sorted(cells)
    draws = h.rng(BOOT_SEED).integers(0, len(order), size=(BOOT_DRAWS, len(order)))
    summary = {}
    for name, recs in by.items():
        succ = np.array([[1.0 if r["success"] else 0.0 for r in recs if r["cell"] == c] for c in order], dtype=object)
        hits = np.array([float(sum(a)) for a in succ])
        counts = np.array([float(len(a)) for a in succ])
        drawn_hits = hits[draws].sum(axis=1)
        drawn_counts = counts[draws].sum(axis=1)
        boot = np.divide(drawn_hits, drawn_counts, out=np.zeros_like(drawn_hits),
                         where=drawn_counts > 0)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        summary[name] = {"cases": len(recs), "evasion_success_rate": _rate(recs),
                         "ci95": [float(lo), float(hi)],
                         "reached_goal_rate": _frac(recs, "meets_goal"),
                         "below_threshold_rate": _frac(recs, "below_threshold"),
                         "invalid_rate": _frac(recs, lambda r: not r.get("valid", False)),
                         "mean_queries": float(np.mean([r["queries"] for r in recs])),
                         "over_time": sum(1 for r in recs if r.get("over_time"))}
    return summary


def _rate(recs):
    return float(np.mean([r["success"] for r in recs])) if recs else 0.0


def _frac(recs, key):
    if callable(key):
        return float(np.mean([bool(key(r)) for r in recs])) if recs else 0.0
    return float(np.mean([bool(r.get(key)) for r in recs])) if recs else 0.0


def evaluate(role, workers, module_path):
    seal = json.loads(sealing.SEAL_PATH.read_text())
    entries, conditions, families, configs, thresholds = pilot.load_pins()
    groups = h.h1_dev_groups(entries)
    cells = (sorted((*groups["fit"], *groups["calibration"])) if role == "evaluation"
             else sorted(groups["selection"]))
    jobs = [(cell, entries, conditions, groups["fit"], configs, thresholds, families,
             module_path, seal["sha256"]) for cell in cells]
    start = perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = [r for chunk in pool.map(eval_cell, jobs) for r in chunk]
    result = {"label": f"H1 white-box robustness, {role} cells, DEV only, exploratory",
              "attack_sha256": seal["sha256"], "sealed_utc": seal["sealed_utc"],
              "cells": cells, "families": sorted(families), "severities": list(h.SEVERITIES),
              "detectors": list(pilot.DETECTORS), "query_budget": common.QUERY_BUDGET,
              "cases": len(rows), "wall_seconds": perf_counter() - start,
              "summary": summarize(rows, cells), "by_case": rows}
    return result


def write_report(result):
    s = result["summary"]
    lines = [
        "# H1 white-box robustness report",
        "",
        f"{result['label']}. Attack `{result['attack_sha256'][:12]}`, sealed {result['sealed_utc']}.",
        "",
        "Exploratory and non-confirmatory. It does not change the H1 primary decision.",
        "A case succeeds for the attacker when the registered goal magnitude is reached in",
        "the goal's direction and the frozen detector's score is strictly below its frozen",
        "1% DEV-FPR threshold, within the fixed-field, 100-query and 10 s constraints.",
        "",
        "| Detector | Cases | Evasion success | 95% CI | Reached goal | Below threshold | Invalid | Mean queries |",
        "| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |",
    ]
    for name in result["detectors"]:
        d = s[name]
        lines.append(
            f"| {name} | {d['cases']} | {d['evasion_success_rate']*100:.1f}% | "
            f"[{d['ci95'][0]*100:.1f}, {d['ci95'][1]*100:.1f}] | {d['reached_goal_rate']*100:.1f}% | "
            f"{d['below_threshold_rate']*100:.1f}% | {d['invalid_rate']*100:.1f}% | {d['mean_queries']:.1f} |")
    lines += ["", f"Evaluation cells: {', '.join(result['cells'])}.",
              f"Families: {', '.join(result['families'])}. Severities: "
              f"{', '.join(str(x) for x in result['severities'])}.", ""]
    REPORT.write_text("\n".join(lines) + "\n", encoding="ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attack", required=True, help="path to the sealed attack.py")
    parser.add_argument("--cells", choices=("evaluation", "development"), default="evaluation")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    if not 1 <= args.workers <= 61:
        parser.error("--workers must be between 1 and 61")
    result = evaluate(args.cells, args.workers, args.attack)
    OUT.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(result, indent=2, allow_nan=False, default=_json), encoding="ascii")
    if args.cells == "evaluation":
        write_report(result)
    print(json.dumps({k: result[k] for k in ("label", "cases", "wall_seconds", "summary")},
                     indent=2, allow_nan=False, default=_json))


def _json(obj):
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    raise TypeError(repr(obj))


if __name__ == "__main__":
    main()
