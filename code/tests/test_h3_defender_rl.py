"""DEV regression tests for the D3 bandit and its shared station contract."""

import ast
from collections.abc import Mapping
import json
from pathlib import Path
import sys
import unittest


CPD = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CPD), str(CPD.parent)]

from h3_channel_replay import ChannelStationReplay
from h3_defender_api import Delivery
from h3_defender_dev_run import make_defender
from h3_defender_rl import HOLD, PLAYBOOK, RLDefender
from h3_defender_rule import Finding


class RLDefenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from e2e3_design import guard

        guard()
        cls.station = ChannelStationReplay()
        cls.config = json.loads((CPD / "frozen" / "h3_full_rule.json").read_bytes())

    def test_context_and_runtime_use_station_deliveries_only(self):
        sources = ast.parse((CPD / "h3_defender_rl.py").read_text(encoding="utf-8"))
        imports = {node.module for node in ast.walk(sources) if isinstance(node, ast.ImportFrom)}
        imports.update(name.name for node in ast.walk(sources) if isinstance(node, ast.Import) for name in node.names)
        self.assertEqual(imports, {"h3_defender_api", "h3_defender_rule"})
        forbidden = {"attack_truth", "truth_records", "true_soc", "scenario", "goal", "ordinal", "sent_at"}

        def check(item):
            if isinstance(item, Mapping):
                self.assertFalse(forbidden.intersection(item))
                for value in item.values():
                    check(value)
            elif isinstance(item, tuple):
                for value in item:
                    check(value)

        class Probe(RLDefender):
            def on_delivery(probe, delivery):
                self.assertIsInstance(delivery, Delivery)
                self.assertFalse(hasattr(delivery, "station"))
                check(delivery.payload)
                with self.assertRaises(TypeError):
                    delivery.payload["unexpected"] = True
                return super().on_delivery(delivery)

            def _choose(probe, context, legal):
                self.assertIsInstance(context, str)
                self.assertFalse(forbidden.intersection(context.split("|")))
                return super()._choose(context, legal)

        _, options = make_defender("full", self.config)
        observer = Probe(self.config, {})
        run = self.station.run_shift(3000000450000, defender=observer, **options)
        self.assertGreater(observer.deliveries, 0)
        self.assertTrue(run["trace"]["truth_records"])

    def test_active_policy_is_deterministic_and_uses_d4_hold_budget(self):
        finding = Finding("fc_soc", "P1", ("fc_read_unavailable",), landing=1)
        delivery = Delivery.station_message("fc_report", 42., {"pack": "P1"})
        default = RLDefender(self.config, {})
        context = default._context(finding)
        for _ in range(2):
            observer = RLDefender(self.config, {context: HOLD})
            actions = observer._respond(delivery, (finding,))
            self.assertEqual([action.kind for action in actions], ["incident", "hold"])
            self.assertEqual(actions[-1].minutes, self.config["initial_hold_minutes"])
            self.assertEqual(observer._respond(delivery, (finding,)), [])
            self.assertFalse(observer.pending)
        self.assertEqual(default._choose(context, (PLAYBOOK, HOLD)), PLAYBOOK)

    def test_replay_is_deterministic_and_empty_policy_matches_rule(self):
        from h3_dev_sweep import FixtureRng
        from numpy.random import Generator, PCG64
        from redteam_h3.attacks_dev import SCENARIOS

        case = SCENARIOS["fc_starve"](severity=.5)
        fixtures = case.fixtures(FixtureRng(Generator(PCG64(202612073))))

        def replay(policy):
            observer, options = make_defender("full", self.config)
            if policy is not None:
                observer = RLDefender(self.config, policy)
            result = self.station.run_shift(3000000450002, defender=observer, **options, **fixtures)
            return result["trace"], observer.incidents, observer.verifications, observer.decision_calls

        self.assertEqual(replay(None), replay({}))
        model = CPD / "frozen" / "h3_full_rl.json"
        policy = json.loads(model.read_bytes())["policy"] if model.is_file() else {
            "fc_soc|fc_read_unavailable|none|ready": HOLD}
        self.assertEqual(replay(policy), replay(policy))


if __name__ == "__main__":
    unittest.main()
