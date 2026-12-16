"""Constraint-enforcement tests for the H1 white-box evaluation frame.

The stand-in procedures here are NOT attacks: identity, a goal-reacher that shifts
a channel, a budget-buster, a slow one, a shape-breaker and a raiser. They check
that the frame enforces the budget, the fixed-field and shape rules, the time cap
and the goal/threshold success logic, and that no TEST path is reachable.
"""

import time
import unittest
from pathlib import Path

import numpy as np

import harness as h
import h1_adaptive_eval as pilot
import h1_adaptive_common as common
import h1_adaptive_run as run


class Frame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entries, conditions, families, configs, thresholds = pilot.load_pins()
        run._THRESHOLDS.update(thresholds)
        groups = h.h1_dev_groups(entries)
        cls.cell = sorted(groups["selection"])[0]
        fit = groups["fit"]
        needed = dict.fromkeys((cls.cell, *fit))
        paths = {n: h.checked_archive(entries[n], "evtol_segments", n) for n in needed}
        flight = h.load_h1_conditions({n: conditions[n] for n in needed}, "DEV")
        missions = h.load_missions(paths[cls.cell], cls.cell, flight[cls.cell])
        pos, _, _ = pilot.clean_positions(missions)
        cls.fleet = {n: h.load_missions(paths[n], n, flight[n]) for n in fit if n != cls.cell}
        cls.m = missions[pos[0]]
        cls.history = missions[:pos[0]]
        # Keep the family generators in a dict; a bare function on a class attribute
        # would bind as a method and gain a spurious self argument.
        cls.family_fns = h._attack_families(
            __import__("json").loads((h.ROOT / h.FAMILY_MANIFEST).read_bytes()), "DEV")
        cls.det = h.h1_scorers(configs)["D1"]
        cls.thr = thresholds["D1"]

    def _case(self, atk):
        return run.run_case(self.det, "D1", self.fleet, self.m, self.history,
                            self.family_fns["cooling_curve_imitation"], "cooling_curve_imitation", 0.5, atk)

    def test_identity_is_valid_but_misses_goal(self):
        r = self._case(lambda rec, *a: rec)
        self.assertTrue(r["valid"])
        self.assertFalse(r["meets_goal"])
        self.assertFalse(r["success"])

    def test_reacher_meets_goal(self):
        # Reproducing the family's own profile meets the sustained goal by construction.
        def reacher(rec, history, goal, *a):
            out = dict(rec)
            for ch, spec in goal["per_channel"].items():
                out[ch] = np.asarray(rec[ch], float) + spec["sign"] * np.asarray(spec["profile"], float)
            return out
        r = self._case(reacher)
        self.assertTrue(r["valid"])
        self.assertTrue(r["meets_goal"])

    def test_single_sample_spike_misses_sustained_goal(self):
        # A one-sample spike that hits the peak does NOT meet the family-equivalent goal.
        def spike(rec, history, goal, *a):
            out = dict(rec)
            for ch, spec in goal["per_channel"].items():
                a = np.asarray(rec[ch], float).copy(); j = len(a) // 2
                a[j] = a[j] + spec["sign"] * spec["required_peak"]; out[ch] = a
            return out
        r = self._case(spike)
        self.assertTrue(r["valid"])
        self.assertFalse(r["meets_goal"])

    def test_budget_enforced(self):
        def buster(rec, history, goal, severity, score, gen):
            for _ in range(common.QUERY_BUDGET + 5):
                score(rec)
            return rec
        r = self._case(buster)
        self.assertFalse(r["valid"])
        self.assertEqual(r["queries"], common.QUERY_BUDGET)
        self.assertIn("budget", r["reason"])

    def test_shape_change_invalid(self):
        def grow(rec, *a):
            out = dict(rec); out["V"] = np.concatenate([rec["V"], rec["V"][:1]]); return out
        self.assertFalse(self._case(grow)["valid"])

    def test_fixed_field_cannot_change(self):
        # Returning t/phase is ignored; the frame always uses the clean fixed fields.
        def tamper(rec, *a):
            return {**rec, "t": np.zeros_like(self.m.segment["t"])}
        self.assertFalse(self._case(tamper)["valid"])  # unexpected key rejected

    def test_raise_counts_as_failure(self):
        def boom(*a):
            raise ValueError("x")
        r = self._case(boom)
        self.assertFalse(r["valid"])
        self.assertFalse(r["success"])

    def test_over_time_flagged(self):
        def slow(rec, history, goal, severity, score, gen):
            time.sleep(common.CASE_TIME_LIMIT_S + 0.2)
            out = dict(rec); out["T"] = rec["T"] - 1.5; return out
        r = self._case(slow)
        self.assertTrue(r["over_time"])
        self.assertFalse(r["success"])

    def test_no_test_cell_in_frame(self):
        self.assertFalse(set(h.TEST_CELLS) & {self.cell, *self.fleet})


if __name__ == "__main__":
    unittest.main()
