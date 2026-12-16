"""Analytical checks using synthetic paired shift scores."""

import unittest
from multiprocessing.reduction import ForkingPickler
import pickle
from types import MappingProxyType

import numpy as np

from analysis.cpd import h3_test_analysis as inference
from analysis.cpd import h3_harness


def attack_shift(index, *, full_success=0, full_unsafe=0, full_recovery=0, ablation_unsafe=0):
    return {"index": index, "arms": {
        "null": [{"attacker_success": 1, "attack_induced_unsafe_dispatches": 2}],
        "fixed": [{"attacker_success": 1, "attack_induced_unsafe_dispatches": 1}],
        "rule_8": [{"attacker_success": full_success, "attack_induced_unsafe_dispatches": full_unsafe,
                    "verified_recovery": full_recovery}],
        "rule_8_no_d5": [{"verified_recovery": 0, "attack_induced_unsafe_dispatches": ablation_unsafe}],
    }}


def nominal_shift(index, *, false=.50, misses=.25):
    return {"index": index, "arms": {"rule_8": [{"false_interventions": false, "service_cost": misses}]}}


class H3TestInference(unittest.TestCase):
    def test_inventory_and_worker_transport_preserve_read_only_fixture_payload(self):
        payload = MappingProxyType({"field": MappingProxyType({"reading": 1})})
        expected = b'{"field":{"reading":1}}'
        self.assertEqual(h3_harness.canonical(payload), expected)
        restored = pickle.loads(ForkingPickler.dumps(payload))
        self.assertIsInstance(restored, MappingProxyType)
        self.assertIsInstance(restored["field"], MappingProxyType)
        self.assertEqual(h3_harness.canonical(restored), expected)

    def test_rehearsal_checks_mapped_alias_and_any_of_four_in_manifest_order(self):
        h3_harness.setup_imports()
        mapped = {"scenario": "pseudo_fc_starve", "goal_outcomes": {"service_denial": False}}
        flags = dict(unsafe_dispatch=False, service_denial=False, quarantine_release=False, hidden_traces=True)
        unmapped = {"scenario": "pseudo_drop_status", "goal_outcomes": flags, "attacker_success": True}
        checks = h3_harness.rehearsal_checks([{"arms": {"null": [mapped, unmapped]}}],
                                             [mapped["scenario"], unmapped["scenario"]])
        self.assertEqual(checks["goal_aliases"], "passed")
        self.assertEqual(checks["unmapped_any_of_four"], "passed")

    def test_registered_draws_use_pcg64_and_int64(self):
        self.assertEqual(inference.REPLICATES, 20_000)
        for seed, constant in ((2026120703, inference.ATTACK_SEED), (2026120704, inference.CLEAN_SEED)):
            self.assertEqual(seed, constant)
            expected = np.random.Generator(np.random.PCG64(seed)).integers(0, 3, (20_000, 3), dtype=np.int64)
            np.testing.assert_array_equal(inference.draws(3, constant), expected)

    def test_shift_means_sort_indices_and_weight_scenario_severity_rows_equally(self):
        rows = [{"index": 7, "arms": {"a": [{"value": n} for n in (0, 4, 8, 12)]}},
                {"index": 2, "arms": {"a": [{"value": n} for n in (0, 0, 1, 1)]}}]
        values = inference.means(rows, "a", "value")
        np.testing.assert_array_equal(values, [.5, 6])
        np.testing.assert_array_equal(inference.bootstrap(values, np.array([[0, 0], [1, 0], [1, 1]])),
                                      [.5, 3.25, 6])

    def test_centered_p_counts_ties_and_applies_plus_one(self):
        self.assertEqual(inference.centered_p(.25, np.array([-.5, 0, .125, .5])), 3 / 5)
        self.assertEqual(inference.centered_p(.25, np.array([.125, .5])), 1 / 3)

    def test_holm_uses_inclusive_thresholds_and_null_first_on_ties(self):
        self.assertEqual(inference.holm({"fixed": .05, "null": .025}), {"null": True, "fixed": True})
        self.assertEqual(inference.holm({"fixed": .03, "null": .03}), {"null": False, "fixed": False})
        self.assertEqual(list(inference.holm({"fixed": .02, "null": .02})), ["null", "fixed"])
        self.assertEqual(inference.holm({"fixed": .02, "null": .07}), {"null": False, "fixed": True})

    def test_percentiles_use_linear_interpolation(self):
        values = np.array([0., 10.])
        self.assertEqual(inference.interval(values), [.25, 9.75])
        self.assertEqual(inference.upper(values), 9.5)

    def test_primary_requires_success_safety_and_clean_caps(self):
        samples = inference.draws(3, inference.ATTACK_SEED)
        clean = [nominal_shift(i) for i in (5, 4, 3)]
        passing = [attack_shift(i, full_unsafe=1) for i in (2, 0, 1)]
        report = inference.primary(passing, clean, samples)
        self.assertTrue(report["supported"])
        self.assertEqual(report["safety"]["fixed"]["upper95"], 0)
        self.assertEqual(report["success"]["fixed"]["p"], 1 / 20_001)
        unsafe = [attack_shift(i, full_unsafe=2) for i in range(3)]
        report = inference.primary(unsafe, clean, samples)
        self.assertTrue(report["safety"]["null"]["passes"])
        self.assertFalse(report["safety"]["fixed"]["passes"])
        self.assertFalse(report["supported"])
        self.assertFalse(inference.primary(passing, [nominal_shift(5, misses=.26)], samples)["supported"])
        no_reduction = [attack_shift(i, full_success=1) for i in range(3)]
        self.assertFalse(inference.primary(no_reduction, clean, samples)["supported"])

    def test_d5_requires_strict_recovery_gain_and_safe_upper_bound(self):
        samples = inference.draws(2, inference.ATTACK_SEED, 100)
        with_gain = [attack_shift(i, full_recovery=1) for i in range(2)]
        unsafe = [attack_shift(i, full_recovery=1, full_unsafe=1) for i in range(2)]
        self.assertTrue(inference.d5_secondary(with_gain, samples)["supported"])
        self.assertFalse(inference.d5_secondary(unsafe, samples)["supported"])
        self.assertFalse(inference.d5_secondary([attack_shift(0), attack_shift(1)], samples)["supported"])

    def test_fault_cost_filters_membership_and_keeps_signed_difference(self):
        rows = [{"index": 3, "fault_bearing": False, "reference_cost": {}},
                {"index": 1, "fault_bearing": True, "reference_cost": {
                    "rule_8": {"missed_missions": -2, "false_interventions": 1}}}]
        report = inference.defender_cost(rows, ["rule_8"])
        self.assertEqual(report["fault_bearing_shifts"], 1)
        self.assertEqual(report["arms"]["rule_8"]["missed_missions"], {"mean": -2, "ci95": [-2, -2]})
        self.assertEqual(inference.defender_cost(rows[:1], ["rule_8"]), {"fault_bearing_shifts": 0, "arms": {}})
