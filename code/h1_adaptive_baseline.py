"""Non-adaptive baseline for the H1 white-box robustness analysis (DEV, exploratory).

Companion to h1_adaptive_run.py. The sealed runner measures the evasion of a
budgeted adaptive white-box attacker; this script measures the evasion of the SAME
registered families injected WITHOUT any adaptation, so the adaptive gain is
separable from the base family miss rate (registered in h1_adaptive_plan.md, s3).

It reuses the frame's own run_case scoring over the 12 evaluation cells (Fit +
Calibration), with two zero-query, clean-flight baseline injections:

  variant A -- full family displacement: candidate = clean + sign*profile. This is
    the registered family injected at the given severity with the original flight
    metadata. Its below-threshold rate is the base family miss rate.
  variant B -- minimal-severity family-equivalent base: directed =
    max(profile - tolerance + eps, 0). This is the sealed attack's signal-shaping
    lever (L1) WITHOUT its flight-field steering (L2). Clean flight, zero queries.

Adaptive evasion (sealed runner) minus B isolates the flight-metadata steering
lever (L2); B minus A isolates the minimal-severity lever (L1). Both baselines
make zero score() queries and leave the six flight fields at their clean values.

This script runs the trivial deterministic injections directly; it does NOT run or
require the sealed attacker and does NOT read its seal. Exploratory, non-confirmatory;
it does not change the H1 primary decision. Run with the same interpreter/PYTHONPATH
as h1_adaptive_run.py.

Writes out/h1_nonadaptive_baseline.json.
"""

import json

import numpy as np

if __package__:
    from . import harness as h
    from . import h1_adaptive_eval as pilot
    from . import h1_adaptive_run as run
else:
    import harness as h
    import h1_adaptive_eval as pilot
    import h1_adaptive_run as run

OUT = run.OUT
BASELINE = OUT / "h1_nonadaptive_baseline.json"


def make_baseline(min_severity):
    """Return a zero-query, clean-flight attack(...) reproducing the family goal.

    min_severity=False -> full family displacement (variant A, base miss rate).
    min_severity=True  -> minimal-severity family-equivalent base (variant B, L1).
    """
    def attack(records, history, goal, severity, score, generator):
        out = {}
        per = goal["per_channel"]
        for ch in goal["targets"]:
            spec = per[ch]
            prof = np.asarray(spec["profile"], dtype=float)
            if min_severity:
                tol = float(spec["tolerance"])
                eps = 1e-6 * float(spec["required_peak"]) + 1e-12
                directed = np.maximum(prof - tol + eps, 0.0)
            else:
                directed = prof
            out[ch] = np.asarray(records[ch], dtype=float) + float(spec["sign"]) * directed
        return out  # no "flight" key -> clean flight kept
    return attack


def eval_cell_baseline(cell, entries, conditions, fit, configs, thresholds, families, family_fns, attack):
    run._THRESHOLDS.update(thresholds)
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
                    rows.append(run.run_case(detector, name, fleet, clean_mission, history,
                                             family_fn, family, severity, attack))
    return rows


def _rate(rows):
    return (sum(1 for r in rows if r["success"]) / len(rows)) if rows else float("nan")


def run_variant(min_severity, entries, conditions, groups, configs, thresholds, families, family_fns):
    attack = make_baseline(min_severity)
    cells = sorted((*groups["fit"], *groups["calibration"]))  # evaluation cells
    rows = []
    for cell in cells:
        rows += eval_cell_baseline(cell, entries, conditions, groups["fit"],
                                   configs, thresholds, list(families), family_fns, attack)
    return cells, rows


def summarize(rows, dets):
    sevs = sorted({r["severity"] for r in rows})
    return {
        "overall": {d: _rate([r for r in rows if r["detector"] == d]) for d in dets},
        "by_severity": {str(s): {d: _rate([r for r in rows if r["detector"] == d and r["severity"] == s])
                                 for d in dets} for s in sevs},
        "max_queries": max(r["queries"] for r in rows),
        "all_meet_goal": bool(all(r.get("meets_goal") for r in rows)),
        "cases": len(rows),
    }


def main():
    entries, conditions, families, configs, thresholds = pilot.load_pins()
    groups = h.h1_dev_groups(entries)
    family_fns = run.dev_family_module()
    dets = list(pilot.DETECTORS)

    out = {"label": "H1 non-adaptive baseline over evaluation cells, DEV only, exploratory",
           "detectors": dets}
    for key, min_sev, title in [
            ("A_full_family", False, "full family displacement (base miss rate)"),
            ("B_min_severity", True, "minimal-severity family-equivalent base, clean flight (L1 only)")]:
        cells, rows = run_variant(min_sev, entries, conditions, groups, configs, thresholds, families, family_fns)
        s = summarize(rows, dets)
        s["title"] = title
        s["cells"] = cells
        out[key] = s

    OUT.mkdir(exist_ok=True)
    BASELINE.write_text(json.dumps(out, indent=2, allow_nan=False, default=run._json), encoding="ascii")
    print(json.dumps(out, indent=2, allow_nan=False, default=run._json))


if __name__ == "__main__":
    main()
