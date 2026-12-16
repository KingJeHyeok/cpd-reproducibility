import hashlib
import json
from pathlib import Path
import platform
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np

from analysis.cpd import harness as h
from analysis.cpd import p1b_prepare
from analysis.cpd import selim_audit


def dummy_missions(count, cell="VAH01"):
    return tuple(
        h.Mission(cell, i, {"t": np.arange(3, dtype=float), "V": np.full(3, i, dtype=float),
                           "I": np.zeros(3), "T": np.zeros(3),
                           "phase": np.array(["rest_post_landing", "rest_post_landing", "charge"])})
        for i in range(1, count + 1)
    )


def dummy_transform(segment, generator, severity):
    return {**segment, "V": segment["V"] + severity + generator.random()}, {
        "family": "dummy", "onset_index": 1, "channels": ["V"],
    }


class MissionTests(unittest.TestCase):
    def test_even_spacing_uses_source_indices_and_earlier_tie(self):
        self.assertEqual(h.spaced_indices([1, 2, 3, 101, 102], 3), (1, 3, 102))
        self.assertEqual(h.spaced_indices([1, 4, 8, 11], 3), (1, 4, 11))
        self.assertEqual(h.spaced_indices([1, 2, 3, 101, 102], 4), (1, 3, 101, 102))

    def test_dev_undersized_and_test_cap(self):
        with self.assertRaises(h.EvaluationError):
            list(h.iter_h1_copies(dummy_missions(100), {}, split="DEV"))
        self.assertEqual(len(list(h.iter_h1_copies(dummy_missions(119), {}, split="DEV"))), 19)
        copies = list(h.iter_h1_copies(dummy_missions(280), {}, split="TEST"))
        self.assertEqual(len(copies), 150)
        self.assertEqual([copies[0].mission.index, copies[-1].mission.index], [101, 280])
        self.assertEqual(len(copies[0].history), 100)

    def test_copy_grid_seed_and_clean_history(self):
        history_seen = []

        def record(segment, generator, severity):
            history_seen.append([past["V"][0] for past in segment["history"]])
            return dummy_transform(segment, generator, severity)

        missions = dummy_missions(74)
        families = {"dummy": record}
        copies = list(h.iter_h1_copies(missions, families, split="TEST", population="original"))
        self.assertEqual(len(copies), (74 - 20) * 4)
        final = copies[-1]
        expected = hashlib.sha256(b'["VAH01",74,"dummy",1.0]').digest()
        self.assertEqual(final.seed, int.from_bytes(expected, "big"))
        self.assertEqual(history_seen[-1], list(range(73, 23, -1)))
        self.assertEqual([c.severity for c in copies[-4:]], [None, 0.25, 0.5, 1.0])
        other = h.make_h1_copy(missions[-1], missions[:-1], "dummy", 1.0, dummy_transform)
        np.testing.assert_array_equal(final.mission.segment["V"], other.mission.segment["V"])
        np.testing.assert_array_equal(missions[-1].segment["V"], [74, 74, 74])
        self.assertFalse(copies[-4].mission.segment["V"].flags.writeable)

    def test_contamination_and_cold_start(self):
        missions = dummy_missions(24)
        families = {"dummy": dummy_transform}
        primary = list(h.iter_h1_copies(missions, families, split="TEST", population="original"))
        contaminated = list(h.iter_h1_copies(missions, families, split="TEST", scenario="contaminated",
                                             population="original"))
        clean, attacked = contaminated[:2]
        self.assertEqual([m.segment["V"][0] for m in clean.history[-5:]], [16, 17, 18, 19, 20])
        self.assertEqual([m.index for m in attacked.history[-5:]], [16, 17, 18, 19, 20])
        self.assertTrue(all(m.segment["V"][0] > m.index for m in attacked.history[-5:]))
        np.testing.assert_array_equal(attacked.mission.segment["V"], primary[1].mission.segment["V"])
        cold = list(h.iter_h1_copies(missions, {}, split="TEST", scenario="cold"))
        self.assertEqual([len(c.history) for c in cold], list(range(5, 20)))

    def test_npz_slicing_and_units(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "synthetic.npz"
            np.savez(path, t=[0, 1, 2, 3], V=[4] * 4, I=[0, 0, 2500, 500], T=[25] * 4,
                     phase=[0, 0, 1, 2])
            metadata = {"missions": [
                {"eligible": False, "mission_index": 1},
                {"eligible": True, "mission_index": 2, "offset": 1, "sample_count": 3,
                 "chamber_setpoint_c": 22},
            ]}
            with ZipFile(path, "a") as archive:
                archive.writestr("metadata.json", json.dumps(metadata))
            mission, = h.load_missions(path, "VAH01")
        self.assertEqual(mission.index, 2)
        np.testing.assert_array_equal(mission.segment["I"], [0, 2.5, 0.5])
        self.assertEqual(mission.segment["phase"].tolist(), ["rest_post_landing", "charge", "charge"])

    def test_h1_primary_uses_one_percent_and_includes_b3c_in_holm(self):
        missions = dummy_missions(120)

        def dummy_positive(segment, _context):
            return float(segment["V"][0] % 1 != 0)

        def dummy_negative(_segment, _context):
            return 0.0

        families = {"dummy": dummy_transform}
        detectors = dict.fromkeys(h.H1_METHODS, dummy_negative)
        detectors["D1"] = dummy_positive
        detectors["B3c"] = lambda segment, context: 0.5 * dummy_positive(segment, context)
        thresholds = {name: {0.05: 0.0, 0.01: 0.0} for name in detectors}
        thresholds["B3c"][0.01] = 0.5
        rows = h.score_h1({"VAH01": missions}, families, detectors, thresholds, {}, split="DEV")
        endpoints = h.h1_endpoints(rows, thresholds, families)
        result = h.h1_primary(rows, thresholds, families, 0.03, replicates=200)
        self.assertEqual(endpoints["D1"]["macro_tpr_at_severity_0.5"][0.01], 1.0)
        self.assertEqual(endpoints["D1"]["delay_samples"], {})
        self.assertTrue(result["supported"])
        self.assertEqual(set(result["comparisons"]), {"B2", "B3", "B3c", "B4", "B5"})
        self.assertEqual(result["comparisons"]["B3c"]["difference"], 1.0)
        self.assertEqual(result["per_cell"]["VAH01"]["B1"]["direction"], 1)
        self.assertFalse(h.h1_primary(rows, thresholds, families, 0.031, replicates=200)["supported"])
        with self.assertRaises(h.EvaluationError):
            h.h1_primary(rows[:-2], thresholds, families, 0.0, replicates=100)


class RoadTests(unittest.TestCase):
    def test_window_edges_include_empty_final_and_undecoded_labels(self):
        times = np.array([0, 0.999, 1.0, 3.0, 3.5])
        ids = np.array([3, 3, 99, 3, 3])
        labels = np.array([0, 0, 1, 0, 1])
        signal = {3: (np.array([0, 1, 3, 4]), ("dummy",), np.array([[5], [6], [7], [8]]))}
        windows, attacked = zip(*h.road_windows(times, ids, labels, signal))
        self.assertEqual(attacked, (False, True, False, True))
        self.assertEqual(windows[1].signals, {})
        self.assertEqual(windows[2].frame_id.size, 0)
        np.testing.assert_array_equal(windows[3].signals[3][2], [[7], [8]])

    # [amendment, round 3, DEV only, TEST unopened] Keep the pooled bootstrap descriptive.
    def test_road_episodes_and_descriptive_pooled_comparison(self):
        methods = (*h.H2_METHODS, "F")
        scores = {
            "a": h.RoadScores("masquerade", np.array([True, True, False, True]),
                              {m: np.zeros(4) for m in methods} | {"F": np.array([0, 1, 0, 1])}, .5, 3.25),
            "b": h.RoadScores("targeted fabrication", np.array([True, True]),
                              {m: np.zeros(2) for m in methods} | {"F": np.ones(2)}, .5, 1.25),
            "c": h.RoadScores("ambient", np.array([False]), {m: np.zeros(1) for m in methods}),
        }
        thresholds = dict.fromkeys(methods, 0.0)
        methods = h.h2_endpoints(scores, thresholds)
        self.assertEqual(methods["F"]["by_type"]["masquerade"]["tpr"], 2 / 3)
        self.assertEqual(methods["F"]["by_capture"]["a"]["delay_seconds"],
                         {"observed": [1, 0], "misses": 0})
        result = h.h2_window_comparisons(scores, thresholds, replicates=100)
        self.assertEqual(result["comparisons"]["C1"]["difference"], 0.8)
        self.assertNotIn("supported", result)

    def test_block_bootstrap_preserves_contiguity_and_redraws_empty(self):
        labels = np.array([False, False, True, False, False, False])
        differences = np.column_stack((labels, -labels.astype(int)))
        draws = h.moving_block_bootstrap([(differences, labels)], block=2, replicates=100)
        np.testing.assert_array_equal(draws, np.tile([1.0, -1.0], (100, 1)))
        varied = np.arange(6).reshape(-1, 1)
        labels = np.ones(6, dtype=bool)
        draws = h.moving_block_bootstrap([(varied, labels)], block=3, replicates=100)
        # Every three-wide block over this ramp sums to a multiple of three.
        self.assertTrue(np.equal(draws * 2, np.round(draws * 2)).all())
        self.assertGreater(len(np.unique(draws)), 1)


class InferenceTests(unittest.TestCase):
    def test_delay_requires_a_new_crossing_at_or_after_onset(self):
        result = h.MissionScore(3., np.array([0., 2., 2., .5, 3., 3.]))
        self.assertEqual(h.h1_delay(result, 2, 6, 1.), 2)
        self.assertIsNone(h.h1_delay(result, 5, 6, 1.))

    def test_calibration_ties_and_auroc(self):
        scores = [0.0] * 95 + [1.0] * 5
        self.assertEqual(h.calibrate_threshold(scores, 0.05), 0.0)
        self.assertEqual(h.calibrate_threshold([0.0] * 94 + [1.0] * 6, 0.05), 1.0)
        self.assertEqual(h.auroc([0, 1, 1, 2], [False, True, False, True]), 0.875)
        self.assertIsNone(h.auroc([1], [True]))
        with self.assertRaises(h.EvaluationError):
            h.calibrate_threshold([np.nan], 0.05)

    def test_mission_bootstrap_is_stratified_paired_and_seeded(self):
        strata = [np.array([[0, 0], [1, -1]]), np.array([[5, -5]])]
        draws = h.mission_bootstrap(strata, replicates=100)
        np.testing.assert_array_equal(draws, h.mission_bootstrap(strata, replicates=100))
        np.testing.assert_array_equal(draws[:, 0], -draws[:, 1])
        self.assertEqual(set(draws[:, 0]), {5 / 3, 6 / 3, 7 / 3})

    def test_holm_step_down_inversion_and_fpr_cap(self):
        np.testing.assert_allclose(h.holm_adjust([0.01, 0.04, 0.007]), [0.021, 0.04, 0.021])
        draws = np.full((10_000, 3), 0.25)
        draws[:100, 0] = -0.125
        draws[:230, 1] = -0.125
        draws[:490, 2] = -0.125
        names = ("C1", "C2", "C3")
        result = h.comparison_report([0.2] * 3, draws, names, 0.03, 0.03)
        self.assertTrue(result["supported"])
        self.assertEqual(result["comparisons"]["C3"]["holm_adjusted_lower_95"], 0.25)
        self.assertFalse(h.comparison_report([0.2] * 3, draws, names, 0.031, 0.03)["supported"])
        draws[490:500, 2] = 0
        result = h.comparison_report([0.2] * 3, draws, names, 0.0, 0.03)
        self.assertFalse(result["supported"])
        self.assertEqual(result["comparisons"]["C3"]["holm_adjusted_lower_95"], 0.0)

    def test_tuning_limit_and_ties(self):
        objective = lambda x: x[1]
        self.assertEqual(h.select_candidate([("a", 1), ("b", 2), ("c", 2)], objective), ("b", 2))
        with self.assertRaises(h.EvaluationError):
            h.select_candidate(range(31), objective)


class FreezeTests(unittest.TestCase):
    def test_sealed_inventory_selects_only_test_families_in_manifest_order(self):
        dev = [f"dev_{i}" for i in range(7)]
        test = [f"test_{i}" for i in reversed(range(7))]
        source = f"FAMILIES = {{name: (lambda name=name: name) for name in {dev + sorted(test)!r}}}".encode()
        manifest = {"dev_families": dev, "test_families": test,
                    "sealed_sha256": {"attacks.py": hashlib.sha256(source).hexdigest()}}
        with patch.object(Path, "read_bytes", return_value=source):
            families = h._attack_families(manifest, "TEST")
            self.assertEqual([(name, transform()) for name, transform in families.items()],
                             [(name, name) for name in test])
            with self.assertRaisesRegex(h.EvaluationError, "Unexpected family inventory"):
                h._attack_families({**manifest, "dev_families": [*dev[:-1], "unknown"]}, "TEST")
            with self.assertRaisesRegex(h.EvaluationError, "does not match"):
                h._attack_families({**manifest, "sealed_sha256": {"attacks.py": "0" * 64}}, "TEST")

    def test_one_h1_rerun_requires_the_flag_and_exact_aborted_history(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "scratch.jsonl"

            def put_history(events):
                ledger.write_text("".join(json.dumps({"hypothesis": "h1", "commit": "first", "event": event}) + "\n"
                                          for event in events), encoding="utf-8")

            for events, flag in [((), True), (("started",), True), (("aborted_prescoring", "started"), True),
                                 (("started", "completed"), True), (("started", "aborted_prescoring"), False),
                                 (("started", "aborted_prescoring", "completed"), True)]:
                with self.subTest(events=events, flag=flag):
                    put_history(events)
                    before = ledger.read_bytes()
                    with self.assertRaises(h.EvaluationError):
                        h.h1_ledger_claim("second", ledger, allow_rerun=flag)
                    self.assertEqual(ledger.read_bytes(), before)

            put_history(("started", "aborted_prescoring"))
            self.assertTrue(h.h1_ledger_claim("second", ledger, allow_rerun=True))
            with self.assertRaises(h.EvaluationError):
                h.h1_ledger_claim("third", ledger, allow_rerun=True)
            result = Path(directory) / "result.json"
            result.write_text("{}", encoding="utf-8")
            h.record_test_event("h1", "second", ledger, result=result, allow_h1_rerun=True)
            events = [json.loads(line)["event"] for line in ledger.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(events, ["started", "aborted_prescoring", "started", "completed"])
            with self.assertRaises(h.EvaluationError):
                h.h1_ledger_claim("third", ledger, allow_rerun=True)

    def test_h1_rerun_requires_matching_utf16_condition_records(self):
        with tempfile.TemporaryDirectory() as directory:
            stdout = Path(directory) / "run1.stdout.log"
            digest = "a" * 64
            record = f"H1 conditions TEST VAH01 3 {digest}\n"
            conditions = {"VAH01": {"mission_count": 3, "sha256": digest}}
            stdout.write_text("DEV final scored D1\n" + record, encoding="utf-16")
            h.verify_h1_rerun_conditions(conditions, stdout, {"VAH01"})
            for wrong in ("", record * 2, record.replace(" 3 ", " 4 "), record.replace(digest, "b" * 64),
                          record.replace(digest, "invalid"), record + record.replace("VAH01", "VAH02")):
                with self.subTest(wrong=wrong):
                    stdout.write_text(wrong, encoding="utf-16")
                    with self.assertRaises(h.EvaluationError):
                        h.verify_h1_rerun_conditions(conditions, stdout, {"VAH01"})

    def test_h1_rerun_mismatch_consumes_start_before_loading_scoring_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out = root / "out"
            out.mkdir()
            ledger = out / "test_ledger.jsonl"
            prior = [{"hypothesis": "h1", "commit": "first", "event": "started"},
                     {"hypothesis": "h1", "event": "aborted_prescoring"}]
            ledger.write_text("".join(json.dumps(event) + "\n" for event in prior), encoding="utf-8")
            (out / "h1_test.stdout.log").write_text("no condition records\n", encoding="utf-16")
            (root / "synthetic_conditions.json").write_text("{}", encoding="utf-8")
            inputs = dict.fromkeys((h.P1B, h.FAMILY_MANIFEST), b"{}")
            with (patch.object(h, "HERE", root), patch.object(h, "ROOT", root),
                  patch.dict(h.H1_CONDITIONS, {"TEST": "synthetic_conditions.json"}),
                  patch.object(p1b_prepare, "prepare_h1_conditions") as prepare,
                  patch.object(h, "replay_h1_dev", return_value=({}, {})),
                  patch.object(h, "load_h1_conditions") as read_conditions,
                  patch.object(h, "_load_evtol") as read_archives,
                  patch.object(h, "_attack_families") as read_families):
                with self.assertRaisesRegex(h.EvaluationError, "differ from run 1"):
                    h._run_h1_test("second", inputs, ({}, {}, {}, {}), allow_rerun=True)
                prepare.assert_called_once_with("TEST")
                read_conditions.assert_not_called()
                read_archives.assert_not_called()
                read_families.assert_not_called()
                self.assertFalse((out / "h1_test_primary.json").exists())
                with self.assertRaises(h.EvaluationError):
                    h.h1_ledger_claim("third", allow_rerun=True)

    def assert_result_files(self, out, study, result):
        ledger = out / "test_ledger.jsonl"
        events = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
        result_file = out / f"{study}_test_results.json"
        self.assertEqual(json.loads(result_file.read_bytes()),
                         json.loads(json.dumps({"frozen_commit": "synthetic", **result})))
        self.assertEqual(events, [
            {"hypothesis": study, "commit": "synthetic", "event": "started"},
            {"hypothesis": study, "commit": "synthetic", "event": "completed", "result_file": result_file.name,
             "result_sha256": hashlib.sha256(result_file.read_bytes()).hexdigest()},
        ])

    def test_h1_checkpoints_primary_before_descriptive_results_and_ledger_completion(self):
        thresholds = {m: {"threshold": {"0.01": 1, "0.05": 2}} for m in ("D1", *h.H1_ABLATIONS)}
        endpoints = {m: {"macro_tpr_at_severity_0.5": {.01: 0}, "clean_fpr": {.05: 0}} for m in thresholds}
        expected = {"primary_and_ablations": thresholds, "original": thresholds}
        primary = {"supported": False}
        for fail in (False, True):
            with self.subTest(secondary_failure=fail), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                out = root / "out"
                out.mkdir()
                (root / "synthetic_conditions.json").write_text("{}", encoding="utf-8")
                def selim(*_args):
                    checkpoint = json.loads((out / "h1_test_primary.json").read_bytes())
                    self.assertEqual(checkpoint, {"frozen_commit": "synthetic", "primary": primary})
                    self.assertFalse((out / "h1_test_results.json").exists())
                    self.assertEqual(len((out / "test_ledger.jsonl").read_bytes().splitlines()), 1)
                    if fail:
                        raise h.EvaluationError("synthetic secondary failure")
                    return {}

                args = ("synthetic", dict.fromkeys((h.P1B, h.FAMILY_MANIFEST), b"{}"), ({}, {}, expected, {}))
                with (patch.object(h, "HERE", root), patch.object(h, "ROOT", root),
                      patch.dict(h.H1_CONDITIONS, {"TEST": "synthetic_conditions.json"}),
                      patch.object(p1b_prepare, "prepare_h1_conditions"),
                      patch.object(h, "replay_h1_dev", return_value=({}, {})),
                      patch.object(h, "load_h1_conditions"), patch.object(h, "_load_evtol", return_value={}),
                      patch.object(h, "_attack_families", return_value={}), patch.object(h, "score_h1", return_value=[]),
                      patch.object(h, "h1_endpoints", return_value=endpoints),
                      patch.object(h, "h1_decision", side_effect=lambda *a, **kw: (dict(primary), {})),
                      patch.object(h, "h1_primary", return_value={}), patch.object(h, "h1_selim", side_effect=selim)):
                    if fail:
                        with self.assertRaisesRegex(h.EvaluationError, "synthetic secondary failure"):
                            h._run_h1_test(*args)
                        self.assertTrue((out / "h1_test_primary.json").exists())
                        self.assertFalse((out / "h1_test_results.json").exists())
                        self.assertEqual(len((out / "test_ledger.jsonl").read_bytes().splitlines()), 1)
                    else:
                        self.assert_result_files(out, "h1", h._run_h1_test(*args))

    def test_h2_saves_primary_all_flags_and_full_result_before_completing_ledger(self):
        methods = (*h.H2_METHODS, "F")
        labels = np.array([False, True, True])
        scores = dict.fromkeys(methods, np.array([0, 1, 0]))
        rows = {f"{kind}_{i}": h.RoadScores(kind, labels, scores, 1.5, 1.25)
                for kind in h.H2_ATTACK_TYPES for i in range(5)}
        rows.update({f"ambient_{i}": h.RoadScores("ambient", np.zeros(3, bool),
                                                 dict.fromkeys(methods, np.zeros(3))) for i in range(5)})
        entries = {name: {"type": row.kind} for name, row in rows.items()}
        manifest = {"road": {"captures": {"DEV": {}, "TEST": entries}}}
        verdicts = h.h2_superseded_verdicts
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out = root / "out"
            out.mkdir()
            flags_file = out / "h2_test_window_flags.json"

            def secondary(*args):
                checkpoint = json.loads((out / "h2_test_primary.json").read_bytes())
                self.assertFalse(checkpoint["primary"]["supported"])
                self.assertFalse((out / "h2_test_results.json").exists())
                self.assertEqual(len((out / "test_ledger.jsonl").read_bytes().splitlines()), 1)
                flags = json.loads(flags_file.read_bytes())["captures"]["masquerade_0"]
                self.assertEqual(flags["attacked"], labels.tolist())
                self.assertEqual(flags["flags"], dict.fromkeys(methods, [False, True, False]))
                return verdicts(*args, replicates=100)

            with (patch.object(h, "HERE", root),
                  patch.object(h, "replay_h2_dev", return_value=({}, dict.fromkeys(methods, 0.0), {})),
                  patch.object(h, "_score_road", return_value=rows), patch.object(h, "h2_add_fusion", return_value=rows),
                  patch.object(h, "h2_superseded_verdicts", side_effect=secondary)):
                result = h._run_h2_test("synthetic", manifest, ({}, {}, {}))
            self.assert_result_files(out, "h2", result)
            self.assertEqual(result["window_flags_sha256"], hashlib.sha256(flags_file.read_bytes()).hexdigest())

    def test_dry_preflights_leave_even_an_existing_ledger_untouched(self):
        with (patch.object(h, "h1_ledger_claim") as h1, patch.object(h, "h2_ledger_claim") as h2):
            h.h1_preflight(None, lambda: {"count": 1}, {"count": 1}, dry=True)
            h.h2_preflight(None, lambda: ({}, {}, {}), {"thresholds": {}, "metrics": {}}, dry=True)
            h1.assert_not_called()
            h2.assert_not_called()

    def test_refusal_precedes_detector_or_data_access(self):
        with (patch.object(h, "verify_freeze", side_effect=h.EvaluationError("uncommitted")),
              patch.object(h, "_detector_factories") as detectors,
              patch.object(h, "_run_h1_test") as h1,
              patch.object(h, "_run_h2_test") as h2):
            for study in ("h1", "h2"):
                with self.assertRaisesRegex(h.EvaluationError, "uncommitted"):
                    h.run_test(study)
            detectors.assert_not_called()
            h1.assert_not_called()
            h2.assert_not_called()

    def test_freeze_requires_all_configs_and_matching_committed_hashes(self):
        source = h.PREFIX + "h1_methods.py"
        proto = h.PREFIX + "h1_protocol.md"
        commit_files = dict.fromkeys(h.H1_REQUIRED_INPUTS, b"{}\n")
        commit_files.update({
            source: b"def build_detector(params, artifacts):\n    return lambda segment, context: 0\n",
            proto: b"synthetic protocol\n",
            h.PREFIX + "harness.py": b"synthetic harness\n",
            h.P1B: b"{}\n",
            h.FAMILY_MANIFEST: b"{}\n",
        })

        def digest(path):
            return hashlib.sha256(commit_files[path]).hexdigest()

        artifact = h.PREFIX + "frozen/h1_dummy_forest.json"
        commit_files[artifact] = b"{}"
        lock = {"inputs": {path: digest(path) for path in h.H1_REQUIRED_INPUTS},
                "versions": {"python": platform.python_version(), "numpy": np.__version__},
                "selim_sources": selim_audit.SOURCES, "dev": {}, "b5_training": {}}
        for arm, names in (("methods", h.H1_METHODS), ("ablations", h.H1_ABLATIONS), ("original", h.H1_ORIGINAL)):
            lock[arm] = {}
            for name in names:
                path = f"{h.PREFIX}frozen/h1_{arm}_{name.replace(' ', '_')}.json"
                config = {} if name == "B1" else {"source": source, "files": {source: digest(source)}, "params": {}}
                if name == "B5":
                    config["params"]["forest_artifact"] = artifact
                    config["files"][artifact] = digest(artifact)
                commit_files[path] = json.dumps(config).encode()
                lock[arm][name] = {"path": path, "sha256": digest(path)}
        freeze = h.PREFIX + "h1_freeze.json"
        commit_files[freeze] = json.dumps(lock).encode()

        def git(*args):
            if args[0] == "rev-parse":
                return b"abcdef\n"
            relative = args[1].removeprefix("abcdef:")
            if relative not in commit_files:
                raise h.EvaluationError("uncommitted")
            return commit_files[relative]

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            for relative, data in commit_files.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data.replace(b"\n", b"\r\n"))
            with (patch.object(h, "ROOT", root), patch.object(h, "_git", side_effect=git),
                  patch.object(h, "file_sha256", side_effect=lambda path: selim_audit.SOURCES[path.name])):
                _, _, definitions = h.verify_freeze("h1")
                self.assertEqual(set(definitions[0]), set(h.H1_METHODS) | set(h.H1_ABLATIONS))
                self.assertEqual(set(definitions[1]), set(h.H1_ORIGINAL))
                path = lock["methods"]["B5"]["path"]
                original = commit_files.pop(path)
                with self.assertRaisesRegex(h.EvaluationError, "uncommitted"):
                    h.verify_freeze("h1")
                commit_files[path] = original + b" "
                (root / path).write_bytes(commit_files[path])
                with self.assertRaisesRegex(h.EvaluationError, "SHA-256 mismatch"):
                    h.verify_freeze("h1")
                (root / proto).write_bytes(b"modified")
                with self.assertRaisesRegex(h.EvaluationError, "differs from committed"):
                    h.verify_freeze("h1")


if __name__ == "__main__":
    unittest.main()
