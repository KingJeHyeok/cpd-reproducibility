"""Time frozen H1 detectors on the clean, envelope-filtered DEV pilot grid."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
import re
import stat
from time import perf_counter, process_time

if __package__:
    from . import harness as h
else:
    import harness as h


DETECTORS = ("D1", "B2", "B3c")
ENVELOPE = {"V": (2.5, 4.3), "I": (-2, 6), "T": (5, 60)}
MISSIONS_PER_CELL = 20
SEGMENTS = h.PREFIX + "derived/evtol_segments"
CONDITIONS = h.PREFIX + "derived/evtol_conditions"
SOURCE = h.PREFIX + "h1_methods.py"
PINNED_FILES = {h.P1B, h.FAMILY_MANIFEST, h.H1_CONDITIONS["DEV"], SOURCE,
                h.PREFIX + "h1_freeze.json", h.PREFIX + "harness.py",
                *(h.PREFIX + f"frozen/h1_{name.lower()}.json" for name in DETECTORS)}
DEV_DATA_FILE = re.compile(
    rf"(?:{re.escape(SEGMENTS)}/(VAH[0-9]{{2}})\.npz|"
    rf"{re.escape(CONDITIONS)}/(VAH[0-9]{{2}})\.conditions\.json)"
)


def regular_workspace_file(relative):
    """Reject links and junctions before handing a file to the frozen loader."""
    if relative not in PINNED_FILES:
        data_file = DEV_DATA_FILE.fullmatch(relative)
        if not data_file or (data_file[1] or data_file[2]) in h.TEST_CELLS:
            raise h.EvaluationError(f"Unsupported H1 pilot input: {relative}")
    path = h.ROOT
    for part in Path(relative).parts:
        path = path / part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise h.EvaluationError(f"Linked H1 pilot input: {path}")
    if not stat.S_ISREG(info.st_mode):
        raise h.EvaluationError(f"H1 pilot input is not a regular file: {path}")
    return path


def archive_relative(cell, entry):
    if not re.fullmatch(r"VAH[0-9]{2}", cell) or cell in h.TEST_CELLS:
        raise h.EvaluationError(f"Unsupported H1 DEV cell: {cell}")
    relative = f"{SEGMENTS}/{cell}.npz"
    if entry["path"] != relative:
        raise h.EvaluationError(f"Unexpected H1 DEV archive path for {cell}")
    return relative


def validate_inventory(cells, conditions):
    if len(cells) != 18 or set(cells) != set(conditions):
        raise h.EvaluationError("Expected matching 18-cell H1 DEV inventories")
    for cell, entry in cells.items():
        archive_relative(cell, entry)


def load_pins():
    commit = h._git("rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip()

    def pinned(relative, digest=None):
        regular_workspace_file(relative)
        expected = h._expected_digest(digest) if digest is not None else None
        return h._committed_file(commit, relative, expected=expected, text=True)

    freeze = json.loads(pinned(h.PREFIX + "h1_freeze.json"))
    h.verify_h1_environment(freeze)
    inputs = freeze["inputs"]
    pinned(h.PREFIX + "harness.py", inputs[h.PREFIX + "harness.py"])
    pinned(SOURCE, inputs[SOURCE])
    cells = json.loads(pinned(h.P1B, inputs[h.P1B]))["evtol"]["cells"]["DEV"]
    condition_manifest = h.H1_CONDITIONS["DEV"]
    conditions = json.loads(pinned(condition_manifest, inputs[condition_manifest]))
    validate_inventory(cells, conditions)
    families = json.loads(pinned(h.FAMILY_MANIFEST, inputs[h.FAMILY_MANIFEST]))["dev_families"]

    configs, thresholds = {}, {}
    for name in DETECTORS:
        method = freeze["methods"][name]
        relative = h.PREFIX + f"frozen/h1_{name.lower()}.json"
        if method["path"] != relative:
            raise h.EvaluationError(f"Unexpected frozen path for {name}")
        config = json.loads(pinned(relative, method["sha256"]))
        if config["source"] != SOURCE or config["files"] != {SOURCE: inputs[SOURCE]}:
            raise h.EvaluationError(f"Unexpected frozen source inventory for {name}")
        configs[name] = config
        threshold = freeze["dev"]["primary_and_ablations"][name]["threshold"]["0.01"]
        thresholds[name] = h.finite_score(threshold)
    return cells, conditions, families, configs, thresholds


def clean_positions(missions):
    grid = h.h1_positions(missions, "DEV")
    eligible = [j for j in grid if h.h1_inside_envelope(missions[j].segment, ENVELOPE)]
    indices = [missions[j].index for j in eligible]
    selected = set(h.spaced_indices(indices, min(MISSIONS_PER_CELL, len(indices))))
    return [j for j in eligible if missions[j].index in selected], len(grid), len(eligible)


def time_cell(job):
    cell, entries, conditions, fit, configs, thresholds = job
    start = perf_counter()
    cpu_start = process_time()
    needed = dict.fromkeys((cell, *fit))
    paths = {}
    for name in needed:
        relative = archive_relative(name, entries[name])
        regular_workspace_file(relative)
        regular_workspace_file(f"{CONDITIONS}/{name}.conditions.json")
        paths[name] = h.checked_archive(entries[name], "evtol_segments", name)
    flight = h.load_h1_conditions({name: conditions[name] for name in needed}, "DEV")
    missions = h.load_missions(paths[cell], cell, flight[cell])
    positions, grid_size, eligible = clean_positions(missions)
    fleet = {name: h.load_missions(paths[name], name, flight[name]) for name in fit if name != cell}
    timings = {}
    for name, detector in h.h1_scorers(configs).items():
        detector_start = perf_counter()
        detector_cpu_start = process_time()
        alarms = ties = 0
        for position in positions:
            control = h.make_h1_copy(missions[position], missions[:position])
            score = h.score_copy(detector, control, fleet if name == "B2" else {}).score
            alarms += score > thresholds[name]
            ties += score == thresholds[name]
        timings[name] = {"wall_seconds": perf_counter() - detector_start,
                         "cpu_seconds": process_time() - detector_cpu_start,
                         "alarms": alarms, "threshold_ties": ties}
    return {"cell": cell, "full_grid": grid_size, "envelope_eligible": eligible,
            "envelope_exclusions": grid_size - eligible, "missions": len(positions),
            "detectors": timings, "wall_seconds": perf_counter() - start,
            "cpu_seconds": process_time() - cpu_start}


def run_pilot(role, workers):
    start = perf_counter()
    entries, conditions, families, configs, thresholds = load_pins()
    groups = h.h1_dev_groups(entries)
    cells = (sorted((*groups["fit"], *groups["calibration"])) if role == "evaluation"
             else groups["selection"])
    jobs = [(cell, entries, conditions, groups["fit"], configs, thresholds) for cell in cells]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(time_cell, jobs))
    missions = sum(row["missions"] for row in rows)
    detector_cpu = {name: math.fsum(row["detectors"][name]["cpu_seconds"] for row in rows)
                    for name in DETECTORS}
    return {"label": f"Clean DEV pilot, {role} cells, exploratory",
            "workers": workers, "cells": len(cells), "missions": missions,
            "registered_families": len(families), "registered_severities": h.SEVERITIES,
            "detectors": DETECTORS, "clean_scores": missions * len(DETECTORS),
            "wall_seconds": perf_counter() - start,
            "detector_cpu_seconds": detector_cpu, "by_cell": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", required=True, help="score clean missions")
    parser.add_argument("--cells", choices=("evaluation", "development"), default="evaluation")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if not 1 <= args.workers <= 61:
        parser.error("--workers must be between 1 and 61")
    print(json.dumps(run_pilot(args.cells, args.workers), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
