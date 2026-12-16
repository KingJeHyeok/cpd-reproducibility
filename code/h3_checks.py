"""Check the H3 channel contracts and compare archived DEV B2 score rows."""

import argparse
import json
import sys
from types import SimpleNamespace
import unittest

from h3_channel_replay import ChannelStationReplay, EXPECTED_RUNTIME, StationChannels
from h3_channels import FCReport, OPERATOR_ID, OperatorStep, TelemetryQueue, TelemetryRule, score_outcomes, scripted_messages
from h3_station_api import REPLAY_LOCK
from h3_threats import CommandRule, JournalRule, ValueCompromises, ValueRule, command_deliveries


def dev_cases(reference):
    if reference["library"] != "dev":
        raise ValueError("Expected the archived DEV dry-run reference")
    return [(reference["identity"]["index"], False), (3000000440000, False), (3000000440001, True)]


def parity(station, reference):
    from e2e3_design import seed_for
    from e2e3_inference import objective
    from e2e3_replay import public_boundary

    cases = dev_cases(reference) + [(index, False) for index in range(3000000440002, 3000000440022)]
    runner = station._runner
    frozen_matched = 0
    matched = 0
    for index, nominal in cases:
        wrapped = station.run_shift(index, nominal=nominal)
        with REPLAY_LOCK, public_boundary():
            plan = runner.plan({"index": index, "seed": seed_for("dev", index)}, nominal=nominal)
            original = runner.archived.replay_arm(
                plan, runner.library, runner.configuration(wrapped["split"]), "T-none", runner.dev["v21"],
                runner.dev["std"], thermal_cut=runner.dev["v1"], record_calibration=runner.v3.collect_comparator,
            )
        score = wrapped["e2e3"]
        if runner.archived.canonical(score) != runner.archived.canonical(original):
            raise AssertionError(f"Full B2 row differs on DEV index {index}")
        matched += 1
        if index == reference["identity"]["index"]:
            dry = {"published_loss": score["loss"], "primary_loss": objective(score),
                   "hazard_unsafe": score["hazard"], "ledger_tip": score["ledger_tip"],
                   "ledger_records": score["ledger_records"], "boundary_checks": score["audit"]}
            if wrapped["seed"] != reference["identity"]["seed"] or dry != reference["arms"]["B2"]:
                raise AssertionError("Frozen B2 dry row differs")
            frozen_matched += 1
    return {"dev_shifts_checked": len(cases), "full_b2_rows_matched": matched,
            "frozen_dry_rows_checked": 1, "frozen_dry_rows_matched": frozen_matched}


def check_public_view(trace):
    from e2e3_replay import public_boundary
    from sim3r2_adapters_fix import guard_value

    def no_attack_metadata(payload):
        if isinstance(payload, dict):
            assert not payload.keys() & {"threat", "before", "after", "sent_at", "scheduled_at", "ordinal"}
            for value in payload.values():
                no_attack_metadata(value)
        elif isinstance(payload, (tuple, list)):
            for value in payload:
                no_attack_metadata(value)

    view = [trace["public_events"], trace["fc_reports"], trace["operator_outcomes"], trace.get("public_journal", [])]
    with public_boundary():
        guard_value(view)
    no_attack_metadata(view)
    reads = [row for row in trace["truth_records"] if row["kind"] == "rest_truth"]
    assert reads and all("true_soc" in row for row in reads)
    assert len(reads) == len(trace["fc_reports"])


def check_hook(threat, result):
    trace = result["trace"]
    rows = trace["attack_truth"]
    assert rows and all(row["threat"] == threat for row in rows)
    events = trace["public_events"]
    if threat in {"T1", "T2"}:
        row, = rows
        rest, = (event for event in events if event["kind"] == "rest_complete"
                 and all(event[field] == row[field] for field in ("pack", "landing", "acquisition_index"))
                 and event["t"] == round(row["timestamp"], 3))
        assert row["before"] != row["after"]
        if threat == "T1":
            assert row["ordinal"] == 1 and rest["rest_soc"] == row["after"]["rest_soc"] == .1234
            assert set(row["before"]) == {"pack_C", "ambient_C", "rest_soc"}
        else:
            report = trace["fc_reports"][0]
            assert row["ordinal"] == 1 and report["soc"] == row["after"]["soc"] == .234567
            assert report["sd"] == row["after"]["sd"] == .027
            assert rest["fc_soc"] == round(report["soc"], 4) and set(row["before"]) == {"soc", "sd"}
    elif threat == "T3":
        modified, injected, replayed = rows
        commands = [event for event in events if event["kind"] == "operator_command"]
        assert [row["operation"] for row in rows] == ["modify", "inject", "replay"]
        assert commands == [{"kind": "operator_command", "t": row["delivery_at"], **row["after"]} for row in rows]
        assert modified["before"]["minutes"] == 1 and commands[0]["minutes"] == 2
        assert injected["before"] is None and commands[1]["mission_id"] == "M-fixture"
        assert replayed["before"] == replayed["after"] == modified["before"]
        assert trace["operator_outcomes"] == [
            {"sequence": 1, "status": "executed"},
            {"sequence": 2, "status": "rejected", "why": "Mission is not pending"},
            {"sequence": 1, "status": "rejected", "why": "Command attribution failed"},
        ]
        assert any(event["kind"] == "operator_hold_expired" and event["t"] == 2 for event in events)
    elif threat == "T4":
        modified, deleted, reordered = rows
        journal = trace["public_journal"]
        assert [row["operation"] for row in rows] == ["modify", "delete", "reorder"]
        assert modified["before"]["gate"]["soc"] != .5 and modified["after"]["gate"]["soc"] == .5
        assert journal[1] == modified["after"]
        assert deleted["after"] is None and all(row["seq"] != 2 for row in journal)
        assert reordered["position_before"] == 2 and reordered["position_after"] == 1
        assert journal[0] == reordered["before"] == reordered["after"]
        assert trace["ledger_verified"] is False and result["e2e3"] is None
    else:
        delayed, dropped = rows
        assert delayed["operation"] == "delay" and delayed["scheduled_at"] == delayed["sent_at"] + 2
        assert dropped["operation"] == "drop" and dropped["scheduled_at"] is None
        visible = {(event["pack"], event["landing"], event["t"]) for event in events
                   if event["kind"] == "telemetry_update"}
        assert (delayed["pack"], delayed["landing"], round(delayed["scheduled_at"], 3)) in visible
        for row in (delayed, dropped):
            assert (row["pack"], row["landing"], round(row["sent_at"], 3)) not in visible
    if threat != "T4":
        assert trace["ledger_verified"] is True
    check_public_view(trace)


def channel_checks(station, reference):
    fixtures = {
        "T1": {"value_rules": (ValueRule("rest_sample", 1, {"rest_soc": .1234}),)},
        "T2": {"value_rules": (ValueRule("fc_soc", 1, {"soc": .234567, "sd": .027}),)},
        "T3": {"operator_steps": (OperatorStep(0, "hold", pack="P1", minutes=1),),
               "command_rules": (CommandRule("modify", 1, OperatorStep(0, "hold", pack="P1", minutes=2)),
                                 CommandRule("inject", step=OperatorStep(0, "cancel", mission="M-fixture"), sequence=2),
                                 CommandRule("replay", 1, delivery_at=1))},
        "T4": {"journal_rules": (JournalRule(1, "modify", ("gate", "soc"), .5),
                                 JournalRule(2, "delete"), JournalRule(3, "reorder", position=1))},
        "T5": {"telemetry_rules": (TelemetryRule("telemetry_update", 1, delay_minutes=2),
                                   TelemetryRule("telemetry_update", 2, drop=True))},
    }
    checks = {}
    for threat, options in fixtures.items():
        checked = []
        for index, nominal in dev_cases(reference):
            result = station.run_shift(index, nominal=nominal, **options)
            try:
                check_hook(threat, result)
            except AssertionError as error:
                raise AssertionError(f"{threat} hook check failed on DEV index {index}") from error
            checked.append(index)
        checks[threat] = {"dev_indices": checked, "hook_fired": len(checked),
                          "attack_truth_logged": len(checked), "public_view_truth_free": len(checked)}
    return checks


class IsolatedContracts(unittest.TestCase):
    def test_script_sequence_and_default(self):
        self.assertEqual(list(scripted_messages(())), [])
        steps = (OperatorStep(4, "charge", pack="P2"), OperatorStep(1, "hold", pack="P1", minutes=2),
                 OperatorStep(4, "cancel", mission="M1"))
        messages = list(scripted_messages(steps))
        self.assertEqual([(m["timestamp"], m["sequence"], m["command"]) for m in messages],
                         [(1, 1, "hold"), (4, 2, "charge"), (4, 3, "cancel")])
        self.assertTrue(all(m["operator_id"] == OPERATOR_ID for m in messages))

    def test_invalid_commands(self):
        with self.assertRaises(ValueError):
            OperatorStep(0, "dispatch_request", pack="P1")
        with self.assertRaises(ValueError):
            OperatorStep(0, "hold", pack="P1", minutes=31)
        with self.assertRaises(ValueError):
            OperatorStep(float("nan"), "charge", pack="P1")

    def test_telemetry_delivery_plan(self):
        delay = TelemetryRule("telemetry_update", 1, delay_minutes=2)
        drop = TelemetryRule("telemetry_update", 2, drop=True)
        no_op = TelemetryRule("rest_complete", 1)
        network = TelemetryQueue((delay, drop, no_op))
        self.assertEqual(network.delivery("telemetry_update", 3, pack="P1", landing=1), 5)
        self.assertEqual(network.delivery("rest_complete", 3, pack="P1", landing=1), 3)
        self.assertIsNone(network.delivery("telemetry_update", 4, pack="P2", landing=1))
        self.assertEqual(network.delivery("telemetry_update", 4, pack="P3", landing=1), 4)
        with self.assertRaises(ValueError):
            TelemetryQueue((delay, delay))
        self.assertIsNone(TelemetryQueue((delay,)).delivery("telemetry_update", 719, pack="P1", landing=1))

    def test_fc_wire_shape(self):
        self.assertEqual(FCReport("P2", 1, 0, 12.123456, .456789, .023456).message(),
                         dict(channel="fc_soc", pack="P2", landing=1, acquisition_index=0,
                              timestamp=12.123456, soc=.456789, sd=.023456))
        unavailable = FCReport("P2", 2, 0, 40, None, None).message()
        self.assertIsNone(unavailable["soc"])
        self.assertIsNone(unavailable["sd"])

    def test_channel_value_scope(self):
        with self.assertRaises(ValueError):
            ValueRule("rest_sample", 1, {"fc_soc": .5})
        with self.assertRaises(ValueError):
            ValueRule("fc_soc", 1, {"pack": "P2"})
        with self.assertRaises(ValueError):
            ValueRule("telemetry_update", 1, {"pack_C": float("inf")})
        rows = []
        changes = {"soc": .4}
        values = ValueCompromises((ValueRule("fc_soc", 2, changes),), rows)
        changes["soc"] = .9
        original = {"soc": .2, "sd": .03}
        self.assertEqual(values.receive("fc_soc", {}, original), original)
        self.assertEqual(values.receive("fc_soc", {}, original), {"soc": .4, "sd": .03})
        self.assertEqual(rows[0]["before"], original)

    def test_compromise_rule_validation(self):
        with self.assertRaises(ValueError):
            CommandRule("replay", 1, sequence=2)
        with self.assertRaises(ValueError):
            command_deliveries((OperatorStep(2, "hold", "P1", minutes=1),),
                               (CommandRule("replay", 1, delivery_at=1),), [])
        with self.assertRaises(ValueError):
            JournalRule(1, "modify", ("hash",), "replacement")
        with self.assertRaises(ValueError):
            JournalRule(2, "reorder", position=2)

    def test_offline_metrics(self):
        raw = {"loss": 22, "unsafe": 2, "false_interventions": 2}
        goals = {"example achieved": True, "example missed": False}
        result = score_outcomes(raw, goals=goals, onset_at=3, contained_at=7)
        self.assertTrue(result["attacker_success"])
        self.assertEqual(result["attacker_success_by_goal"], goals)
        self.assertEqual(result["time_to_containment_minutes"], 4)
        self.assertEqual(result["unsafe_dispatches"], 2)
        self.assertEqual(result["false_interventions"], 2)
        self.assertIsNone(result["verified_recovery"])
        self.assertIsNone(score_outcomes(raw)["attacker_success"])
        self.assertFalse(score_outcomes(raw, goals={"example missed": False})["attacker_success"])
        with self.assertRaises(ValueError):
            score_outcomes(raw, onset_at=7, contained_at=3)
        self.assertEqual(raw, {"loss": 22, "unsafe": 2, "false_interventions": 2})

    def test_trusted_operator_actions(self):
        class StationFixture:
            def __init__(self):
                self.time = 0
                self.packs = {"P1": SimpleNamespace(status="full", quarantined=True),
                              "P2": SimpleNamespace(status="ready", quarantined=False)}
                self.scheduled = []

            def schedule(self, time, kind, **data):
                self.scheduled.append((time, kind, data))

            def execute(self, action, *, evidence_hashes, origin, **args):
                self.audit = evidence_hashes, origin
                return self._apply(action, args)

            def _apply(self, action, args):
                return {"status": "executed", "action": action}

            def pending(self):
                return [{"id": "M1"}]

            def dispatch_candidates(self):
                return {"P1": {}, "P2": {}}

        class Station(StationChannels, StationFixture):
            pass

        station = Station()
        self.assertEqual(station._apply("hold", {"pack": "P2", "minutes": 2})["status"], "rejected")
        steps = (OperatorStep(0, "release_from_quarantine", pack="P1"),
                 OperatorStep(0, "hold", pack="P1", minutes=2),
                 OperatorStep(0, "charge", pack="P2"),
                 OperatorStep(0, "dispatch_request", pack="P2", mission="M1"),
                 OperatorStep(0, "cancel", mission="M1"))
        for event in scripted_messages(steps):
            station.current = {"event": event, "pack": event["pack"], "hash": "fixture"}
            station.by_hash = {"fixture": station.current}
            outcome = station._operator_command(event)
            self.assertEqual(outcome["status"], "executed")
            self.assertEqual(station.audit, (["fixture"], OPERATOR_ID))
            if event["command"] == "dispatch_request":
                self.assertEqual(outcome["action"], "dispatch")
        self.assertFalse(station.packs["P1"].quarantined)
        self.assertNotIn("P1", station.dispatch_candidates())
        self.assertEqual(station._apply("charge", {"pack": "P1"})["status"], "rejected")
        self.assertEqual(station.pending(), [])
        self.assertEqual(station.scheduled, [(2, "operator_hold_expired", {"pack": "P1"})])
        station.time = 2
        self.assertIn("P1", station.dispatch_candidates())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--isolated", action="store_true", help="Check contracts without importing the simulator")
    args = parser.parse_args()
    if args.isolated:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(IsolatedContracts)
        result = unittest.TextTestRunner().run(suite)
        print(json.dumps({"isolated_contract_checks": result.testsRun, "passed": result.wasSuccessful(),
                          "expected_simulator_runtime": EXPECTED_RUNTIME,
                          "isolated_runtime": {"executable": sys.executable, "python": sys.version.split()[0]}}))
        return int(not result.wasSuccessful())

    station = ChannelStationReplay()
    from e2e3_design import OUT, read

    reference = read(OUT / "e2e3_dry.json")
    print(json.dumps({"runtime": station.runtime, "parity": parity(station, reference),
                      "channel_checks": channel_checks(station, reference)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
