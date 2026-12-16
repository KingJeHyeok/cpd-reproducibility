"""Fit and evaluate the H3 rule defender on registered DEV panels only."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory

from h3_dev_sweep import FixtureRng, HERE, PairedReferences, load_panels, scenario_seed


OUT = HERE / "out"
FROZEN = HERE / "frozen"
ABLATIONS = {"no_d5": "d5", "no_d1": "d1", "no_d2": "d2", "no_d6": "d6"}
LABEL = "DEV, development; not confirmatory"
ROUND2_LEDGER = OUT / ".h3_round2_selection_work.json"
ROUND1_COMMIT = "60bc210cc4a9feee11605d6e3337c0f5f8eb2a8e"


def initialize(round1_source=None):
    global station
    sys.path.insert(0, os.environ["PYTHONPATH"])
    if round1_source is not None:
        sys.path.insert(0, round1_source)
    from h3_channel_replay import ChannelStationReplay
    from e2e3_design import guard

    guard()
    station = ChannelStationReplay()


def plain(value):
    from collections.abc import Mapping

    if isinstance(value, Mapping):
        return {key: plain(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [plain(item) for item in value]
    return value


class TrainingObserver:
    def __init__(self):
        self.deliveries = []

    def on_delivery(self, delivery):
        row = delivery.payload
        if delivery.stream == "journal":
            keep = (row["record_type"] in {"gate_report", "charge_back"}
                    or (row["record_type"] == "action" and row["status"] == "executed"))
        else:
            keep = delivery.stream != "anchor_receipt"
        if keep:
            self.deliveries.append((delivery.stream, delivery.time, plain(row)))
        return ()


def collect(index):
    observer = TrainingObserver()
    run = station.run_shift(index, defender=observer)
    # Offline sample eligibility only. No truth is passed to the physical observer.
    onsets = [(row.get("pack"), row["t"]) for row in run["trace"]["truth_records"]
              if row["kind"] == "incident_onset"]
    return dict(index=index, deliveries=observer.deliveries, onsets=onsets, runtime=run["runtime"])


def indices(registration, panel):
    return range(registration[panel]["start"], registration[panel]["stop"])


def write_json(path, value):
    with path.open("w", encoding="utf-8") as output:
        json.dump(value, output, separators=(",", ":"), allow_nan=False)
        output.write("\n")


def fit(rows):
    from collections import defaultdict
    import numpy as np
    from h3_defender_physics import ADC_LIMITS, PhysicalObserver

    def samples(shifts, priors):
        for shift in shifts:
            observer = PhysicalObserver(priors)
            for stream, now, row in shift["deliveries"]:
                residuals = observer.update(stream, now, row)
                pack = row.get("pack")
                if pack is None or any((target is None or target == pack) and time <= now
                                       for target, time in shift["onsets"]):
                    continue
                yield stream, now, row, observer.packs[pack].landing, residuals

    fitting, calibration = rows[::2], rows[1::2]
    initial = {"cooling_tau": 26., "energy_bias": 0.}
    energy, thermal = [], []
    for stream, time, row, landed, _ in samples(fitting, initial):
        if stream != "telemetry" or landed is None or row.get("landing") != landed.number:
            continue
        if row["kind"] == "rest_complete" and landed.expected is not None and landed.witness is not None:
            energy.append(landed.witness - landed.expected)
        if row["kind"] == "telemetry_update" and not (ADC_LIMITS | {None}).intersection(
                (landed.ambient, landed.observed_C, landed.touchdown_C)):
            thermal.append((time - landed.touchdown, landed.ambient, landed.touchdown_C, landed.observed_C))
    ages, ambient, start, actual = np.array(thermal).T
    grid = np.geomspace(8., 80., 121)
    errors = np.mean(np.abs(ambient + (start - ambient) * np.exp(-ages / grid[:, None]) - actual), axis=1)
    priors = dict(energy_bias=float(np.median(energy)), cooling_tau=float(grid[np.argmin(errors)]))
    residuals = defaultdict(list)
    for _, _, _, _, sample in samples(calibration, priors):
        for name, value in sample.items():
            residuals[name].append(value)
    # Resolution floors keep quantized and synchronous cross-channel residuals usable.
    floors = {"thermal": 2., "ambient": 1., "status_rest_temperature": 1.5,
              "rest_fc": .12, "rest_witness": .12, "fc_witness": .12,
              "charge_rest": .10, "charge_fc": .10, "charge_energy": .15,
              "fc_energy": .15, "rest_energy": .15}
    quantiles = {"thermal": .975}
    scales = {name: max(floor, float(np.quantile(np.abs(residuals[name]), quantiles.get(name, .995))))
              for name, floor in floors.items()}
    return priors | {"scales": scales, "training": {"fit_shifts": len(fitting), "calibration_shifts": len(calibration),
                    "energy_fit_samples": len(energy), "thermal_fit_samples": len(thermal),
                    "residual_samples": {name: len(values) for name, values in sorted(residuals.items())},
                    "default_quantile": .995, "quantile_overrides": quantiles}, "runtime": rows[0]["runtime"]}


def configuration(priors, multiplier):
    return {"schema": "cpd-h3-rule/v1", "label": LABEL, "priors": priors,
            "residual_multiplier": multiplier, "single_thermal_multiplier": 1.5 * multiplier,
            "telemetry_grace_minutes": .75, "clock_minutes": 5., "anchor_records": 10,
            "initial_hold_minutes": 2., "escalation_minutes": 6., "stop_minutes": 2.,
            "verification": {"energy_soc": priors["scales"]["rest_energy"], "witness_soc": .13, "cooling_C": 7.,
                             "channel_soc": .13, "channel_C": 5.}}


def make_defender(arm, config):
    from h3_anchor import AnchorCadence
    from h3_defender_api import FixedPlaybook, NullDefender
    from h3_defender_rule import RuleDefender
    from h3_supervision import SubstitutionPolicy

    if arm == "null":
        return NullDefender(), {}
    if arm == "fixed":
        return ObservedFixed(FixedPlaybook()), {"defender_id": "FixedPlaybook"}
    switches = {name: name != ABLATIONS.get(arm) for name in ("d1", "d2", "d5", "d6")}
    cadence = AnchorCadence(config["anchor_records"], config["clock_minutes"]) if switches["d6"] else None
    options = {"defender_id": arm, "anchor_cadence": cadence, "monitor_minutes": config["clock_minutes"]}
    if config.get("gate_projection") and switches["d5"]:
        options["gate_projection"] = True
    if config.get("d5_safety") and switches["d5"]:
        policy = config["d5_safety"]
        options["substitution_policy"] = SubstitutionPolicy(
            policy["valid_minutes"], policy["margin"], policy["preserve_gate"])
    return RuleDefender(config, **switches), options


class ObservedFixed:
    def __init__(self, defender):
        self.defender = defender
        self.incidents = []

    def on_delivery(self, delivery):
        actions = self.defender.on_delivery(delivery)
        row = delivery.payload
        for action in actions:
            if action.kind != "incident":
                continue
            if delivery.stream == "telemetry":
                evidence = tuple(name for name in ("sensor_mismatch", "ambient_probe_invalid", "unavailable")
                                 if row.get(name))
            else:
                evidence = ("fc_read_unavailable" if delivery.stream == "fc_report" else "charger_message",)
            self.incidents.append(dict(time=delivery.time, stream=delivery.stream, pack=action.pack,
                                       channel=action.channel, diagnosis=action.diagnosis, evidence=evidence))
        return actions


def measure(run, reference, defender, *, goal=None, null=None):
    from h3_outcomes import _exposures, _names, evaluate, verification_truth

    score = evaluate(run, reference, goal=goal, no_defence=null)
    exposures = tuple(_exposures(run["trace"]))
    score["incidents"] = [item | {"matches_attack": any(item["time"] >= exposure.time and _names(exposure, item)
                                                       for exposure in exposures)}
                          for item in getattr(defender, "incidents", ())]
    score["independent_reads"] = len(run["trace"]["independent_measurements"])
    score["available_independent_reads"] = sum(row["available"] for row in run["trace"]["independent_measurements"])
    checks = getattr(defender, "verifications", [])
    if "recovery_checks" in run["trace"]:
        score["verifications"] = verification_truth(run["trace"], checks)
    score["d3_calls"] = getattr(defender, "decision_calls", 0)
    score["delivery_count"] = getattr(defender, "deliveries", 0)
    score["d3_cpu_ns"] = getattr(defender, "decision_ns", 0)
    return score


def evaluate_shift(job):
    from numpy.random import Generator, PCG64
    from redteam_h3.attacks_dev import SCENARIOS

    panel, index, arm, config, *audit = job

    def replay(**fixtures):
        defender, options = make_defender(arm, config)
        run = station.run_shift(index, nominal=panel == "clean_cap", defender=defender,
                                **(options | fixtures | ({"audit_dispatch": True} if audit else {})))
        return run, defender

    if panel == "clean_cap":
        reference, observer = replay()
        null = reference if arm == "null" else station.run_shift(index, nominal=True)
        return dict(index=index, clean=measure(reference, reference, observer, null=null))
    paired = PairedReferences(replay)
    cases = []
    for scenario, factory in sorted(SCENARIOS.items()):
        for q in (1, 2, 3, 4):
            seed = scenario_seed(index, scenario, q)
            case = factory(severity=q / 4)
            fixtures = case.fixtures(FixtureRng(Generator(PCG64(seed))))
            reference, _ = paired(fixtures)
            run, defender = replay(**fixtures)
            cases.append({"scenario": scenario, "severity": q / 4, "seed_hex": f"{seed:064x}"} |
                         measure(run, reference, defender, goal=case.goal))
            if audit:
                from h3_round3_diagnosis import audit_case

                cases[-1]["audit"] = audit_case(run, reference)
    return dict(index=index, cases=cases)


def run_arm(pool, registration, arm, config, filename, *, audit=False):
    from time import perf_counter

    start = perf_counter()
    jobs = [(panel, index, arm, config, *((True,) if audit and panel == "selection" else ()))
            for panel in ("clean_cap", "selection")
            for index in indices(registration, panel)]
    rows = []
    for row in pool.map(evaluate_shift, jobs):
        rows.append(row)
        if len(rows) == registration["clean_cap"]["size"] or len(rows) % 32 == 0:
            print(f"{arm}: {len(rows)}/{len(jobs)} shifts in {perf_counter() - start:.1f} s", flush=True)
    output = dict(arm=arm, config=config, wall_seconds=perf_counter() - start,
                  clean_cap=[row for row in rows if "clean" in row], selection=[row for row in rows if "cases" in row])
    write_json(filename, output)
    return output


def candidate_score(output):
    clean = [row["clean"] for row in output["clean_cap"]]
    false = sum(row["false_interventions"] for row in clean) / len(clean)
    missed = sum(row["service_cost"] for row in clean) / len(clean)
    cases = [case for shift in output["selection"] for case in shift["cases"]]
    return {"successes": sum(case["attacker_success"] for case in cases), "attacked_runs": len(cases),
            "false_interventions_per_clean_shift": false, "additional_misses_per_clean_shift": missed,
            "eligible": false <= .5 and missed <= .25}


def freeze(arm, config):
    from h3_defender_rule import RuleDefender

    disabled = ABLATIONS.get(arm)
    switches = {name: name != disabled for name in ("d1", "d2", "d5", "d6")}
    files = ("h3_defender_api.py", "h3_defender_rule.py", "h3_defender_physics.py", "h3_anchor.py",
             "h3_supervision.py", "h3_channel_replay.py", "h3_outcomes.py")
    if config["schema"] in {"cpd-h3-rule/v3", "cpd-h3-rule/v4"}:
        files += ("h3_defender_dev_run.py", "h3_dev_sweep.py")
    if config["schema"] == "cpd-h3-rule/v4":
        files += ("h3_d5_calibration.py", "h3_round4_dev.py")
    source = {filename: sha256((HERE / filename).read_bytes()).hexdigest() for filename in files}
    payload = dict(config, components=switches, physics_only_anchor_mask=arm == "no_d2",
                   decision_class=RuleDefender.__name__, source_sha256=source)
    name = "h3_full_rule" if arm == "full" else f"h3_ablation_{arm}"
    filename = FROZEN / f"{name}.json"
    encoded = (json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
    digest = sha256(encoded).hexdigest()
    for path, content in ((filename, encoded),
                          (filename.with_suffix(".sha256"), f"{digest}  {filename.name}\n".encode("ascii"))):
        path.write_bytes(content)
    return digest


def selected_candidate(record):
    eligible = [row for row in record if row["number"] >= 3 and row.get("eligible")]
    if not eligible:
        raise ValueError("No redesigned rule configuration met both DEV caps")
    return min(eligible, key=lambda row: (row["successes"], row["number"]))


def round_config():
    frozen = json.loads((FROZEN / "h3_full_rule.json").read_text(encoding="utf-8"))
    return {key: value for key, value in frozen.items()
            if key not in {"components", "source_sha256", "decision_class", "physics_only_anchor_mask", "gate_projection"}}


def round2_file(arm, number):
    suffix = "4" if number == 4 and arm in {"full", "no_d1", "no_d2", "no_d6"} else ""
    return OUT / f".h3_round2_{arm}{suffix}_work.json"


def round2(pool, registration, *, gate_projection=False):
    if ROUND2_LEDGER.exists():
        record = json.loads(ROUND2_LEDGER.read_text(encoding="utf-8"))
    else:
        old_report = json.loads((OUT / "h3_defender_dev.json").read_text(encoding="utf-8"))
        record = [row | {"round": 1} for row in old_report["configuration_log"] if row["number"] in (1, 2)]
        if [row["number"] for row in record] != [1, 2]:
            raise ValueError("Expected the two logged round-1 selection configurations")
        config = round_config()
        config["schema"] = "cpd-h3-rule/v2"
        record.append({"number": 3, "round": 2, "config": config, "status": "started"})
        write_json(ROUND2_LEDGER, record)
    if gate_projection and len(record) == 3:
        base = record[-1]
        if base["status"] != "complete":
            raise ValueError("Finish evaluating configuration 3 first")
        record.append({"number": 4, "round": 2, "config": base["config"] | {"gate_projection": True},
                       "status": "started"})
        write_json(ROUND2_LEDGER, record)
    candidate = record[3 if gate_projection else 2]
    if candidate["status"] == "started":
        result = run_arm(pool, registration, "full", candidate["config"], round2_file("full", candidate["number"]))
        candidate.update(status="complete", **candidate_score(result))
        write_json(ROUND2_LEDGER, record)
    selected = selected_candidate(record)
    for arm in ("full", *ABLATIONS):
        freeze(arm, selected["config"])
    for arm in ("null", "fixed", *ABLATIONS):
        if gate_projection and (selected["number"] == 3 or arm in {"null", "fixed", "no_d5"}):
            continue
        filename = round2_file(arm, selected["number"])
        if not filename.exists():
            run_arm(pool, registration, arm, selected["config"], filename)


def round1_metrics(workers, registration, source):
    def archived_file(path):
        return check_output(["git", "show", f"{ROUND1_COMMIT}:analysis/cpd/{path}"], cwd=HERE.parent.parent)

    manifest = json.loads(archived_file("frozen/h3_full_rule.json"))
    config = {key: value for key, value in manifest.items()
              if key not in {"components", "source_sha256", "decision_class", "physics_only_anchor_mask"}}
    with TemporaryDirectory(prefix=".h3_round1_", dir=OUT) as scratch:
        directory = Path(scratch) if source is None else source.resolve()
        for filename, digest in manifest["source_sha256"].items():
            path = directory / filename
            content = archived_file(filename) if source is None else path.read_bytes()
            if source is None and sha256(content).hexdigest() != digest:
                content = content.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            if sha256(content).hexdigest() != digest:
                raise ValueError(f"Wrong archived source for {filename}")
            if source is None:
                path.write_bytes(content)
        with ProcessPoolExecutor(max_workers=workers, initializer=initialize, initargs=(str(directory),)) as pool:
            for arm in ("full", "no_d1", "no_d2", "no_d6"):
                filename = OUT / f".h3_round1_{arm}_work.json"
                if not filename.exists():
                    run_arm(pool, registration, arm, config, filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("collect", "fit", "round2", "round1-metrics"))
    parser.add_argument("--workers", type=int, default=min(12, os.cpu_count() or 1))
    parser.add_argument("--round1-source", type=Path)
    parser.add_argument("--gate-projection", action="store_true")
    args = parser.parse_args()
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    registration = load_panels()
    observations = OUT / ".h3_training_work.json"
    if args.stage == "fit":
        sys.path.insert(0, os.environ["PYTHONPATH"])
        rows = json.loads(observations.read_text(encoding="utf-8"))
        if [row["index"] for row in rows] != list(indices(registration, "training")):
            raise ValueError("Expected the full registered training panel")
        result = fit(rows)
        write_json(OUT / ".h3_fit_work.json", result)
        print(json.dumps(result, indent=2))
        return
    if args.stage == "collect":
        with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize) as pool:
            rows = list(pool.map(collect, indices(registration, "training")))
        write_json(observations, rows)
        print(f"Collected training observations from {len(rows)} DEV shifts", flush=True)
        return

    sys.path.insert(0, os.environ["PYTHONPATH"])
    sys.path.insert(0, str(HERE.parent))
    if args.stage == "round1-metrics":
        round1_metrics(args.workers, registration, args.round1_source)
        return
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize) as pool:
        round2(pool, registration, gate_projection=args.gate_projection)


if __name__ == "__main__":
    main()
