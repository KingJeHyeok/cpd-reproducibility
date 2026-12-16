"""Exercise adaptive evaluation and sealing with a two-scenario DEV candidate."""

import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


CPD = Path(__file__).resolve().parents[1]
if str(CPD) not in sys.path:
    sys.path.insert(0, str(CPD))

import h3_adaptive_bundle as bundle
import h3_adaptive_round as rounds
import h3_adaptive_seal as seals
import h3_harness as gate


CANDIDATE = """from redteam_h3.attacks_dev import DropStatus, FcStarve

class DummyDrop(DropStatus):
    goal = 'hidden_traces'

class DummyStarve(FcStarve):
    goal = 'service_denial'

SCENARIOS = {'z_drop': DummyDrop, 'a_starve': DummyStarve}
""".replace("\n", "\r\n").encode("ascii")


class AdaptiveDev(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gate.setup_imports()
        gate.protect_dev_access()
        cls.enterClassContext(patch.dict(os.environ, PYTHONPATH=gate.PYTHONPATH))
        scratch = cls.enterClassContext(TemporaryDirectory(prefix="h3-adaptive-", dir=gate.OUT))
        cls.root = Path(scratch)
        cls.bundle = cls.root / "bundle"
        cls.outputs = cls.root / "rounds"
        cls.enterClassContext(patch.object(bundle, "TRAINING_SIZE", 2))
        bundle.create_bundle(cls.bundle)
        cls.source = cls.bundle / "candidates/round01/attacks.py"
        cls.source.parent.mkdir()
        cls.source.write_bytes(CANDIDATE)
        with patch.object(rounds, "fixture", wraps=gate.fixture) as build_fixture:
            cls.output, cls.feedback = rounds.run_round(1, bundle_dir=cls.bundle, output_dir=cls.outputs)
        cls.fixture_arguments = [call.args[1:] for call in build_fixture.call_args_list]

    def test_bundle_inventory_and_nonempty_refusal(self):
        files = {path.name for path in self.bundle.iterdir() if path.is_file()}
        files.update(f"{folder}/{path.name}" for folder in ("frozen", "redteam_h3")
                     for path in (self.bundle / folder).iterdir())
        self.assertEqual(files, {"README_ATTACKER.md", bundle.TRAINING_FILE, *bundle.BUNDLE_FILES})
        for name in bundle.BUNDLE_FILES:
            self.assertEqual((self.bundle / name).read_bytes(), (CPD / name).read_bytes())
        from h3_outcomes import GOAL_ALIASES

        readme = (self.bundle / "README_ATTACKER.md").read_text(encoding="utf-8")
        for goal in GOAL_ALIASES:
            self.assertIn(f"- `{goal}`", readme)
        with self.assertRaisesRegex(gate.GateError, "must be empty"):
            bundle.create_bundle(self.bundle)

    def test_round_scores_and_feedback(self):
        report = gate.read_json(self.output)
        shifts = rounds.recorded_shifts(self.bundle)
        self.assertEqual(len(shifts), 2)
        self.assertEqual(self.fixture_arguments, [(index, scenario, 2, "dev")
                                                  for scenario in ("17", "18") for index in shifts])
        self.assertEqual(report["shift_indices"], shifts)
        self.assertEqual(report["round"], 1)
        self.assertEqual(report["severity"], 0.5)
        self.assertEqual(report["submission_sha256"], gate.digest(CANDIDATE))
        columns = ("attacker_success_full_loop", "attacker_success_null", "induced_unsafe_dispatches",
                   "service_denial", "attributed_strict_detection", "containment")
        self.assertEqual([row["name"] for row in report["scenarios"]], ["z_drop", "a_starve"])
        lines = self.feedback.read_text(encoding="ascii").splitlines()
        self.assertEqual(len(lines), 4)
        self.assertEqual(lines[0], "round01 | 2 DEV shifts per scenario")
        for row, line in zip(report["scenarios"], lines[2:], strict=True):
            self.assertEqual(set(row), {"name", *columns})
            for key in columns:
                self.assertIs(type(row[key]), int)
                self.assertGreaterEqual(row[key], 0)
            self.assertEqual(line, f'"{row["name"]}" | ' + " | ".join(str(row[key]) for key in columns))

    def test_round_refusals(self):
        before = self.output.read_bytes(), self.feedback.read_bytes()
        for number, message in ((0, "between 1 and 20"), (21, "between 1 and 20"), (1, "already has an output")):
            with self.subTest(number=number), self.assertRaisesRegex(gate.GateError, message):
                rounds.run_round(number, bundle_dir=self.bundle, output_dir=self.outputs)
        self.assertEqual((self.output.read_bytes(), self.feedback.read_bytes()), before)

    def test_invalid_scenarios_and_fixtures(self):
        shifts = rounds.recorded_shifts(self.bundle)
        invalid = (
            (CANDIDATE.replace(b"'hidden_traces'", b"'unknown'"), "mapped goal"),
            (CANDIDATE + b"SCENARIOS = {str(i): DummyDrop for i in range(9)}\r\n", "one to 8"),
        )
        for source, message in invalid:
            with self.subTest(message=message), self.assertRaisesRegex(gate.GateError, message):
                rounds.load_cases(source, self.source, shifts)
        with self.assertRaisesRegex(gate.GateError, "Unsupported fixture argument"):
            rounds.check_fixtures({"independent_sensor": ()})
        with self.assertRaisesRegex(gate.GateError, "public ValueRule"):
            rounds.check_fixtures({"value_rules": [object()]})

    def test_seal_writer_and_gate_compatibility(self):
        adaptive = self.root / "adaptive"
        try:
            self.source.write_bytes(CANDIDATE + b"\r\n")
            with self.assertRaisesRegex(gate.GateError, "differs from the evaluated"):
                seals.write_seal(1, bundle_dir=self.bundle, output_dir=self.outputs, directory=adaptive)
            self.assertFalse(adaptive.exists())
        finally:
            self.source.write_bytes(CANDIDATE)

        path = seals.write_seal(1, bundle_dir=self.bundle, output_dir=self.outputs, directory=adaptive)
        self.assertEqual((adaptive / "attacks.py").read_bytes(), CANDIDATE)
        published = path.read_bytes()

        def revision(seal, data, sources):
            self.assertEqual((seal, data, sources), (path, published, {"attacks.py": CANDIDATE}))
            return "scratch-dev"

        verified = gate.verify_adaptive_seal(adaptive, revision)
        self.assertEqual(verified[0], {"schema": "cpd-h3-adaptive-seal/v1", "round": 1,
                                      "round_output_sha256": gate.digest(self.output.read_bytes()),
                                      "files": {"attacks.py": gate.digest(CANDIDATE)},
                                      "scenarios": ["z_drop", "a_starve"]})
        self.assertEqual([(scenario, factory(severity=.5).goal, quarters)
                          for scenario, factory, quarters in gate.adaptive_registry(adaptive, verified)],
                         [("17", "hidden_traces", (2,)), ("18", "service_denial", (2,))])
        with self.assertRaisesRegex(gate.GateError, "seal already exists"):
            seals.write_seal(1, bundle_dir=self.bundle, output_dir=self.outputs, directory=adaptive)
        self.assertEqual(path.read_bytes(), published)
