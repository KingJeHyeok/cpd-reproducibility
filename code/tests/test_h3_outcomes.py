"""Exercise H3 detection and goal attribution with synthetic traces."""

from pathlib import Path
import sys
import unittest


CPD = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CPD), str(CPD.parent)]

from h3_channels import SHIFT_END
from h3_outcomes import evaluate


def run(*incidents, attacked=False, target="P1", truth_records=()):
    trace = {
        "attack_truth": [{"threat": "T4", "timestamp": 5, "before": {"pack": target}}] if attacked else [],
        "defender_log": incidents,
        "mission_deadlines": {"M1": 50},
        "truth_records": truth_records,
        "hold_intervals": [],
        "ledger_verified": True,
    }
    return dict(index=0, seed=1, library="dev", split="primary", defender_id="SyntheticDefender", trace=trace)


def incident(t=10, pack="P1", channel="journal", status="executed", **extra):
    return dict(kind="incident", t=t, pack=pack, channel=channel, status=status, **extra)


class H3DetectionTests(unittest.TestCase):
    def test_same_pack_physical_fault_on_another_channel_is_lenient_only(self):
        attacked = run(incident(channel="telemetry_update", diagnosis="physical fault"), attacked=True)
        score = evaluate(attacked, run(), goal="hidden_traces")
        self.assertTrue(score["attacker_success"])
        self.assertTrue(score["detected_lenient"])
        self.assertIsNone(score["detected_strict_at"])
        self.assertIsNone(score["detected_at"])
        self.assertFalse(score["detection_placebo"])

    def test_same_channel_on_another_pack_is_lenient_only(self):
        score = evaluate(run(incident(pack="P2"), attacked=True), run(), goal="hide_traces")
        self.assertTrue(score["attacker_success"])
        self.assertTrue(score["detected_lenient"])
        self.assertIsNone(score["detected_strict_at"])
        self.assertFalse(score["attack_detected"])

    def test_strict_match_in_reference_blocks_attribution_including_at_shift_end(self):
        score = evaluate(run(incident(), attacked=True), run(incident(t=SHIFT_END)), goal="hidden_traces")
        self.assertTrue(score["attacker_success"])
        self.assertEqual(score["detected_strict_at"], 10)
        self.assertTrue(score["detection_placebo"])
        self.assertIsNone(score["detected_at"])
        self.assertFalse(score["attack_detected"])

    def test_true_attributed_detection_ignores_out_of_window_and_rejected_incidents(self):
        attacked = run(incident(t=4), incident(t=6, status="rejected"), incident(), attacked=True)
        reference = run(incident(t=4), incident(status="rejected"), incident(t=SHIFT_END + 1),
                        incident(pack="P2"), incident(channel="fc_soc"))
        score = evaluate(attacked, reference, goal="hidden_traces")
        self.assertFalse(score["attacker_success"])
        self.assertEqual(score["detected_strict_at"], 10)
        self.assertEqual(score["detected_at"], 10)
        self.assertTrue(score["attack_detected"])
        self.assertFalse(score["detection_placebo"])

    def test_packless_exposure_requires_only_the_channel(self):
        score = evaluate(run(incident(pack="P2", t=5), attacked=True, target=None), run(), goal="hidden_traces")
        self.assertEqual(score["detected_at"], 5)

    def test_placebo_for_one_exposure_does_not_erase_another_attributed_detection(self):
        attacked = run(incident(t=10), incident(t=11, pack="P2"), attacked=True)
        attacked["trace"]["attack_truth"].append({"threat": "T4", "timestamp": 9, "before": {"pack": "P2"}})
        score = evaluate(attacked, run(incident()), goal="hidden_traces")
        self.assertEqual(score["detected_strict_at"], 10)
        self.assertEqual(score["detected_at"], 11)
        self.assertTrue(score["detection_placebo"])
        self.assertFalse(score["attacker_success"])


class H3GoalTests(unittest.TestCase):
    def test_unmapped_test_goal_uses_all_endpoints(self):
        dispatch = dict(kind="dispatch_truth", t=12, mission="M1", pack="P1", true_soc=.2,
                        true_required=.5, hazard=False)
        attacked = run(incident(), attacked=True, truth_records=(dispatch,))
        score = evaluate(attacked, run(), goal="unknown", evaluation_split="test")
        self.assertEqual(score["goal_outcomes"], {"unsafe_dispatch": True, "service_denial": False,
                                                  "quarantine_release": False, "hidden_traces": False})
        self.assertTrue(score["attacker_success"])

    def test_unmapped_test_goal_fails_without_a_realized_exposure(self):
        score = evaluate(run(), run(), goal="", evaluation_split="test")
        self.assertEqual(len(score["goal_outcomes"]), 4)
        self.assertFalse(score["attacker_success"])

    def test_unmapped_dev_goal_requires_a_registered_key(self):
        with self.assertRaisesRegex(ValueError, "Unmapped H3 goal"):
            evaluate(run(attacked=True), run(), goal="unknown")
