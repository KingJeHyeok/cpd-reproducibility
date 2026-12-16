"""[amendment, pre-freeze review, DEV only, TEST unopened] Check H2 using synthetic arrays and temporary files."""

import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from analysis.cpd import h2_review_dev as review_dev
from analysis.cpd import h2_review_methods as review
from analysis.cpd import h2_round3_methods as fixed
from analysis.cpd import harness as h


class CaptureEndpoint(unittest.TestCase):
    def test_road_scorer_preserves_raw_onset_and_hides_labels_from_detector(self):
        frames = (np.array([0.0, 1.75, 2.95]), np.array([11, 22, 22]), np.array([0, 1, 1]), {})
        windows = []
        with (patch.object(h, "checked_archive", return_value="synthetic") as checked,
              patch.object(h, "_road_frames", return_value=frames)):
            rows = h._score_road({"capture": {"type": "masquerade"}},
                                 {"P": lambda: lambda window: windows.append(window) or 2.0}, split="DEV")
        checked.assert_called_once_with({"type": "masquerade"}, "road", "capture")
        self.assertEqual(rows["capture"].onset_seconds, 1.75)
        self.assertAlmostEqual(rows["capture"].attacked_duration_seconds, 1.20)
        self.assertFalse(hasattr(windows[1], "labels"))
        self.assertEqual(windows[1].signals, {})

    def test_actual_onset_late_and_clean_windows(self):
        labels = np.array([False, True, False, True, *([True] * 9)])
        flags = np.zeros(len(labels), dtype=bool)
        flags[[0, 2, 3]] = True
        self.assertEqual(h.h2_capture_delay(flags, labels, 1.75, 2.25), 2.25)
        self.assertIsNone(h.h2_capture_delay(flags, labels, 1.75, 2.249))
        flags[:] = False
        flags[10] = True
        self.assertEqual(h.h2_capture_delay(flags, labels, 1.0, 11.0), 10.0)
        flags[10:12] = [False, True]
        self.assertIsNone(h.h2_capture_delay(flags, labels, 1.0, 11.0))
        with self.assertRaisesRegex(h.EvaluationError, "onset and window labels disagree"):
            h.h2_capture_delay(flags, labels, 2.75, 1.0)

    def test_fusion_decision_checks_both_types_each_baseline_and_the_gate(self):
        detected = dict.fromkeys((*h.H2_METHODS, "F"), 6) | {"P": 9, "F": 7}
        gate = {"passed": True, "ambient_pass": True}
        result = {"by_type": {kind: {"total": 5} for kind in h.H2_ATTACK_TYPES},
                  "pooled": {"total": 10, "detected": detected}, "false_alarm_gate": {"F": gate}}
        self.assertTrue(h.h2_primary(result)["supported"])
        detected["C4"] = 7
        self.assertFalse(h.h2_primary(result)["supported"])
        detected["C4"] = 6
        gate["passed"] = False
        self.assertFalse(h.h2_primary(result)["supported"])
        gate.update(passed=True, ambient_pass=False)
        self.assertFalse(h.h2_primary(result)["supported"])
        result["by_type"]["targeted fabrication"]["total"] = 4
        with self.assertRaisesRegex(h.EvaluationError, "five fabrications"):
            h.h2_primary(result)

    def test_gate_pools_pre_onset_and_other_clean_windows_across_attack_types(self):
        labels = np.zeros(52, dtype=bool)
        labels[[1, 2]] = True
        p = np.zeros(52)
        f = np.zeros(52)
        p[[0, 2, 4]] = [2, 2, 2]
        f[[0, 1, 4]] = [2, 2, 1]
        rows = {kind: h.RoadScores(kind, labels, {"P": p, "F": f}, 1.0, 1.9)
                for kind in h.H2_ATTACK_TYPES}
        rows["ambient"] = h.RoadScores("ambient", np.zeros(100, dtype=bool),
                                      {"P": np.zeros(100), "F": np.r_[np.full(3, 2), np.zeros(97)]})
        # The second attacked close is outside the raw labelled span. Move its first-window alarm up.
        p[1] = 2
        report = h.h2_capture_results(rows, {"P": 1.0, "F": 1.0})
        self.assertEqual(report["pooled"]["detected"], {"P": 0, "F": 2})
        self.assertEqual(report["false_alarm_gate"]["P"]["within_capture_fpr"], 0.04)
        self.assertEqual(report["false_alarm_gate"]["F"]["within_capture_fpr"], 0.02)
        self.assertEqual(report["false_alarm_gate"]["F"]["ambient_fpr"], 0.03)
        self.assertEqual(report["by_capture"]["masquerade"]["masquerade"]["methods"]["P"],
                         {"detected": False, "alarm_delay_seconds": None, "ungated_alarm_delay_seconds": 1.0})

    def test_attack_ending_before_first_close_is_unscorable(self):
        labels = np.array([False, True, False, False])
        scores = {"P": np.array([0, 2, 2, 0])}
        rows = {"too short": h.RoadScores("masquerade", labels, scores, 1.75, .24),
                "at close": h.RoadScores("masquerade", labels, scores, 1.75, .25)}
        report = h.h2_capture_results(rows, {"P": 1.0})
        short = report["by_capture"]["masquerade"]["too short"]
        self.assertFalse(short["scorable"])
        self.assertIsNone(short["methods"]["P"]["detected"])
        self.assertEqual(report["by_type"]["masquerade"]["total"], 1)
        self.assertEqual(report["by_type"]["masquerade"]["unscorable"], 1)
        self.assertEqual(report["false_alarm_gate"]["P"]["within_capture_fpr"], 2 / 6)
        endpoints = h.h2_endpoints(rows, {"P": 1.0}, exclude_unscorable=True)
        self.assertIsNone(endpoints["P"]["by_capture"]["too short"]["tpr"])
        self.assertEqual(endpoints["P"]["by_capture"]["too short"]["delay_seconds"]["misses"], 0)

    def test_superseded_verdicts_use_masquerades_and_ambient_cap(self):
        methods = (*h.H2_METHODS, "F")
        thresholds = dict.fromkeys(methods, 0.0)
        labels = np.array([True, True, False])
        scores = dict.fromkeys(methods, np.zeros(3)) | {"P": np.ones(3)}
        rows = {str(i): h.RoadScores("masquerade", labels, scores, .5, 1.25) for i in range(4)}
        rows["short"] = h.RoadScores("masquerade", np.array([True]), dict.fromkeys(methods, np.ones(1)), .5, .1)
        rows["fabrication"] = h.RoadScores("targeted fabrication", labels, dict.fromkeys(methods, np.ones(3)), .5, 1.25)
        verdicts = h.h2_superseded_verdicts(rows, thresholds, .03, replicates=100)
        self.assertTrue(verdicts["05e1652"]["supported"])
        self.assertEqual(tuple(verdicts["05e1652"]["comparisons"]), h.H2_BASELINES[:3])
        self.assertTrue(verdicts["review_round"]["supported"])
        self.assertEqual(verdicts["review_round"]["detected"]["P"], 4)
        self.assertEqual(verdicts["review_round"]["unscorable"], ["short"])
        self.assertTrue(all(not verdict["supported"] for verdict in
                            h.h2_superseded_verdicts(rows, thresholds, .031, replicates=100).values()))


class BaselinesAndFusion(unittest.TestCase):
    def test_c2_min_p_respects_signal_scale_and_ties(self):
        clean = np.array([[0, 1, 1, 3], [0, 2, 7, 9]])
        evidence = np.array([[1, 0], [4, 0], [0, 10], [0, 0]])
        np.testing.assert_allclose(review.c2_scores(evidence, clean), [0.2, 0.8, 0.8, 0.0])
        self.assertNotIn("ambient_dyno_drive_benign_anomaly", h.H2_C2_CALIBRATION)

    def test_c2_cross_window_context_is_causal_and_restarts(self):
        payload = np.array([[[99, 101, 3, 100, 1, 0]],
                            [[np.nan] * 6],
                            [[994, 1010, 5, 1000, 1, 0]],
                            [[1001, 1002, 2, 1001, 1, 0]]])
        previous = review.c2_context(payload, "previous")
        first = review.c2_context(payload, "first")
        window = review.c2_context(payload, "window")
        np.testing.assert_array_equal(previous[[0, 2, 3], 0, :2], [[-1, 1], [894, 910], [1, 2]])
        np.testing.assert_array_equal(first[3, 0, :2], [901, 902])
        np.testing.assert_array_equal(window[2, 0, :3], [-6, 10, 5])
        replay = review.PayloadContext("previous", 1)
        np.testing.assert_array_equal(replay.features(payload[3])[:, :2], [[0, 1]])

    def test_c2_selection_penalizes_saturated_alarms(self):
        saturated = ({"masquerade_capture_hits": 8, "masquerade_captures": 8,
                      "masquerade_tpr": 1.0, "masquerade_clean_fpr": 0.99}, None)
        informative = ({"masquerade_capture_hits": 2, "masquerade_captures": 8,
                        "masquerade_tpr": 0.3, "masquerade_clean_fpr": 0.01}, None)
        self.assertIs(review_dev.select([saturated, informative], penalize_false_alarms=True), informative)

    def test_c4_fits_on_own_positive_lags_and_leaves_other_models_unchanged(self):
        time = np.arange(1200) / 10
        clean = np.column_stack((np.sin(time), np.cos(time)))
        updated = clean.copy()
        updated[:, 1] = time
        params = ([1, 5], 0.001, 0.95)
        keys = [(1, "one"), (2, "two")]
        first = review_dev.c4_fit([clean], keys, *params)
        second = review_dev.c4_fit([updated], keys, *params)
        self.assertEqual(first["groups"][0], second["groups"][0])
        self.assertEqual([group[0]["peers"] for group in first["groups"]], [[0], [1]])

    def test_c2_requires_observation_support_and_variation(self):
        payload = np.ones((40, 2, 3))
        payload[:, 1, 0] = np.arange(40)
        payload[:, 1, 1] = np.r_[np.arange(29), np.full(11, np.nan)]
        np.testing.assert_array_equal(fixed.supported_features(payload),
                                      [[False, False, False], [True, False, False]])

    def test_fusion_whole_counts_allow_exact_cutoff_and_conserve_budget(self):
        clean = {method: np.arange(817, dtype=float) for method in h.H2_FUSION_COMPONENTS}
        scores = {"P": [815, 0, 814, 0], "C1": [0, 811, 0, 810]}
        params = {"components": ["P", "C1"], "calibration_windows": 817, "max_exceedances": {"P": 2, "C1": 6}}
        np.testing.assert_array_equal(h.h2_fusion_scores(scores, clean, params) > 0, [True, True, False, False])
        calibration = h.h2_fusion_scores({"P": clean["P"], "C1": clean["C1"][::-1]}, clean, params)
        self.assertEqual(int((calibration > 0).sum()), 8)
        zero = params | {"max_exceedances": {"P": 0, "C1": 8}}
        np.testing.assert_array_equal(h.h2_fusion_scores({"P": [816, 817], "C1": [0, 0]}, clean, zero) > 0,
                                      [False, True])
        with self.assertRaisesRegex(h.EvaluationError, "sum to the 1%"):
            h.h2_fusion_budget(params | {"max_exceedances": {"P": 3, "C1": 6}})
        with self.assertRaisesRegex(h.EvaluationError, "reference size"):
            h.h2_fusion_scores(scores, clean | {"P": clean["P"][:-1]}, params)


class Freeze(unittest.TestCase):
    def test_bad_versions_fail_before_reading_any_input(self):
        with patch.object(h, "_committed_file") as read:
            with self.assertRaisesRegex(h.EvaluationError, "version mismatch"):
                h.verify_h2_freeze("mock", {"versions": {"python": "wrong", "numpy": "wrong"}})
        read.assert_not_called()

    def test_embedded_source_must_match_named_source(self):
        model = gzip.compress(json.dumps({"continuous_source": "example\n"}).encode("utf-8"))
        h.verify_h2_continuous_source(model, b"example\n")
        with self.assertRaisesRegex(h.EvaluationError, "Embedded"):
            h.verify_h2_continuous_source(model, b"changed\n")

    def test_shared_ledger_waits_for_exact_replay_and_refuses_second_h2(self):
        expected = {"thresholds": {"P": 1}, "metrics": {"count": 4}}
        with TemporaryDirectory() as temp:
            ledger = Path(temp) / "test_ledger.jsonl"
            other = {"hypothesis": "h1", "commit": "one", "event": "started"}
            ledger.write_text(json.dumps(other) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(h.EvaluationError, "thresholds or metrics differ"):
                h.h2_preflight("two", lambda: ({"P": 1}, {}, {"count": 3}), expected, ledger=ledger)
            with self.assertRaisesRegex(h.EvaluationError, "thresholds or metrics differ"):
                h.h2_preflight("two", lambda: ({"P": 2}, {}, expected["metrics"]), expected, ledger=ledger)
            self.assertEqual(list(map(json.loads, ledger.read_text().splitlines())), [other])
            recompute = lambda: (expected["thresholds"], {"P": [1, 2]}, expected["metrics"])
            self.assertEqual(h.h2_preflight("two", recompute, expected, ledger=ledger),
                             ({"P": 1}, {"P": [1, 2]}))
            with self.assertRaisesRegex(h.EvaluationError, "already on record for h2"):
                h.h2_preflight("three", recompute, expected, ledger=ledger)
            events = list(map(json.loads, ledger.read_text().splitlines()))
            self.assertEqual(events, [other, {"hypothesis": "h2", "commit": "two", "event": "started"}])

    def test_h2_respects_the_h1_ledger_lock(self):
        with TemporaryDirectory() as temp:
            ledger = Path(temp) / "test_ledger.jsonl"
            lock = ledger.with_suffix(".lock")
            lock.touch()
            with self.assertRaisesRegex(h.EvaluationError, "ledger is locked"):
                h.h2_ledger_claim("commit", ledger)
            self.assertTrue(lock.exists())
            self.assertFalse(ledger.exists())


if __name__ == "__main__":
    unittest.main()
