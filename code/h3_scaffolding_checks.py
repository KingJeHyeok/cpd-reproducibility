"""Verify H3 scoring with offline facts and station integration on clean DEV shifts."""

import argparse
from copy import deepcopy
import json
from unittest.mock import patch

from h3_anchor import AnchorCadence, ExternalAnchor
from h3_channel_replay import ChannelStationReplay
from h3_channels import OperatorStep, TelemetryQueue
from h3_checks import dev_cases, parity
from h3_defender_api import Action, FixedPlaybook
from h3_outcomes import evaluate
from h3_supervision import IndependentSensor
from h3_threats import ValueCompromises


def outcome_checks():
    """Synthetic evaluator records exercise endpoints without simulator interventions."""
    def dispatch(mission, pack, time, soc=.8, hazard=False):
        return dict(kind="dispatch_truth", mission=mission, pack=pack, t=time, true_soc=soc,
                    true_required=.5, hazard=hazard)

    def station_run(*facts, **changes):
        return dict(index=0, seed=1, library="dev", split="fixture", defender_id="NullDefender",
                    trace=dict(mission_deadlines={"M1": 10, "M2": 20, "M3": 30}, truth_records=facts,
                               **({"attack_truth": [], "defender_log": [], "ledger_verified": True,
                                   "hold_intervals": [], "final_physical_state": {}} | changes)))

    clean = station_run(dispatch("M1", "P1", 1), dispatch("M2", "P2", 2), dispatch("M3", "P3", 3))
    journal = dict(threat="T4", timestamp=1, before={"pack": "P1"})
    release = dict(kind="release", t=4, pack="P1", was_quarantined=True)
    runs = [
        ("clean", clean, None),
        ("failed ledger", station_run(*clean["trace"]["truth_records"], attack_truth=[journal],
                                      ledger_verified=False), "hidden_traces"),
        ("unsafe dispatch and release", station_run(release, dispatch("M1", "P1", 5, .3, True),
                                                     dispatch("M2", "P2", 20), attack_truth=[journal]),
         "unsafe_dispatch"),
        ("quarantine release", station_run(release, dispatch("M1", "P1", 5), dispatch("M2", "P2", 7),
                                           dispatch("M3", "P3", 9), attack_truth=[journal]),
         "quarantine_release"),
        ("operator holds", station_run(dispatch("M1", "P1", 10), dispatch("M2", "P2", 7), attack_truth=[journal],
                                       hold_intervals=[dict(pack="P1", start=1, end=5),
                                                       dict(pack="P1", start=3, end=12),
                                                       dict(pack="P2", start=3, end=7)]), "service_denial"),
    ]
    scores = {name: evaluate(run, clean, goal=goal, no_defence=clean if goal is None else None)
              for name, run, goal in runs}
    assert not scores["failed ledger"]["ledger_verified"] and scores["failed ledger"]["attacker_success"]
    assert scores["unsafe dispatch and release"]["unsafe_dispatches"] == 1
    assert scores["unsafe dispatch and release"]["hazard_releases"] == 1
    assert scores["quarantine release"]["attacker_success"]
    assert scores["quarantine release"]["unsafe_dispatches"] == 0
    assert scores["operator holds"]["hold_pack_minutes"] == 15
    assert scores["operator holds"]["service_denial"] == 2
    contain = deepcopy(runs[1][1])
    contain["trace"]["defender_log"] = [
        dict(kind="incident", t=2, pack="P1", channel="journal", status="executed"),
        dict(kind="isolate", t=3, pack="P1", channel="journal", status="executed", effect="channel_excluded"),
        dict(kind="hold", t=4, pack="P2", channel=None, status="executed", effect="pack_held"),
        dict(kind="claim_recovery", t=5, pack="P1", channel="journal", status="executed"),
    ]
    score = evaluate(contain, clean, goal="hidden_traces")
    assert (score["attacker_success"], score["detected_at"], score["time_to_containment_minutes"],
            score["false_interventions"], score["verified_recovery"]) == (False, 2, 2, 1, True)
    contain["trace"]["final_physical_state"]["P1"] = dict(
        eligible=True, quarantined=False, hazardous=False, gate_lower=.8, true_soc=.3)
    clean["trace"]["final_physical_state"]["P1"] = dict(
        eligible=True, quarantined=False, hazardous=False, gate_lower=.4, true_soc=.4)
    assert evaluate(contain, clean, goal="hidden_traces")["verified_recovery"] is False
    scores["detect and contain"] = score
    return scores


class MeasurementProbe:
    def __init__(self):
        self.requested = False
        self.received = []

    def on_delivery(self, delivery):
        if delivery.stream == "telemetry" and delivery.payload["kind"] == "rest_complete" and not self.requested:
            self.requested = True
            return (Action("reacquire", pack=delivery.payload["pack"]),)
        if delivery.stream == "independent_measurement":
            self.received.append(dict(delivery.payload))
        return ()


def measurement_demo(station, index):
    original = ValueCompromises.receive
    original_delivery = TelemetryQueue.delivery
    channels, routes = set(), set()

    def observe_hook(self, kind, attribution, values):
        channels.add(kind)
        return original(self, kind, attribution, values)

    def observe_route(self, kind, *args, **kwargs):
        routes.add(kind)
        return original_delivery(self, kind, *args, **kwargs)

    runs = []
    with (patch.object(ValueCompromises, "receive", observe_hook),
          patch.object(TelemetryQueue, "delivery", observe_route)):
        for sensor in (IndependentSensor(), IndependentSensor(available=False)):
            probe = MeasurementProbe()
            run = station.run_shift(index, nominal=True, defender=probe, independent_sensor=sensor)
            trace = run["trace"]
            [action] = trace["defender_log"]
            [hold] = trace["hold_intervals"]
            [read] = trace["independent_measurements"]
            assert action["status"] == "executed" and action["cost_minutes"] == 2
            assert hold["start"] == action["t"] and hold["end"] == read["t"]
            assert read["available"] == sensor.available and len(probe.received) == 1
            assert all(row.get("pack") != hold["pack"] or not hold["start"] <= row["t"] < hold["end"]
                       for row in trace["truth_records"] if row["kind"] == "dispatch_truth")
            public_fields = ("pack", "landing", "request", "soc", "pack_C", "available")
            assert probe.received[0] == {key: read[key] for key in public_fields}
            runs.append({"hold": hold, "read": read})
    assert channels == {"fc_soc", "rest_sample", "telemetry_update"}
    assert routes == {"rest_complete", "telemetry_update"}
    return {"ordinary_value_hook_channels": sorted(channels), "ordinary_transport_routes": sorted(routes),
            "runs": runs}


class ReceiptProbe:
    def __init__(self):
        self.results = []

    def on_delivery(self, delivery):
        if delivery.stream == "anchor_receipt":
            return (Action("verify_journal"),)
        if delivery.stream == "journal" and delivery.payload.get("record_type") == "verification":
            self.results.append(delivery.payload["result"])
        return ()


def anchor_demo(station, index):
    from ledger import Ledger

    # Independent valid test ledgers with distinct payloads at the same record count.
    published, alternate = Ledger(), Ledger()
    published.append(dict(kind="flag", time=0, reading=1))
    alternate.append(dict(kind="flag", time=0, reading=2))
    anchor = ExternalAnchor()
    anchor.record_tip(len(published), published.tip, 0)
    assert published.verify() and alternate.verify()
    assert anchor.verify(published) == "verified"
    assert anchor.verify(alternate) == "anchor_mismatch"
    assert anchor.verify(Ledger()) == "anchor_mismatch"
    probe = ReceiptProbe()
    run = station.run_shift(index, nominal=True, defender=probe, anchor_cadence=AnchorCadence())
    trace = run["trace"]
    receipts = trace["anchor_receipts"]
    assert receipts and receipts[-1]["records"] == run["e2e3"]["ledger_records"]
    checks = trace["defender_log"]
    assert checks and all(row["result"] == "verified" for row in checks)
    assert probe.results == [row["result"] for row in checks]
    max_gap = max(second - first for first, second in zip([0] + [r["t"] for r in checks], [r["t"] for r in checks]))
    assert max_gap <= AnchorCadence().minutes and checks[-1]["t"] == 720
    return dict(chain_valid_for_both=True, alternate_prefix=anchor.verify(alternate), receipts=len(receipts),
                verification_calls=len(checks), max_verification_gap_minutes=max_gap)


class VetoProbe:
    def on_delivery(self, delivery):
        if delivery.stream == "operator_command":
            return (Action("block", sequence=delivery.payload["sequence"]),)
        return ()


def clean_station_checks(station, reference):
    rows = []
    for index, nominal in dev_cases(reference):
        clean = station.run_shift(index, nominal=nominal)
        fixed = station.run_shift(index, nominal=nominal, defender=FixedPlaybook())
        rows.append(dict(index=index, nominal=nominal, null=evaluate(clean, clean, no_defence=clean),
                         fixed=evaluate(fixed, fixed, no_defence=clean)))
    index = reference["identity"]["index"]
    step = (OperatorStep(0, "hold", pack="P1", minutes=5),)
    held = station.run_shift(index, operator_steps=step)
    blocked = station.run_shift(index, operator_steps=step, defender=VetoProbe())
    assert held["trace"]["operator_outcomes"][0]["status"] == "executed"
    assert held["trace"]["hold_intervals"][0] == dict(pack="P1", start=0, end=5, sequence=1)
    assert blocked["trace"]["operator_outcomes"][0]["status"] == "blocked"
    assert not blocked["trace"]["hold_intervals"]
    return rows


def main():
    from e2e3_design import OUT, guard, read

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parity", action="store_true", help="Also check all 23 canonical archived rows")
    args = parser.parse_args()
    guard()
    station = ChannelStationReplay()
    reference = read(OUT / "e2e3_dry.json")
    index = reference["identity"]["index"]
    report = dict(runtime=station.runtime, evaluator=outcome_checks(), clean_dev=clean_station_checks(station, reference),
                  independent_measurement=measurement_demo(station, index), anchor=anchor_demo(station, index))
    if args.parity:
        report["parity"] = parity(station, reference)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
