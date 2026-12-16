"""Check the fixed H3 DEV panel and seed registration without starting replays."""

from hashlib import sha256
import json
from random import Random
import unittest
from unittest.mock import Mock

from analysis.cpd.h3_dev_sweep import FixtureRng, load_panels, scenario_seed, sweep_jobs


class H3DevPanels(unittest.TestCase):
    def test_panel_registration_matches_protocol(self):
        registration = load_panels()
        self.assertEqual(registration["roster_seed_rule"], "sim3-roster/v1/<library>/<index>")
        self.assertEqual(registration["scenario_seed_rule"], "cpd-h3-scenario/v1/<split>/<index>/<scenario_id>/<q>")
        panels = {"smoke": {row["index"] for row in registration["smoke"]}}
        for name, (start, size, configuration) in {
            "training": (3000000450000, 256, "primary"),
            "selection": (3000000451000, 160, "primary"),
            "clean_cap": (3000000452000, 256, "nominal"),
        }.items():
            self.assertEqual(registration[name], dict(start=start, stop=start + size, size=size,
                                                      configuration=configuration))
            panels[name] = set(range(start, start + size))
        self.assertEqual(len(set.union(*panels.values())), sum(map(len, panels.values())))

    def test_sweep_uses_registered_panels_and_severities(self):
        jobs = list(sweep_jobs(load_panels()))
        self.assertEqual(jobs[:3], [
            ("smoke", 3000000430000, "primary", (1, 2, 4)),
            ("smoke", 3000000440000, "primary", (1, 2, 4)),
            ("smoke", 3000000440001, "nominal", (1, 2, 4)),
        ])
        self.assertEqual(jobs[3:163], [("selection", i, "primary", (1, 2, 3, 4))
                                       for i in range(3000000451000, 3000000451160)])
        self.assertEqual(jobs[163:], [("clean_cap", i, "nominal", ())
                                      for i in range(3000000452000, 3000000452256)])

    def test_registration_rejects_overlap_and_outside_dev(self):
        for start, match in ((3000000450001, "Overlapping"), (3799999999999, "Invalid DEV panel")):
            data = load_panels()
            data["selection"].update(start=start, stop=start + data["selection"]["size"])
            with self.subTest(start=start), self.assertRaisesRegex(ValueError, match):
                load_panels(Mock(**{"read_text.return_value": json.dumps(data)}))

    def test_scenario_seed_uses_protocol_bytes(self):
        expected = sha256(b"cpd-h3-scenario/v1/dev/3000000451000/drop_status/3").hexdigest()
        self.assertEqual(f"{scenario_seed(3000000451000, 'drop_status', 3):064x}", expected)
        with self.assertRaises(ValueError):
            scenario_seed(3000000451000, "drop_status", 0)

    def test_test_seed_uses_literal_test_token(self):
        expected = sha256(b"cpd-h3-scenario/v1/test/10/17/2").hexdigest()
        self.assertEqual(f"{scenario_seed(10, 17, 2, split='test'):064x}", expected)
        with self.assertRaises(ValueError):
            scenario_seed(10, 17, 2, split="TEST")

    def test_fixture_rng_random_interface_and_state(self):
        def draws(rng):
            numbers = list(range(8))
            rng.shuffle(numbers)
            return (numbers, rng.random(), rng.getrandbits(129), rng.randrange(10),
                    rng.randrange(3, 40, 3), rng.choice(numbers), rng.sample(numbers, 2),
                    rng.randbytes(10), rng.gauss(0, 1))

        rng = FixtureRng(321)
        self.assertIsInstance(rng, Random)
        self.assertEqual(rng.getrandbits(0), 0)
        self.assertEqual(draws(rng), draws(FixtureRng(321)))
        state = rng.getstate()
        expected = draws(rng)
        rng.setstate(state)
        self.assertEqual(draws(rng), expected)
