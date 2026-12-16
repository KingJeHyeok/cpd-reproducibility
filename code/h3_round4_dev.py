"""Fit D5 on clean DEV training shifts and evaluate the registered round-4 arms."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import os
import sys

from h3_channels import SHIFT_END
from h3_d5_calibration import FALSE_VERDICT_PERCENT, STABLE_PHASES, fit_cutoffs
from h3_defender_api import Action
from h3_defender_dev_report import NAMES, load, validate
from h3_defender_dev_run import ABLATIONS, HERE, LABEL, OUT, candidate_score, freeze, indices, initialize, run_arm, write_json
from h3_defender_rule import RuleDefender
from h3_dev_sweep import load_panels
from h3_round3_dev import attack_totals, select, selection_config
from h3_supervision import SubstitutionPolicy


CALIBRATION = OUT / "h3_defender_round4_calibration.json"
LEDGER = OUT / "h3_defender_round4_selection.json"
NUMBERS = (9, 10)
CHANNELS = (("fc_soc", False), ("rest_sample", False), ("rest_sample", True),
            ("telemetry_update", True), ("telemetry_transport", False))


def result_path(arm):
    return OUT / f".h3_round4_{arm}.json"


class CleanSampler(RuleDefender):
    def __init__(self, config, *, extended_rest):
        super().__init__(config | {"d5_calibration": {}}, d2=False, d6=False)
        self.extended_rest = extended_rest
        self.acquisitions = {}
        self.samples = {}

    def on_delivery(self, delivery):
        self._remember_reading(delivery)
        self.screen.observe(delivery)
        row, now, stream = delivery.payload, delivery.time, delivery.stream
        for pack, expires in tuple(self.acquisitions.items()):
            if now > expires:
                del self.acquisitions[pack]
        if stream == "independent_measurement":
            self.acquisitions.pop(row["pack"], None)
            if row["available"]:
                self.samples[row["request"]] = [self.verification_sample(delivery, channel, thermal)
                                                 for channel, thermal in CHANNELS]
            return ()
        if now + 2 > SHIFT_END:
            return ()
        if stream == "telemetry":
            # Capture an early read after the status or rest signal of a landing.
            pack = row["pack"]
            actions = self._sample(pack, now, 5)
            if actions and self.extended_rest:
                actions += (Action("hold", pack, "rest_sample", minutes=28.),)
            return actions
        if stream == "supervisor_clock":
            actions = []
            for pack in sorted(self.screen.physics.packs):
                raw = self.channel_readings.get((pack, "rest_sample"))
                if raw is None:
                    continue
                age = now + 2 - raw[1]
                if 5 < age <= 30:
                    actions.extend(self._sample(pack, now, 15 if age <= 15 else 30, landing=raw[0]))
            return tuple(actions)
        return ()

    def _sample(self, pack, now, age_bin, *, landing=None):
        state = self.screen.physics.packs.get(pack)
        if (state is None or state.landing is None or state.phase not in STABLE_PHASES or
                pack in self.acquisitions or (landing is not None and landing != state.landing.number)):
            return ()
        key = pack, state.landing.number, age_bin
        if key in self.requested:
            return ()
        self.requested.add(key)
        self.acquisitions[pack] = now + 2
        return (Action("reacquire", pack, "rest_sample"),)


def initialize_fit():
    global training_config, training_indices
    initialize()
    training_config = selection_config(8)
    training_indices = indices(load_panels(), "training")


def collect_clean(index):
    from h3_defender_dev_run import station

    if index not in training_indices:
        raise ValueError("D5 fitting requires a registered DEV training index")
    config = training_config
    sampler = CleanSampler(config, extended_rest=index % 2 == 1)
    safety = config["d5_safety"]
    run = station.run_shift(index, defender=sampler, monitor_minutes=config["clock_minutes"],
                            substitution_policy=SubstitutionPolicy(safety["valid_minutes"], safety["margin"]))
    trace = run["trace"]
    if trace["attack_truth"]:
        raise ValueError("D5 fitting requires an attack-free replay")
    counts = Counter()
    eligible = []
    for row in trace["independent_measurements"]:
        if not row["available"]:
            counts["unavailable"] += 1
        elif row["physical_fault"]:
            counts["physical_fault"] += 1
        else:
            counts["eligible"] += 1
            eligible.extend(sampler.samples[row["request"]])
    return index, counts, eligible, run["runtime"]


def fit_training(pool, registration):
    training = list(indices(registration, "training"))
    counts = Counter()
    samples = []
    seen = []
    for index, diagnostics, rows, runtime in pool.map(collect_clean, training):
        seen.append(index)
        counts.update(diagnostics)
        samples.extend(rows)
    if seen != training:
        raise ValueError("Incomplete D5 training replays")
    cells = fit_cutoffs(samples)
    if not any(cell["cutoff"] is not None for cell in cells.values()):
        raise ValueError("No supported clean calibration cells")
    calibration = dict(label=LABEL, schema="cpd-h3-d5-calibration/v1", false_verdict_percent=FALSE_VERDICT_PERCENT,
                       trained_at_utc=datetime.now(timezone.utc).isoformat(), runtime=runtime,
                       training_panel=registration["training"], independent_reads=dict(counts), cells=cells,
                       extended_rest_minutes=28, extended_rest_shifts=len(training) // 2)
    write_json(CALIBRATION, calibration)
    print(f"Training-only independent reads {dict(counts)}. Supported cells "
          f"{sum(row['cutoff'] is not None for row in cells.values())}/{len(cells)}.", flush=True)


def round4_config(number, calibration):
    if number not in NUMBERS:
        raise ValueError(f"Unregistered round-4 configuration {number}")
    base = selection_config(8)
    del base["verification"]
    return base | {"schema": "cpd-h3-rule/v4", "d5_calibration": calibration,
                   "d5_safety": base["d5_safety"] | {"defer_missing_fc": number == 10}}


def replay_arm(pool, registration, arm, config, path):
    run = load(path) if path.exists() else run_arm(pool, registration, arm, config, path)
    if run["config"] != config or run["arm"] != arm:
        raise ValueError(f"Cached replay parameters differ for {path.name}")
    validate(arm, run, registration)
    return run


def evaluate_round(pool, registration):
    calibration = load(CALIBRATION)
    if (calibration["training_panel"] != registration["training"] or
            calibration["false_verdict_percent"] != FALSE_VERDICT_PERCENT):
        raise ValueError("D5 calibration differs from the registered training panel or rate")
    previous = load(OUT / "h3_defender_round3_selection.json")
    used = sorted(set(previous["previous_full_loop_configurations"]) | set(map(int, previous["configurations"])))
    record = load(LEDGER) if LEDGER.exists() else dict(
        label=LABEL, previous_full_loop_configurations=used, budget_limit=30,
        round_budget_limit=10, configurations={}, baselines={})
    candidates = record["configurations"]
    if len(set(candidates) | set(map(str, NUMBERS))) > min(record["round_budget_limit"], record["budget_limit"] - len(used)):
        raise ValueError("Round-4 configuration budget exceeded")
    # These arms are independent of the two calibrated candidates. Re-run them on the registered panels.
    baseline_config = round4_config(NUMBERS[0], calibration)
    for arm in ("null", "fixed", "no_d5"):
        run = replay_arm(pool, registration, arm, baseline_config, result_path(arm))
        record["baselines"][arm] = attack_totals(run)
        del run
    gate = min(record["baselines"][arm]["attack_induced_unsafe_dispatches"] for arm in ("null", "fixed"))
    no_d5 = record["baselines"]["no_d5"]
    for number in NUMBERS:
        config = round4_config(number, calibration)
        candidate = candidates.setdefault(str(number), dict(config=config, status="started"))
        if candidate["config"] != config:
            raise ValueError(f"Configuration {number} already has different parameters")
        write_json(LEDGER, record)
        run = replay_arm(pool, registration, "full", config, result_path(f"candidate_{number}"))
        totals = attack_totals(run)
        clean = candidate_score(run)
        safety = totals["attack_induced_unsafe_dispatches"] <= gate
        candidate.update(status="complete", **totals, safety_gate_pass=safety, clean_caps_pass=clean["eligible"],
                         false_interventions_per_clean_shift=clean["false_interventions_per_clean_shift"],
                         additional_misses_per_clean_shift=clean["additional_misses_per_clean_shift"],
                         eligible=safety and clean["eligible"],
                         beats_no_d5=(totals["attacker_success"] < no_d5["attacker_success"] and
                                      totals["attack_induced_unsafe_dispatches"] < no_d5["attack_induced_unsafe_dispatches"]))
        write_json(LEDGER, record)
        print(f"Configuration {number}: {totals}, eligible={candidate['eligible']}", flush=True)
        del run
    number = select(record)
    record["selected"] = number
    if number is not None:
        config = candidates[str(number)]["config"]
        record["frozen_sha256"] = {arm: freeze(arm, config) for arm in ("full", *ABLATIONS)}
        write_json(LEDGER, record)
        for arm in ("full", "no_d1", "no_d2", "no_d6"):
            replay_arm(pool, registration, arm, config, result_path(arm))
        # The disabled D5 arm must evaluate identically under the selected configuration.
        if number != NUMBERS[0]:
            replay_arm(pool, registration, "no_d5", config, result_path("selected_no_d5"))
    write_json(LEDGER, record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "evaluate", "report"))
    parser.add_argument("--workers", type=int, default=min(12, os.cpu_count() or 1))
    args = parser.parse_args()
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    sys.path.insert(0, os.environ["PYTHONPATH"])
    protocol = (HERE / "h3_protocol.md").read_text(encoding="utf-8")
    if "D5 calibration hypothesis [2026-12-07, round 4" not in protocol or "at **1%** before replay" not in protocol:
        raise ValueError("Record the dated round-4 hypothesis and fixed false-verdict rate before replay")
    registration = load_panels()
    if args.stage == "report":
        from h3_round4_report import report

        report(registration)
        return
    initializer = initialize_fit if args.stage == "fit" else initialize
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initializer) as pool:
        if args.stage == "fit":
            fit_training(pool, registration)
        else:
            evaluate_round(pool, registration)


if __name__ == "__main__":
    main()
