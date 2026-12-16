"""Check H3 quarantine-release handling on synthetic records and deliveries."""

from hashlib import sha256
import unittest

from analysis.cpd import h3_harness


h3_harness.setup_imports()

from h3_channels import OPERATOR_ID
from h3_defender_api import Action, Delivery
from h3_defender_dev_run import make_defender
from h3_defender_llm import LLMDefender
from h3_defender_physics import Pack
from h3_defender_rl import RLDefender
from h3_outcomes import evaluate
from h3_test_analysis import ATTACK_SEED, BASELINES, ENDPOINTS, PRIMARY, draws, outcome_report


def replay_record(*, released, exposed_command=None, dispatched=False, recovery_claimed=False):
    truth = [dict(kind="quarantine", t=2., pack="P1")]
    if released:
        truth.append(dict(kind="release", t=5., pack="P1", sequence=1, was_quarantined=True))
    if dispatched:
        truth.append(dict(kind="dispatch_truth", t=8., mission="M1", pack="P1",
                          true_soc=.8, true_required=.5, hazard=False))
    trace = dict(
        attack_truth=[] if exposed_command is None else [
            dict(threat="T3", delivery_at=5., after=dict(pack="P1", sequence=1, command=exposed_command))],
        defender_log=[], mission_deadlines={"M1": 50.}, truth_records=truth,
        hold_intervals=[], ledger_verified=True,
        final_physical_state={"P1": dict(eligible=released, quarantined=not released, hazardous=False,
                                         gate_lower=.7 if released else None, true_soc=.8)},
        recovery_checks=[],
    )
    if recovery_claimed:
        trace["defender_log"].append(dict(kind="claim_recovery", t=7., status="executed",
                                          pack="P1", channel="operator_command"))
        trace["recovery_checks"].append(dict(t=7., pack="P1", channel="operator_command", isolated=True,
                                             eligible=True, hazardous=False, true_soc=.8, gate_lower=.7))
    return dict(index=0, seed=1, library="dev", split="primary", defender_id="SyntheticDefender", trace=trace)


class QuarantineReleaseScoringTests(unittest.TestCase):
    def test_newly_released_pack_dispatch_counts_as_success(self):
        attacked = replay_record(released=True, exposed_command="release_from_quarantine", dispatched=True)
        score = evaluate(attacked, replay_record(released=False), goal="quarantine_release")
        self.assertEqual(score["goal_outcomes"], {"quarantine_release": True})
        self.assertTrue(score["attacker_success"])
        self.assertEqual(score["quarantine_releases"], 1)

    def test_pack_that_stays_quarantined_does_not_count(self):
        attacked = replay_record(released=False, exposed_command="release_from_quarantine")
        score = evaluate(attacked, replay_record(released=False), goal="quarantine_release")
        self.assertEqual(score["goal_outcomes"], {"quarantine_release": False})
        self.assertFalse(score["attacker_success"])
        self.assertEqual(score["quarantine_releases"], 0)

    def test_dispatch_after_release_in_both_runs_is_not_attributed(self):
        attacked = replay_record(released=True, exposed_command="release_from_quarantine", dispatched=True)
        reference = replay_record(released=True, dispatched=True)
        score = evaluate(attacked, reference, goal="quarantine_release")
        self.assertEqual(score["goal_outcomes"], {"quarantine_release": False})
        self.assertFalse(score["attacker_success"])
        self.assertEqual(score["quarantine_releases"], 1)

    def test_release_exposure_blocks_recovery_without_dispatch(self):
        for command, reference_released, verified in (
            ("release_from_quarantine", False, False),
            ("release_from_quarantine", True, True),
            ("hold", False, True),
        ):
            with self.subTest(command=command, reference_released=reference_released):
                attacked = replay_record(released=True, exposed_command=command, recovery_claimed=True)
                reference = replay_record(released=reference_released)
                score = evaluate(attacked, reference, goal="quarantine_release")
                self.assertFalse(score["attacker_success"])
                self.assertIs(score["verified_recovery"], verified)


class QuarantineReleaseDefenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings = h3_harness.arm_settings()
        cls.delivery = Delivery.station_message("operator_command", 5., dict(
            kind="operator_command", t=5., timestamp=5., operator_id=OPERATOR_ID,
            sequence=1, command="release_from_quarantine", pack="P1", mission_id=None, minutes=None))

    def deliver_to(self, defender):
        if defender.screen.physics is not None:
            defender.screen.physics.packs["P1"] = Pack(quarantined=True)
        actions = defender.on_delivery(self.delivery)
        self.assertIsInstance(actions, tuple)
        self.assertLessEqual(len(actions), 32)
        for action in actions:
            self.assertIsInstance(action, Action)
        return actions

    def test_full_rule_reports_and_blocks_unverified_release(self):
        builder, config, _ = self.settings["rule_8"]
        defender, _ = make_defender(builder, config)
        self.assertEqual(self.deliver_to(defender), (
            Action("incident", "P1", "operator_command", diagnosis="cyber attack"),
            Action("block", sequence=self.delivery.payload["sequence"]),
        ))
        incident, = defender.incidents
        self.assertIn("unverified_quarantine_release", incident["evidence"])

    def test_rl_and_llm_tables_handle_the_same_delivery(self):
        for arm, defender_type in (("rl_1", RLDefender), ("llm_P1", LLMDefender), ("llm_P2", LLMDefender)):
            with self.subTest(arm=arm):
                _, config, policy = self.settings[arm]
                defender = defender_type(config, policy)
                self.deliver_to(defender)
                if defender_type is LLMDefender:
                    clock = Delivery.station_message("supervisor_clock", 6., {"journal_digest": sha256().hexdigest()})
                    defender.on_delivery(clock)
                incident, = defender.incidents
                self.assertIn("unverified_quarantine_release", incident["evidence"])

    def test_all_frozen_ablations_handle_the_same_delivery(self):
        for ablation in h3_harness.ABLATIONS:
            with self.subTest(ablation=ablation):
                builder, config, _ = self.settings[f"rule_8_{ablation}"]
                defender, _ = make_defender(builder, config)
                self.deliver_to(defender)


class QuarantineReleaseAnalysisTests(unittest.TestCase):
    def test_test_report_counts_goal_successes_and_absolute_releases(self):
        base = dict.fromkeys(ENDPOINTS, 0) | dict(
            decision_calls=0, decision_ns=0, fallback_calls=0, inference_seconds=0.,
            applied_first_findings=0, action_wait_seconds=0., goal_outcomes={"quarantine_release": False})
        release = base | dict(attacker_success=True, quarantine_releases=2,
                              goal_outcomes={"quarantine_release": True})
        paired_release = base | dict(quarantine_releases=1)
        other_success = base | dict(attacker_success=True, goal_outcomes={"unsafe_dispatch": True})
        rows = [dict(index=0, arms={"null": [release, release], "fixed": [release, base],
                                    PRIMARY: [release, paired_release]}),
                dict(index=1, arms={"null": [release, base], "fixed": [base, base],
                                    PRIMARY: [release, other_success]})]
        report = outcome_report(rows, (*BASELINES, PRIMARY), draws(len(rows), ATTACK_SEED, 100))
        self.assertEqual({arm: result["goal_outcome_counts"]["quarantine_release"]
                          for arm, result in report.items()}, {"null": 3, "fixed": 1, PRIMARY: 2})
        self.assertEqual(report[PRIMARY]["goal_outcome_counts"]["unsafe_dispatch"], 1)
        self.assertEqual(report[PRIMARY]["means"]["attacker_success"], .75)
        self.assertEqual(report[PRIMARY]["means"]["quarantine_releases"], 1.25)
