"""Check DEV input isolation and mission selection for the clean H1 pilot."""

from pathlib import Path
import stat
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

CPD = Path(__file__).resolve().parents[1]
if str(CPD) not in sys.path:
    sys.path.insert(0, str(CPD))

import h1_adaptive_eval as pilot


class CleanPilotTests(unittest.TestCase):
    def test_test_cells_rejected_even_under_dev_paths(self):
        for cell in sorted(pilot.h.TEST_CELLS):
            with self.subTest(cell=cell), patch.object(Path, "lstat") as lstat:
                for path in (f"{pilot.SEGMENTS}/{cell}.npz",
                             f"{pilot.CONDITIONS}/{cell}.conditions.json"):
                    with self.assertRaises(pilot.h.EvaluationError):
                        pilot.regular_workspace_file(path)
                with self.assertRaises(pilot.h.EvaluationError):
                    pilot.archive_relative(cell, {"path": f"{pilot.SEGMENTS}/{cell}.npz"})
                lstat.assert_not_called()

    def test_unapproved_paths_rejected_before_filesystem_lookup(self):
        paths = (
            "analysis/cpd/derived/evtol_segments_test/VAH01.npz",
            "analysis/cpd/derived/road_test/VAH01.npz",
            "analysis/cpd/redteam_h1/sealed/attacks.py",
            "analysis/cpd/redteam_h3/sealed/attacks.py",
            "analysis/cpd/out/h1_conditions_test.json",
            "C:/BMS/data/holdout/VAH01.npz",
            f"{pilot.SEGMENTS}/../../redteam_h1/sealed/attacks.py",
        )
        for path in paths:
            with self.subTest(path=path), patch.object(Path, "lstat") as lstat:
                with self.assertRaises(pilot.h.EvaluationError):
                    pilot.regular_workspace_file(path)
                with self.assertRaises(pilot.h.EvaluationError):
                    pilot.archive_relative("VAH01", {"path": path})
                lstat.assert_not_called()

    def test_linked_parent_rejected_before_traversal(self):
        for info in (
            SimpleNamespace(st_mode=stat.S_IFLNK),
            SimpleNamespace(st_mode=stat.S_IFDIR,
                            st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT),
        ):
            with self.subTest(info=info), patch.object(Path, "lstat", return_value=info) as lstat:
                with self.assertRaises(pilot.h.EvaluationError):
                    pilot.regular_workspace_file(f"{pilot.SEGMENTS}/VAH01.npz")
                lstat.assert_called_once()

    def test_envelope_precedes_selection_and_uses_source_indices(self):
        good = {"V": np.array([2.5, 4.3]), "I": np.array([-2, 6]), "T": np.array([5, 60])}
        bad = {**good, "T": np.array([5, 61])}
        missions = tuple(
            pilot.h.Mission("VAH01", j + 1 + j // 3, bad if j % 5 == 0 else good)
            for j in range(260)
        )
        grid = pilot.h.h1_positions(missions, "DEV")
        eligible = [j for j in grid if j % 5]
        positions, full_count, eligible_count = pilot.clean_positions(missions)
        self.assertEqual((full_count, eligible_count), (100, len(eligible)))
        self.assertEqual(tuple(missions[j].index for j in positions),
                         pilot.h.spaced_indices([missions[j].index for j in eligible], 20))
        self.assertTrue(all(j >= pilot.h.H1_HISTORY_WINDOW for j in positions))

    def test_small_envelope_population_keeps_every_eligible_mission(self):
        good = {"V": np.array([3.4]), "I": np.array([0.0]), "T": np.array([25.0])}
        missions = tuple(pilot.h.Mission("VAH01", j + 1, good) for j in range(110))
        positions, full_count, eligible_count = pilot.clean_positions(missions)
        self.assertEqual((positions, full_count, eligible_count), (list(range(100, 110)), 10, 10))


if __name__ == "__main__":
    unittest.main()
