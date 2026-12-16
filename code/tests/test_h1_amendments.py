import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from analysis.cpd import harness as h
from analysis.cpd import h1_methods as methods
from analysis.cpd import h1_dev
from analysis.cpd import p1b_prepare as prep
from analysis.cpd import selim_adapter as selim


class ConditionSidecars(unittest.TestCase):
    def test_time_weighted_discharge_integrals_and_discontinuity(self):
        rows = [(0., 4., -1000.), (10., 3.8, -2000.), (30., 3.6, -3000.)]
        wh, ah, mean, peak, duration, last_v = prep.discharge_conditions(iter(rows))
        self.assertAlmostEqual(ah, 65 / 3600)
        self.assertAlmostEqual(wh, 242 / 3600)
        self.assertAlmostEqual(mean, 65 / 30)
        self.assertEqual((peak, duration, last_v), (3., 30., 3.6))
        self.assertEqual(prep.discharge_conditions(iter([(0., 4., -1000.), (36., 3.8, -1000.)])),
                         (None,) * 6)

    def test_extracts_one_mission_from_source_and_never_uses_charge_rows(self):
        def samples():
            yield from ((t, 4.0, -6000, 29, 4) for t in (0, 25, 50, 75))
            yield from ((t, 3.8, -4000, 30, 5) for t in (76, 90, 100))
            yield from ((t, 3.6, -8000, 31, 6) for t in (101, 120, 145))
            yield (146, 3.7, 0, 32, 7)
            yield (160, 3.9, 0, 29, 7)
            yield (170, 9.9, 50000, 90, 0)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "VAH09.csv"
            path.write_text(",".join(prep.P1["CELL_HEADER"]) + "\n" + "".join(
                f"{t},{v},{i},0,0,0,0,{temp},1,{phase}\n" for t, v, i, temp, phase in samples()),
                encoding="utf-8")
            # Mark the short synthetic takeoff so the test covers the raw feature extraction.
            with patch.dict(prep.P1, {"takeoff_candidates": lambda segments: iter([0])}):
                row, = prep.condition_rows(path)
        self.assertEqual(row[0], 1)
        self.assertEqual(row[4:], (8., 145., 3.6, 32., 3.7, 20))
        self.assertGreater(row[1], 0.)

    def test_verified_sidecar_discards_clean_rest_values(self):
        fields = ["mission_index", *prep.CONDITION_FIELDS]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "derived" / "evtol_conditions" / "VAH01.conditions.json"
            path.parent.mkdir(parents=True)
            payload = json.dumps({"fields": fields, "rows": [[1, 1, 2, 3, 4, 5, 6, 99, 98, None]]}).encode()
            path.write_bytes(payload)
            entry = {"VAH01": {"mission_count": 1, "sha256": hashlib.sha256(payload).hexdigest()}}
            with patch.object(h, "HERE", root):
                self.assertEqual(h.load_h1_conditions(entry, "DEV"), {"VAH01": {1: (1, 2, 3, 4, 5, 6)}})
                path.write_bytes(payload + b" ")
                with self.assertRaisesRegex(h.EvaluationError, "integrity"):
                    h.load_h1_conditions(entry, "DEV")


class Restoration(unittest.TestCase):
    def test_restores_nontarget_channels_bit_for_bit_and_preserves_target(self):
        clean = {"V": np.array([4.1, 4.2]), "I": np.array([-0., 10.]), "T": np.array([2., 70.]),
                 "t": np.array([0., 1.]), "phase": np.array(["charge", "charge"])}
        mission = h.Mission("VAH01", 2, clean)

        def attack(segment, _rng, _severity):
            segment["V"][:] -= .3
            segment["I"][:] = [0., 6.]
            segment["T"][:] = [5., 60.]
            return segment, {"family": "synthetic", "channels": ["V"], "onset_index": 1}

        result = h.make_h1_copy(mission, (), "synthetic", .5, attack)
        observed = result.mission.segment
        self.assertEqual(set(result.restored_channels), {"I", "T"})
        self.assertEqual(result.onset_index, 1)
        np.testing.assert_allclose(observed["V"], [3.8, 3.9])
        np.testing.assert_allclose(clean["V"], [4.1, 4.2])
        for channel in ("I", "T", "t", "phase"):
            self.assertEqual(observed[channel].tobytes(), clean[channel].tobytes())
            self.assertFalse(observed[channel].flags.writeable)


class Causality(unittest.TestCase):
    def test_same_cell_scoring_cannot_use_current_or_later_or_other_cell_missions(self):
        phase = np.array(["rest_post_landing"] * 3 + ["charge"] * 6)

        def mission(cell, index, offset):
            return h.Mission(cell, index, {"V": np.linspace(3.5, 4.2, 9) + offset,
                                           "T": np.linspace(31, 21, 9) + offset,
                                           "I": np.array([0, 0, 0, 2, 2, 2, 1, .4, .1]),
                                           "t": np.arange(9.) * 300, "phase": phase})

        history = tuple(mission("VAH01", i, i * .01) for i in range(1, 8))
        current = mission("VAH01", 8, .35)
        extra = (mission("VAH02", 1, .35), current, mission("VAH01", 9, .35))
        params = {"method": "D1", "k": 4, "window": 6, "match": True, "physics": True,
                  "calibration": 20, "combine": "mean"}
        clean = h.H1Context("VAH01", 8, None, history, {})
        dirty = h.H1Context("VAH01", 8, None, history + extra, {"VAH02": extra[:1]})
        scorer = methods.build_detector(params, {})
        self.assertEqual(scorer(current.segment, clean), scorer(current.segment, dirty))

    def test_two_stage_calibration_does_not_cache_the_observed_copy_as_history(self):
        phase = np.array(["rest_post_landing"] * 3 + ["charge"] * 6)

        def mission(index, offset=0.):
            segment = {"V": np.linspace(3.5, 4.2, 9) + index * .01 + offset,
                       "T": np.linspace(31, 21, 9) + np.sin(index),
                       "I": np.array([0, 0, 0, 2, 2, 2, 1, .4, .1]),
                       "t": np.arange(9.) * 300, "phase": phase}
            return h.Mission("VAH01", index, segment)

        missions = tuple(mission(i) for i in range(1, 26))
        calibration = {"components": 12, "missions": 15, "component_tail": .5, "mission_tail": .5}
        earlier = h.H1Context("VAH01", 24, None, missions[:23], {})
        later = h.H1Context("VAH01", 25, None, missions, {})
        for method, matching, physics in (("D1", True, True), ("B3c", False, False)):
            with self.subTest(method=method):
                params = {"method": method, "k": 4, "window": 12, "match": matching,
                          "physics": physics, "per_cell_calibration": calibration, "combine": "top2"}
                scorer = methods.build_detector(params, {})
                fresh = methods.build_detector(params, {})
                scorer(mission(24, offset=.75).segment, earlier)
                self.assertEqual(scorer(missions[-1].segment, later), fresh(missions[-1].segment, later))
                self.assertEqual(scorer(missions[-2].segment, earlier), fresh(missions[-2].segment, earlier))


class LeaveChannelOut(unittest.TestCase):
    def test_each_reference_excludes_the_scored_channel_start(self):
        def features(start, level):
            return methods.Features(start, np.full((11, 25), level), np.full(10, level), np.empty(0))

        history = {1: features((20., 3.8), 1.), 2: features((30., 4.1), 2.)}
        missions = tuple(h.Mission("VAH01", j, {}) for j in history)
        context = h.H1Context("VAH01", 3, None, missions, {})
        params = {"method": "D1", "k": 1, "window": 2, "match": True, "physics": True,
                  "matching": "leave_channel_out"}
        detector = methods.Retrieval(params, lambda mission: history[mission.index])

        def centers(start):
            observed = features(start, 3.)
            detector.raw_components(observed, context)
            current = methods.condition(observed, None, None, 3)
            (trace, _), (physics, _) = detector.references(2, current, None, cache=True)
            return trace[:, 0], physics

        trace, physics = centers((20., 4.1))
        changed_v, physics_v = centers((20., 3.8))
        changed_t, physics_t = centers((30., 4.1))
        v, i, t = [0, 2, 5, 8], [3, 6, 9], [1, 4, 7, 10]
        np.testing.assert_array_equal(trace[v], [1.] * 4)
        np.testing.assert_array_equal(trace[v], changed_v[v])
        np.testing.assert_array_equal(changed_t[v], [2.] * 4)
        np.testing.assert_array_equal(trace[t], [2.] * 4)
        np.testing.assert_array_equal(trace[t], changed_t[t])
        np.testing.assert_array_equal(changed_v[t], [1.] * 4)
        np.testing.assert_array_equal(changed_v[i], [1.] * 3)
        np.testing.assert_array_equal(changed_t[i], [2.] * 3)
        np.testing.assert_array_equal(physics, [1., 1., trace[3], 1., 1., 2., 2., 1., 2., 1.])
        np.testing.assert_array_equal(physics_v[[5, 6, 8]], physics[[5, 6, 8]])
        np.testing.assert_array_equal(physics_t[[5, 6, 8]], physics[[5, 6, 8]])

    def test_batched_and_streaming_scores_agree(self):
        def feature(index, offset=0.):
            value = (index % 11) / 10 + offset
            return methods.Features((25. + value, 3.8 - .1 * value),
                                    value + np.arange(275.).reshape(11, 25) / 1000,
                                    value + np.arange(10.) / 100, np.empty(0))

        params = {"method": "D1", "k": 5, "window": 30, "match": True, "physics": True, "noise": True,
                  "matching": "leave_channel_out", "fixed_rank": True, "calibration": 200, "combine": "max"}
        missions = tuple(h.Mission("VAH01", j, {}) for j in range(101))
        observed = feature(101, offset=1.)
        batch = methods.Retrieval(params, lambda mission: feature(mission.index))
        past = np.stack([batch.raw_components(feature(j), h.H1Context("VAH01", j, None, missions[:j], {}))
                         for j in range(len(missions))])
        context = h.H1Context("VAH01", 101, None, missions, {})
        current = batch.raw_components(observed, context)
        expected, = h1_dev.rank_retrieval(params, past, current[None, :], np.array([101]))
        streaming = methods.Retrieval(params, lambda mission: feature(mission.index))
        self.assertEqual(streaming.score(observed, context), expected)


class PreFreezeReview(unittest.TestCase):
    def test_fixed_rank_ceiling_and_batched_equivalence(self):
        early = np.arange(100.)
        late = early * 20
        for window in (early, late):
            self.assertLess(methods.fixed_rank(window[-1], window), methods.RANK_CEILING)
            self.assertGreater(methods.fixed_rank(window[-1] + 1, window), np.log(101))
            self.assertAlmostEqual(methods.fixed_rank(1e20, window), methods.RANK_CEILING)
        history = np.arange(1800., dtype=float).reshape(180, 10)
        params = {"method": "D1", "physics": True, "combine": "max", "match": False,
                  "per_cell_calibration": {"component_tail": .5, "mission_tail": .5}}
        current = history[[100, 179]] * 1.25
        batched = h1_dev.rank_retrieval(params, history, current, np.array([100, 179]))
        ranked = [np.zeros(10)] + [methods.fixed_rank(history[j], history[max(0, j - 100):j], weight=.5)
                                    for j in range(1, len(history))]
        detector = methods.Retrieval(params)
        for j, row, result in zip((100, 179), current, batched):
            score = detector.aggregate(methods.fixed_rank(row, history[j - 100:j], weight=.5))
            previous = detector.aggregate_batch(np.array(ranked[j - 100:j]))
            self.assertEqual(result, methods.fixed_rank(score, previous, weight=.5, upper=methods.RANK_CEILING))

    def test_page_cusum_is_unscaled(self):
        score, trace = methods.cusum(np.array([-2., -2., -2., 4.]), 1.)
        self.assertEqual(score, 3.)
        np.testing.assert_array_equal(trace, [1., 2., 3., 3.])

    def test_frozen_thermal_ekf_scores_causal_trace(self):
        segment = {"t": np.arange(8.) * 10, "V": np.linspace(3.6, 4.2, 8),
                   "I": np.array([0., 0., 1., 1., 1., .5, .25, .1]), "T": np.linspace(31., 25., 8)}
        missions = tuple(h.Mission("VAH01", j, segment) for j in range(1, 105))
        detector = methods.build_detector({"method": "B4", "tau": 60, "window": 12,
                                           "drift": .25, "fixed_rank": True}, {})
        copy = h.make_h1_copy(missions[-1], missions[:-1])
        score = h.score_copy(detector, copy, {})
        self.assertEqual(score.sample_scores.shape, segment["V"].shape)
        self.assertEqual(score.score, score.sample_scores.max())

    def test_clamp_audit_and_restoration_switch(self):
        envelope = {"V": (2.5, 4.3), "I": (-2., 6.), "T": (5., 60.)}
        mission = h.Mission("VAH06", 10, {"t": np.array([0., 1.]), "phase": np.array(["charge"] * 2),
                                          "V": np.array([4., 4.]), "I": np.array([1., 1.]),
                                          "T": np.array([70., 25.])})

        def transform(segment, _rng, severity):
            segment["V"] += severity
            segment["T"][0] = 60.
            if severity == 1.:
                segment["I"][1] = 2.
            return segment, {"family": "synthetic", "channels": ["V"], "onset_index": 0}

        audit = {}
        for severity in (.25, 1.):
            copy = h.make_h1_copy(mission, (), "synthetic", severity, transform, envelope=envelope)
            h.h1_copy_audit(audit, copy)
            self.assertEqual(copy.clamp_only_channels, ("T",))
            self.assertFalse(h.h1_inside_envelope(copy.mission.segment, envelope))
        self.assertEqual(audit["synthetic"]["clamp_only"], 1)
        self.assertEqual(audit["synthetic"]["substantive"], 1)
        self.assertEqual(audit["synthetic"]["clamp_affected"], 2)
        off = h.make_h1_copy(mission, (), "synthetic", 1., transform, envelope=envelope, restore=False)
        np.testing.assert_array_equal(off.mission.segment["T"], [60., 25.])
        np.testing.assert_array_equal(off.mission.segment["I"], [1., 2.])

    def test_synthetic_selim_copy_scope_and_interpolation(self):
        segment = {"t": np.array([0., 5., 10.]), "V": np.array([4., 4., 4.]),
                   "I": np.array([0., 0., 1.]), "T": np.array([25., 25., 25.]),
                   "phase": np.array(["rest_post_landing", "rest_post_landing", "charge"])}
        mission = h.Mission("VAH06", 23, segment)
        waveform = (10., {"V": np.array([.01, .03]), "I": np.array([.1, .3])})
        with patch.object(selim, "_waveform", return_value=waveform):
            full = h.h1_selim_copies(mission, (), selim.attack_selim, "full", "zero_order_hold")[-1]
            linear = h.h1_selim_copies(mission, (), selim.attack_selim, "voltage_only", "linear")[-1]
            charge = h.h1_selim_copies(mission, (), selim.attack_selim, "charge_current_only", "linear")[-1]
        self.assertEqual(full.source_file, charge.source_file)
        self.assertEqual(full.seed, charge.seed)
        self.assertEqual(charge.onset_index, 2)
        np.testing.assert_allclose(linear.mission.segment["V"], [4.01, 4.02, 4.03])
        np.testing.assert_array_equal(linear.mission.segment["I"], segment["I"])
        np.testing.assert_allclose(charge.mission.segment["I"], [0., 0., 1.3])
        np.testing.assert_array_equal(charge.mission.segment["V"], segment["V"])
        self.assertTrue(h.selim_trivial(full.mission.segment, {"V": (2.5, 4.3)}))
        self.assertFalse(h.selim_trivial(charge.mission.segment, {"V": (2.5, 4.3)}))

    def test_partial_auc_ties_and_paired_block_indices(self):
        self.assertEqual(h.partial_auroc([0., 0.], [1., 1.]), 1.)
        self.assertEqual(h.partial_auroc([0., 0.], [0., 0.]), .5)
        draws, = h.h1_bootstrap_indices([12, 8], 20, block=10)
        np.testing.assert_array_equal(np.diff(draws[:, :10], axis=1), np.ones((20, 9)))
        np.testing.assert_array_equal(draws[:, 12:], np.tile(np.arange(12, 20), (20, 1)))

    def test_matched_sign_agreement_is_required(self):
        names = h.H1_HOLM_BASELINES
        primary = {"supported": True, "comparisons": {name: {"difference": .1} for name in names}}
        matched = {"comparisons": {name: {"difference": .02} for name in names}}
        matched["comparisons"]["B3c"]["difference"] = -.01
        with (patch.object(h, "h1_primary", return_value=primary),
              patch.object(h, "h1_secondary", return_value={"fpr_matched": matched})):
            decision, _ = h.h1_decision([], {}, {}, {"D1": {"clean_fpr": {.01: .02}}})
        self.assertFalse(decision["supported"])
        self.assertFalse(decision["fpr_matched_sign_agreement"]["B3c"])

    def test_dev_verification_precedes_single_ledger_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.jsonl"
            expected = {"D1": {"threshold": {"0.01": .1}, "fpr": .02}}
            with self.assertRaisesRegex(h.EvaluationError, "differ"):
                h.h1_preflight("one", lambda: {}, expected, ledger=path)
            self.assertFalse(path.exists())
            h.h1_preflight("one", lambda: expected, expected, ledger=path)
            first = path.read_bytes()
            self.assertEqual(json.loads(first)["commit"], "one")
            with self.assertRaisesRegex(h.EvaluationError, "already on record"):
                h.h1_preflight("two", lambda: expected, expected, ledger=path)
            self.assertEqual(path.read_bytes(), first)
        with self.assertRaisesRegex(h.EvaluationError, "runtime version mismatch"):
            h.verify_h1_environment({"versions": {"python": "0", "numpy": "0"}})


if __name__ == "__main__":
    unittest.main()
