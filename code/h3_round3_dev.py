"""Run and report the H3 round-3 experiment on registered DEV panels."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
from subprocess import check_output
import sys

from h3_defender_dev_run import ABLATIONS, HERE, LABEL, OUT, candidate_score, freeze, initialize, load_panels, run_arm, write_json
from h3_defender_dev_report import NAMES, load, validate
from h3_round3_diagnosis import diagnose


ROUND2_COMMIT = "a21db6824df681acec1e1c7de3c74e843769c66c"
DIAGNOSIS = OUT / "h3_defender_round3_diagnosis.json"
LEDGER = OUT / "h3_defender_round3_selection.json"


def baseline_config():
    manifest = json.loads(check_output(
        ["git", "show", f"{ROUND2_COMMIT}:analysis/cpd/frozen/h3_full_rule.json"], cwd=HERE.parent.parent))
    return {key: value for key, value in manifest.items()
            if key not in {"components", "source_sha256", "decision_class", "physics_only_anchor_mask"}}


def baseline_path(arm):
    return OUT / f".h3_round3_paired_round2_{arm}.json"


def candidate_path(number, arm="full"):
    return OUT / f".h3_round3_candidate_{number}_{arm}.json"


def baseline(pool, registration):
    config = baseline_config()
    for arm in ("full", "no_d5", "null", "fixed", "no_d1", "no_d2", "no_d6", "candidate4"):
        path = baseline_path(arm)
        if path.exists():
            validate(arm, load(path), registration)
            continue
        run_arm(pool, registration, "full" if arm == "candidate4" else arm,
                config | {"gate_projection": True} if arm == "candidate4" else config,
                path, audit=arm in {"full", "no_d5"})


def mechanism_report(registration):
    full, control = (load(baseline_path(arm)) for arm in ("full", "no_d5"))
    for arm, output in (("full", full), ("no_d5", control)):
        validate(arm, output, registration)
    result = {"label": LABEL} | diagnose(full, control)
    write_json(DIAGNOSIS, result)
    print(json.dumps({key: value for key, value in result.items() if key != "examples"}, indent=2), flush=True)


def attack_totals(output):
    cases = [case for shift in output["selection"] for case in shift["cases"]]
    return {field: sum(case[field] for case in cases) for field in
            ("attacker_success", "unsafe_dispatches", "attack_induced_unsafe_dispatches",
             "absolute_service_denial", "attack_induced_service_denial")} | {
                 "verified_recoveries": sum(case["verified_recovery"] is True for case in cases)}


def selection_config(number):
    plans = {
        # lifetime, independent margin, physics allowance, defer isolated FC missing, preserve base gate
        5: (20., .08, .12, False, True),
        6: (20., .08, .12, True, True),
        7: (8., .10, .08, True, True),
        8: (20., .08, .12, False, True),
    }
    values = plans[number]
    keys = ("valid_minutes", "margin", "prediction_allowance", "defer_missing_fc", "preserve_gate")
    safety = dict(zip(keys, values, strict=True))
    if number == 8:
        safety["match_d4_fc"] = True
    return baseline_config() | {"schema": "cpd-h3-rule/v3", "d5_safety": safety}


def tuning(pool, registration, numbers):
    protocol = (HERE / "h3_protocol.md").read_text(encoding="utf-8")
    if "Reference and safety-gate amendment" not in protocol or "D5 safety hypothesis [2026-12-07" not in protocol:
        raise ValueError("Record the dated safety gate and D5 hypothesis before tuning")
    if not DIAGNOSIS.exists():
        raise ValueError("Complete the round-2 mechanism audit before tuning")
    reference_arms = {}
    for arm in ("null", "fixed", "no_d5"):
        run = load(baseline_path(arm))
        validate(arm, run, registration)
        reference_arms[arm] = attack_totals(run)
    del run
    record = load(LEDGER) if LEDGER.exists() else {
        "label": LABEL, "previous_full_loop_configurations": [1, 2, 3, 4], "budget_limit": 30,
        "baselines": {arm: reference_arms[arm] for arm in ("null", "fixed", "no_d5")}, "configurations": {}}
    candidates = record["configurations"]
    limits = [reference_arms[arm]["attack_induced_unsafe_dispatches"] for arm in ("null", "fixed")]
    for number in numbers:
        config = selection_config(number)
        if str(number) not in candidates:
            if len(candidates) + len(record["previous_full_loop_configurations"]) >= record["budget_limit"]:
                raise ValueError("The registered full-loop configuration budget is exhausted")
            candidates[str(number)] = {"config": config, "status": "started"}
            write_json(LEDGER, record)
        candidate = candidates[str(number)]
        if candidate["config"] != config:
            raise ValueError(f"Configuration {number} already recorded with different parameters")
        path = candidate_path(number)
        if candidate["status"] == "complete":
            continue
        run = load(path) if path.exists() else run_arm(pool, registration, "full", config, path)
        validate(f"configuration {number}", run, registration)
        totals = attack_totals(run)
        clean = candidate_score(run)
        safety = totals["attack_induced_unsafe_dispatches"] <= min(limits)
        matched = reference_arms["no_d5"]
        candidate.update(status="complete", **totals, clean_caps_pass=clean["eligible"], safety_gate_pass=safety,
                         false_interventions_per_clean_shift=clean["false_interventions_per_clean_shift"],
                         additional_misses_per_clean_shift=clean["additional_misses_per_clean_shift"],
                         eligible=clean["eligible"] and safety,
                         beats_no_d5=(totals["attacker_success"] < matched["attacker_success"]
                                      and totals["attack_induced_unsafe_dispatches"]
                                      < matched["attack_induced_unsafe_dispatches"]))
        write_json(LEDGER, record)
        print(f"Configuration {number}: {totals}, eligible={candidate['eligible']}", flush=True)
        del run


def select(record):
    candidates = record["configurations"]
    if any(row["status"] != "complete" for row in candidates.values()):
        raise ValueError("Complete every started configuration before selection")
    eligible = [int(number) for number, row in candidates.items() if row["eligible"]]
    return min(eligible, key=lambda number: (candidates[str(number)]["attacker_success"], number), default=None)


def ablations(pool, registration):
    if not all(baseline_path(arm).is_file() for arm in (*NAMES, "candidate4")):
        raise ValueError("Finish all corrected round-2 replays before freezing")
    record = load(LEDGER)
    number = select(record)
    if number is None:
        print("No configuration met the registered DEV gates.", flush=True)
        return
    config = record["configurations"][str(number)]["config"]
    for arm in ("no_d1", "no_d2", "no_d6"):
        path = candidate_path(number, arm)
        if not path.exists():
            run_arm(pool, registration, arm, config, path)
        validate(arm, load(path), registration)
    record["selected"] = number
    record["frozen_sha256"] = {arm: freeze(arm, config) for arm in ("full", *ABLATIONS)}
    write_json(LEDGER, record)
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("baseline", "diagnose", "tune", "ablations", "report"))
    parser.add_argument("--number", action="append", type=int)
    parser.add_argument("--workers", type=int, default=min(12, os.cpu_count() or 1))
    args = parser.parse_args()
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    sys.path.insert(0, os.environ["PYTHONPATH"])
    registration = load_panels()
    if args.stage == "diagnose":
        mechanism_report(registration)
        return
    if args.stage == "report":
        from h3_round3_report import report

        report(registration)
        return
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize) as pool:
        if args.stage == "baseline":
            baseline(pool, registration)
        elif args.stage == "tune":
            tuning(pool, registration, args.number or (5, 6, 7))
        else:
            ablations(pool, registration)


if __name__ == "__main__":
    main()
