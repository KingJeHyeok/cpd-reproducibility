"""Isolation, replay determinism and the 23-row H3 DEV null regression."""

import ast
from collections.abc import Mapping
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest


CPD = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CPD), str(CPD.parent)]

from h3_checks import parity
from h3_channel_replay import ChannelStationReplay
from h3_d5_calibration import fit_cutoffs, residual_sample, test_residual
from h3_defender_api import Action, Delivery
from h3_defender_dev_run import configuration, make_defender
from h3_defender_physics import Landing, Pack
from h3_defender_rule import Finding, RuleDefender, Screen, Verification
from h3_dev_sweep import PairedReferences
from h3_outcomes import evaluate
from h3_supervision import IndependentSensor, SubstitutionPolicy, Supervision


def model():
    frozen = CPD / "frozen" / "h3_full_rule.json"
    if frozen.is_file():
        return json.loads(frozen.read_text(encoding="utf-8"))
    priors = {"energy_bias": 0., "cooling_tau": 25., "scales": {
        "fc_energy": .7, "rest_energy": .7, "rest_fc": .12, "fc_witness": .12, "rest_witness": .12,
        "thermal": 6., "ambient": 1., "status_rest_temperature": 1.5,
        "charge_rest": .12, "charge_fc": .1, "charge_energy": .7}}
    return configuration(priors, 1.)


class RuleDefenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from e2e3_design import guard

        guard()
        cls.station = ChannelStationReplay()

    def test_only_public_deliveries_enter_defender(self):
        from sim3r2_adapters_fix import guard_value

        allowed = {"collections.abc", "dataclasses", "hashlib", "json", "time", "math", "statistics",
                   "collections", "h3_anchor", "h3_channels", "h3_d5_calibration", "h3_defender_api",
                   "h3_defender_physics"}
        for filename in ("h3_defender_rule.py", "h3_defender_physics.py", "h3_d5_calibration.py"):
            source = ast.parse((CPD / filename).read_text(encoding="utf-8"))
            dependencies = set()
            for node in ast.walk(source):
                if isinstance(node, ast.ImportFrom):
                    dependencies.add(node.module)
                elif isinstance(node, ast.Import):
                    dependencies.update(item.name for item in node.names)
            self.assertLessEqual(dependencies, allowed)

        excluded = {"attack_truth", "truth_records", "true_soc", "final_physical_state", "scenario", "goal",
                    "ordinal", "c1_assignment", "sent_at", "before", "after"}

        def check(value):
            if isinstance(value, Mapping):
                self.assertFalse(excluded.intersection(value))
                return {key: check(item) for key, item in value.items()}
            if isinstance(value, tuple):
                return [check(item) for item in value]
            return value

        class Probe(RuleDefender):
            def on_delivery(probe, delivery):
                self.assertIsInstance(delivery, Delivery)
                self.assertFalse(hasattr(delivery, "__dict__"))
                self.assertFalse(hasattr(delivery, "station"))
                guard_value(check(delivery.payload))
                with self.assertRaises(TypeError):
                    delivery.payload["unexpected"] = True
                return super().on_delivery(delivery)

        _, options = make_defender("full", model())
        defender = Probe(model())
        replay = self.station.run_shift(3000000450000, defender=defender, **options)
        self.assertGreater(defender.deliveries, 0)
        self.assertTrue(replay["trace"]["truth_records"])

    def test_deterministic_defender_actions_and_replay(self):
        from h3_channels import OPERATOR_ID, OperatorStep

        def replay():
            defender, options = make_defender("full", model())
            result = self.station.run_shift(3000000450002, defender=defender, **options,
                                            operator_steps=(OperatorStep(200, "hold", "P1", minutes=2),))
            return result["trace"], defender.incidents, defender.verifications, defender.decision_calls

        self.assertEqual(replay(), replay())
        row = dict(operator_id=OPERATOR_ID, sequence=2, timestamp=5., command="hold", pack="P1",
                   mission_id=None, minutes=3., kind="operator_command", t=5.)
        screen = Screen(model())
        screen.cyber.pending_journal_command = row.copy()
        finding, = screen.observe(Delivery.station_message("operator_command", 5., row))
        self.assertEqual(finding.evidence, ("command_sequence_gap",))

    def test_only_current_independent_acquisition_can_supply_a_substitute(self):
        with self.assertRaises(ValueError):
            Action("substitute_reading", "P1", "fc_soc")
        with self.assertRaises(ValueError):
            Action("substitute_reading", "P1", "fc_soc", source="telemetry")

        class Probe:
            started = False

            def on_delivery(self, delivery):
                row = delivery.payload
                if delivery.stream == "telemetry" and row["kind"] == "rest_complete" and not self.started:
                    self.started = True
                    return (Action("substitute_reading", row["pack"], "fc_soc", source="independent"),
                            Action("reacquire", row["pack"], "fc_soc"))
                if delivery.stream == "independent_measurement" and row["available"]:
                    pack = row["pack"]
                    other = "P2" if pack == "P1" else "P1"
                    valid = Action("substitute_reading", pack, "fc_soc", source="independent")
                    return (Action("substitute_reading", other, "fc_soc", source="independent"),
                            Action("substitute_reading", pack, "rest_sample", source="independent"),
                            valid, valid, Action("claim_recovery", pack, "fc_soc"))
                return ()

        trace = self.station.run_shift(3000000452000, nominal=True, defender=Probe())["trace"]
        substitutions = [row for row in trace["defender_log"] if row["kind"] == "substitute_reading"]
        self.assertEqual([row["status"] for row in substitutions],
                         ["rejected", "rejected", "rejected", "executed", "rejected"])
        selected = substitutions[3]
        read, = trace["independent_measurements"]
        self.assertEqual((selected["request"], selected["pack"], selected["landing"]),
                         (read["request"], read["pack"], read["landing"]))
        check, = trace["recovery_checks"]
        self.assertTrue(check["eligible"])
        self.assertTrue(check["isolated"])
        self.assertAlmostEqual(check["gate_lower"], max(0., read["soc"] - .06))

    def test_paired_metrics_count_new_unsafe_missions_when_absolute_totals_match(self):
        deadlines = {"a": 30., "b": 30., "c": 30.}

        def dispatch(mission, soc, time=10.):
            return dict(kind="dispatch_truth", mission=mission, t=time, pack="P1", true_soc=soc,
                        true_required=.5, hazard=False)

        def run(dispatches, exposures):
            trace = dict(mission_deadlines=deadlines, truth_records=dispatches, attack_truth=exposures,
                         defender_log=[], hold_intervals=[], ledger_verified=True)
            return dict(trace=trace, index=1, seed=2, library="dev", split="primary", defender_id="rule")

        reference = run([dispatch("a", .4), dispatch("b", .7)], [])
        exposure = dict(threat="T1", kind="fc_soc", pack="P1", timestamp=1., before=.2, after=.8)
        attacked = run([dispatch("a", .7), dispatch("b", .4, 30.)], [exposure])
        result = evaluate(attacked, reference, goal="unsafe_dispatch")
        self.assertTrue(result["attacker_success"])
        self.assertEqual(result["unsafe_dispatches"], 1)
        self.assertEqual(result["attack_induced_unsafe_dispatches"], 1)
        self.assertEqual(result["absolute_service_denial"], 2)
        self.assertEqual(result["attack_induced_service_denial"], 1)
        self.assertEqual(result["service_denial"], 1)

    def test_reference_retains_trusted_script_and_sensor_configuration(self):
        from h3_channels import OperatorStep
        from h3_threats import ValueRule

        calls = []

        def replay(**fixtures):
            calls.append(fixtures)
            return self.station.run_shift(3000000452000, nominal=True, **fixtures)

        fixtures = {"operator_steps": (OperatorStep(0, "hold", "P1", minutes=2),),
                    "independent_sensor": IndependentSensor(minutes=3),
                    "value_rules": (ValueRule("fc_soc", 1, {"soc": None, "sd": None}),)}
        references = PairedReferences(replay)
        reference = references(fixtures)
        self.assertIs(reference, references(fixtures | {"value_rules": ()}))
        self.assertEqual(calls, [{key: fixtures[key] for key in ("operator_steps", "independent_sensor")}])
        self.assertEqual(reference["trace"]["operator_outcomes"], [{"sequence": 1, "status": "executed"}])
        attacked = replay(**fixtures)
        self.assertTrue(attacked["trace"]["attack_truth"])
        self.assertFalse(reference["trace"]["attack_truth"])
        self.assertEqual(attacked["trace"]["operator_outcomes"], reference["trace"]["operator_outcomes"])
        evaluate(attacked, reference, goal="deny_service")
        unscripted = references(fixtures | {"operator_steps": ()})
        with self.assertRaisesRegex(ValueError, "trusted operator script"):
            evaluate(attacked, unscripted, goal="deny_service")

    def test_substitution_expires_with_lifecycle_or_age_and_caps_dispatch(self):
        station = Supervision()
        state = SimpleNamespace(flights=2, charge_ticket=4, status="ready")
        station.packs = {"P1": state}
        station.time = 19.
        station._substitution_policy = SubstitutionPolicy(10., .08)
        reading = dict(landing=2, charge_ticket=4, expires=20., soc=.8, soc_ceiling=.65, request=3)
        station._substitutions = {("P1", "fc_soc"): reading}
        gate = {"lower": .7}
        self.assertAlmostEqual(station._independent_gate("P1", gate)["lower"], .65)
        self.assertAlmostEqual(station._independent_gate("P1", {"lower": .5})["lower"], .5)
        self.assertEqual(station._substitution("P1", "fc_soc"), reading)
        for key, changed in (("status", "dispatched"), ("status", "charging"),
                             ("charge_ticket", 5), ("flights", 3)):
            with self.subTest(key=key, changed=changed):
                original = getattr(state, key)
                setattr(state, key, changed)
                self.assertIsNone(station._substitution("P1", "fc_soc"))
                setattr(state, key, original)
        station.time = 20.
        self.assertIsNone(station._substitution("P1", "fc_soc"))
        self.assertIs(station._independent_gate("P1", gate), gate)

    def test_expired_substitution_requests_one_fresh_read(self):
        config = model()
        config["d5_safety"] = {"valid_minutes": 10.}
        defender = RuleDefender(config, d2=False)
        defender.screen.physics.packs["P1"] = Pack(flights=2, phase="ready")
        defender.substituted["P1", "fc_soc"] = 2
        defender.substitution_times["P1", "fc_soc"] = 5.
        clock = lambda time: Delivery.station_message("supervisor_clock", time, {})
        self.assertEqual(defender.on_delivery(clock(14.)), ())
        self.assertEqual(defender.on_delivery(clock(15.)), (Action("reacquire", "P1", "fc_soc"),))
        self.assertEqual(defender.on_delivery(clock(20.)), ())

    def test_d5_verdicts_compare_independent_read_with_channel_and_prediction(self):
        config = configuration(model()["priors"], 1.5)
        config["verification"] |= {"energy_soc": .12, "channel_soc": .12}
        cases = (
            (.9, .4, True, "compromised", ("substitute_reading", "claim_recovery")),
            (.9, .9, True, "false_alarm", ("restore_channel",)),
            (.1, .9, True, "physical_fault", ("quarantine",)),
            (.1, None, False, "unavailable", ("hold",)),
        )
        for claimed, measured, available, verdict, expected in cases:
            with self.subTest(verdict=verdict):
                defender = RuleDefender(config)
                state = Pack(flights=1, phase="ready",
                             landing=Landing(1, 0., 5., 20., .8, .4, .4, .4, 22., ambient=20.))
                defender.screen.physics.packs["P1"] = state
                defender.channel_readings["P1", "fc_soc"] = (1, 5., claimed, None)
                finding = Finding("fc_soc", "P1", ("fc_energy",), landing=1)
                defender.pending["P1"] = Verification(finding, 5.)
                delivery = Delivery.station_message("independent_measurement", 7., {
                    "pack": "P1", "landing": 1, "request": 1,
                    "available": available, "soc": measured, "pack_C": 20. if available else None})
                actions = defender.on_delivery(delivery)
                self.assertEqual(tuple(action.kind for action in actions), expected)
                self.assertEqual(defender.verifications[-1]["case"], verdict)
                if verdict == "unavailable":
                    defender.pending["P1"] = Verification(finding, 5.)
                    self.assertEqual(defender.on_delivery(delivery), ())

    def test_round3_ambiguous_d5_verdict_keeps_quarantine_bounded_to_d4_evidence(self):
        config = configuration(model()["priors"], 1.5)
        config["verification"]["energy_soc"] = .12
        config["d5_safety"] = {"valid_minutes": 10., "defer_missing_fc": False}
        defender = RuleDefender(config)
        defender.screen.physics.packs["P1"] = Pack(
            flights=1, phase="ready",
            landing=Landing(1, 0., 5., 20., .8, .4, .4, .4, 22., ambient=20.))
        defender.channel_readings["P1", "fc_soc"] = (1, 5., .1, None)
        finding = Finding("fc_soc", "P1", ("fc_energy",), landing=1)
        defender.pending["P1"] = Verification(finding, 5.)
        actions = defender.on_delivery(Delivery.station_message("independent_measurement", 7., {
            "pack": "P1", "landing": 1, "request": 1, "available": True, "soc": .9, "pack_C": 20.}))
        self.assertEqual(defender.verifications[-1]["case"], "physical_fault")
        self.assertEqual(actions, ())

    def test_calibrated_d5_requires_two_supported_tests(self):
        config = model()
        cells = {f"{metric}/5/ready/moderate": {"samples": 120, "cutoff": cutoff} for metric, cutoff in (
            ("fc_soc_soc", 4.), ("prediction_fc_soc_soc", .2))}
        config["d5_calibration"] = {"cells": cells}
        config["d5_safety"] = {"valid_minutes": 20., "prediction_allowance": .12}
        cases = (
            (.9, .4, True, 5., "compromised", ("substitute_reading", "claim_recovery")),
            (.4, .4, True, 5., "false_alarm", ("restore_channel",)),
            (.9, .9, True, 5., "physical_fault", ()),
            (None, .4, True, 5., "physical_fault", ()),
            (.9, .4, True, 0., "physical_fault", ()),
            (.9, None, False, 5., "unavailable", ("hold",)),
        )
        for suspect, independent, available, sample_time, expected, actions in cases:
            with self.subTest(suspect=suspect, independent=independent, sample_time=sample_time):
                defender = RuleDefender(config)
                defender.screen.physics.packs["P1"] = Pack(
                    flights=1, phase="ready", landing=Landing(1, 0., 5., 20., .8, .4, .4, .4, 22., ambient=20.))
                defender.channel_readings["P1", "fc_soc"] = (1, sample_time, suspect, None)
                finding = Finding("fc_soc", "P1", ("fc_energy",), landing=1)
                defender.pending["P1"] = Verification(finding, 5.)
                delivery = Delivery.station_message("independent_measurement", 7., {
                    "pack": "P1", "landing": 1, "request": 1, "available": available,
                    "soc": independent, "pack_C": 20. if available else None})
                self.assertEqual(tuple(action.kind for action in defender.on_delivery(delivery)), actions)
                self.assertEqual(defender.verifications[-1]["case"], expected)

    def test_calibrated_temperature_propagates_to_read_time(self):
        from math import exp

        landing = Landing(1, 0., 10., 40., .8, .4, .4, .4, 10., ambient=20.)
        raw = (1, 10., .4, 30.)
        temperature = 20. + 10. * exp(-1)
        reading = {"soc": .4, "pack_C": temperature}
        sample = residual_sample(landing, "ready", raw, 20., 20., reading, "rest_sample", True,
                                 {"rest_energy": .67, "thermal": 5.})
        self.assertEqual(sample["context"], ("15", "ready", "moderate"))
        self.assertEqual(sample["suspect_soc"], .4)
        self.assertAlmostEqual(sample["suspect_temperature"], temperature)
        self.assertAlmostEqual(sample["channel_score"], 0.)

    def test_d5_cutoff_uses_strict_exceedance_and_age_specific_fallback(self):
        samples = [{"context": ("5", "ready", "cold" if score < 98 else "moderate"),
                    "channel_metric": "fc", "channel_score": score, "prediction_score": None}
                   for score in range(99)]
        cells = fit_cutoffs(samples)
        at_cutoff = test_residual(cells, "fc", ("5", "ready", "cold"), 98)
        self.assertEqual(at_cutoff, {"score": 98, "match": True, "samples": 99, "cutoff": 98,
                                     "stratum": "fc/5/ready/*"})
        self.assertFalse(test_residual(cells, "fc", ("5", "resting", "cold"), 99)["match"])
        self.assertIsNone(test_residual(cells, "fc", ("15", "ready", "cold"), 99)["match"])

    def test_null_parity_remains_23_of_23(self):
        from e2e3_design import OUT, read

        outcome = parity(self.station, read(OUT / "e2e3_dry.json"))
        self.assertEqual(outcome["full_b2_rows_matched"], 23)
        self.assertEqual(outcome["frozen_dry_rows_matched"], 1)


if __name__ == "__main__":
    import os

    sys.path.insert(0, os.environ["PYTHONPATH"])
    unittest.main()
