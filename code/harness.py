"""CPD evaluation. Run `python -B analysis/cpd/harness.py --help` for entry points."""

from __future__ import annotations

import argparse
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, replace
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import os
import platform
import re
import subprocess
import sys
from time import perf_counter, time_ns
from types import ModuleType
from typing import Mapping
from zipfile import ZipFile

import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = "analysis/cpd/"
P1B = PREFIX + "out/p1b_manifest.json"
FAMILY_MANIFEST = PREFIX + "redteam_h1/split_manifest.json"
H1_CONDITIONS = {split: PREFIX + f"out/h1_conditions_{split.lower()}.json" for split in ("DEV", "TEST")}
H1_FLIGHT_FIELDS = (
    "discharge_energy_wh", "discharge_charge_ah", "mean_discharge_current_a",
    "peak_discharge_current_a", "flight_duration_s", "end_discharge_voltage_v",
)
TEST_CELLS = frozenset(("VAH17", "VAH22", "VAH24", "VAH25"))
H1_RERUN_FLAG = "--allow-h1-rerun-2026-12-07"
REHEARSAL_LABEL = "REHEARSAL on DEV data; not a result"
H1_REHEARSAL_CELLS = ("VAH07", "VAH16")
SEVERITIES = (0.25, 0.5, 1.0)
H1_HOLM_BASELINES = ("B2", "B3", "B3c", "B4", "B5")
H1_METHODS = ("D1", "B1", *H1_HOLM_BASELINES)
# [amendment, round 3, DEV only, TEST unopened] Evaluate the designed fusion and gate capture hits.
H2_BASELINES = ("C1", "C2", "C3", "C4")
H2_METHODS = ("P", *H2_BASELINES)
H2_FUSION_COMPONENTS = ("P", "C1")
H2_ATTACK_TYPES = ("masquerade", "targeted fabrication")
H2_WINDOW_SECONDS = 1
H2_DEADLINE_SECONDS = 10
H2_TEST_CAPTURES = 5
H2_FALSE_ALARM_CAP = 0.03
H2_STAGE = PREFIX + "frozen/h2_round2/"
H2_REVIEW_SOURCE = PREFIX + "h2_review_methods.py"
H2_CONTINUOUS_SOURCE = PREFIX + "h2_methods.py"
H2_ROUND2_SOURCE = PREFIX + "h2_round2_methods.py"
H2_ROUND3_SOURCE = PREFIX + "h2_round3_methods.py"
H2_REQUIRED_INPUTS = (PREFIX + "h2_protocol.md", PREFIX + "harness.py", P1B,
                      H2_CONTINUOUS_SOURCE, H2_ROUND2_SOURCE, H2_REVIEW_SOURCE,
                      H2_ROUND3_SOURCE, PREFIX + "h2_round3_dev.py", PREFIX + "DESIGN.md")
H1_PRIMARY_FPR = 0.01
H1_FPRS = (H1_PRIMARY_FPR, 0.05)
H1_TEST_CLEAN_FPR_CAP = 0.03
H1_HISTORY_WINDOW = 100
H1_SELECTION_CAP = 0.015
H1_BLOCK = 10
H1_ABLATIONS = ("No condition matching", "No physics features", "No retrieval")
H1_ORIGINAL = ("D1", "B1", "B2", "B3", "B4", "B5")
H1_REQUIRED_INPUTS = (
    PREFIX + "h1_protocol.md", PREFIX + "harness.py", PREFIX + "h1_methods.py",
    PREFIX + "h1_dev.py", PREFIX + "p1b_prepare.py", PREFIX + "p1_audit.py",
    PREFIX + "selim_adapter.py", PREFIX + "selim_audit.py", PREFIX + "selim_card.md",
    P1B, FAMILY_MANIFEST, H1_CONDITIONS["DEV"],
)
H2_FPR = 0.01
ROAD_CALIBRATION = frozenset((
    "ambient_dyno_drive_benign_anomaly", "ambient_dyno_drive_extended_short",
))
# [amendment, pre-freeze review, DEV only, TEST unopened] Calibrate C2 on ambient without the benign anomaly.
H2_C2_CALIBRATION = ("ambient_dyno_drive_basic_long", "ambient_dyno_drive_extended_short")
H2_C2_REFERENCE, H2_C2_THRESHOLD = H2_C2_CALIBRATION
REPLICATES = 10_000
H1_SEED = 2026120601
H2_SEED = 2026120602
ROAD_BLOCK = 5

Segment = Mapping[str, np.ndarray]


class EvaluationError(ValueError):
    """An input or prerequisite fails the protocol."""


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rng(seed: int) -> np.random.Generator:
    return np.random.Generator(np.random.PCG64(seed))


def copy_seed(cell, mission_index, family, severity):
    key = json.dumps([cell, mission_index, family, severity], separators=(",", ":"))
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest(), "big")


def h1_dev_groups(cells):
    ordered = sorted(cells)
    return {name: tuple(ordered[index::3])
            for index, name in enumerate(("fit", "calibration", "selection"))}


def h2_dev_groups(captures):
    ambient = {name for name, entry in captures.items() if entry["type"] == "ambient"}
    if len(ambient) != 7 or not ROAD_CALIBRATION <= ambient:
        raise EvaluationError("Unexpected P1b DEV ambient split")
    return {
        "fit": tuple(sorted(ambient - ROAD_CALIBRATION)),
        "calibration": tuple(sorted(ROAD_CALIBRATION)),
        "selection": tuple(sorted(name for name, entry in captures.items()
                                  if entry["type"] == "masquerade")),
    }


def spaced_indices(indices, count):
    """Select distinct candidates closest to evenly spaced source indices."""
    if not 0 <= count <= len(indices):
        raise EvaluationError("Requested mission count exceeds the candidates")
    if count <= 1 or count == len(indices):
        return tuple(indices[:count])
    chosen = []
    lower = 0
    denominator = count - 1
    for step in range(count):
        upper = len(indices) - (count - step) + 1
        target = indices[0] * denominator + step * (indices[-1] - indices[0])
        candidate = min(range(lower, upper),
                        key=lambda i: abs(indices[i] * denominator - target))
        chosen.append(indices[candidate])
        lower = candidate + 1
    return tuple(chosen)


@dataclass(frozen=True)
class Mission:
    cell: str
    index: int
    segment: Segment
    chamber_setpoint_c: float | None = None
    flight_conditions: tuple[float | None, ...] = ()


@dataclass(frozen=True)
class H1Context:
    cell: str
    mission_index: int
    chamber_setpoint_c: float | None
    history: tuple[Mission, ...]
    fleet: Mapping[str, tuple[Mission, ...]]
    flight_conditions: tuple[float | None, ...] = ()


@dataclass(frozen=True)
class H1Copy:
    mission: Mission
    history: tuple[Mission, ...]
    family: str | None
    severity: float | None
    seed: int
    onset_index: int | None = None
    restored_channels: tuple[str, ...] = ()
    clamp_only_channels: tuple[str, ...] = ()
    clamp_affected_channels: tuple[str, ...] = ()
    targets: tuple[str, ...] = ()
    source_file: str | None = None


@dataclass(frozen=True)
class MissionScore:
    score: float
    sample_scores: np.ndarray | None = None


def checked_archive(entry, folder, name):
    relative = f"{PREFIX}derived/{folder}/{name}.npz"
    if entry["path"] != relative or not re.fullmatch(r"[\w-]+", name):
        raise EvaluationError(f"Unexpected P1b archive path for {name}")
    path = ROOT / relative
    if path.resolve() != path or file_sha256(path) != entry["sha256"]:
        raise EvaluationError(f"P1b archive integrity check failed for {name}")
    return path


def archive_metadata(path):
    with ZipFile(path) as archive:
        return json.loads(archive.read("metadata.json"))


def load_missions(path, cell, conditions=None):
    meta = archive_metadata(path)["missions"]
    if conditions is not None and list(conditions) != [m["mission_index"] for m in meta]:
        raise EvaluationError(f"Condition sidecar mission indices do not match P1b for {cell}")
    with np.load(path, allow_pickle=False) as data:
        arrays = {key: data[key] for key in ("t", "V", "I", "T")}
        arrays["I"] = arrays["I"] / 1000
        phase = data["phase"]
        if not np.isin(phase, (0, 1, 2)).all():
            raise EvaluationError(f"Unknown phase code for {cell}")
        arrays["phase"] = np.where(phase == 0, "rest_post_landing", "charge")
        arrays["charge_phase"] = phase
    for values in arrays.values():
        values.flags.writeable = False
    return tuple(
        Mission(cell, m["mission_index"],
                {key: values[m["offset"]:m["offset"] + m["sample_count"]]
                 for key, values in arrays.items()}, m["chamber_setpoint_c"],
                conditions[m["mission_index"]] if conditions is not None else ())
        for m in meta if m["eligible"]
    )


def load_h1_conditions(entries, split, *, folder=None):
    if folder is None:
        folder = HERE / "derived" / ("evtol_conditions" if split == "DEV" else "evtol_segments_test")
    fields = ("mission_index", *H1_FLIGHT_FIELDS, "rest_start_temperature_c",
              "rest_start_voltage_v", "chamber_setpoint_c")
    conditions = {}
    for cell, entry in entries.items():
        if not re.fullmatch(r"VAH\d{2}", cell):
            raise EvaluationError(f"Unexpected condition sidecar cell {cell}")
        path = folder / f"{cell}.conditions.json"
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != entry["sha256"]:
            raise EvaluationError(f"Condition sidecar integrity check failed for {cell}")
        content = json.loads(payload)
        rows = content["rows"]
        if (tuple(content["fields"]) != fields or len(rows) != entry["mission_count"]
                or any(len(row) != len(fields) or row[0] != i for i, row in enumerate(rows, 1))):
            raise EvaluationError(f"Invalid condition sidecar rows for {cell}")
        # The recorded clean rest-start values never enter detector metadata.
        conditions[cell] = {row[0]: tuple(row[1:1 + len(H1_FLIGHT_FIELDS)]) for row in rows}
    return conditions


def _load_evtol(manifest, split, conditions=None, *, rehearsal_cells=None):
    entries = manifest["evtol"]["cells"][split]
    if split == "TEST":
        if set(entries) != TEST_CELLS:
            raise EvaluationError("Unexpected TEST cell split")
        folder = "evtol_segments_test"
    else:
        if len(entries) != 18 or TEST_CELLS.intersection(entries):
            raise EvaluationError("Unexpected DEV cell split")
        folder = "evtol_segments"
        if rehearsal_cells is not None:
            entries = {cell: entries[cell] for cell in rehearsal_cells}
    if conditions is not None and set(conditions) != set(entries):
        raise EvaluationError(f"Condition sidecar cells differ from P1b {split}")
    return {cell: load_missions(checked_archive(entry, folder, cell), cell,
                                None if conditions is None else conditions[cell])
            for cell, entry in sorted(entries.items())}


def h1_inside_envelope(segment, envelope):
    return all(np.all((segment[key] >= lower) & (segment[key] <= upper))
               for key, (lower, upper) in envelope.items())


def make_h1_copy(mission, history, family=None, severity=None, attack=None, *, envelope=None, restore=True):
    seed = copy_seed(mission.cell, mission.index, family, severity)
    if attack is None:
        clean = {key: values.view() for key, values in mission.segment.items()}
        for values in clean.values():
            values.flags.writeable = False
        return H1Copy(replace(mission, segment=clean), history, family, severity, seed)
    inputs = {key: values.copy() for key, values in mission.segment.items()}
    inputs["history"] = [dict(past.segment) for past in reversed(history[-50:])]
    output, metadata = attack(inputs, rng(seed), severity)
    targets = set(metadata["channels"])
    if not targets <= {"V", "I", "T"}:
        raise EvaluationError(f"Unexpected attack target channels for {family}: {targets}")
    segment, restored, clamp_only, clamp_affected = {}, [], [], []
    for key, clean in mission.segment.items():
        values = np.asarray(output[key])
        if values.shape != clean.shape:
            raise EvaluationError(f"Attack changed {key} shape for {family}")
        changed = values.dtype != clean.dtype or values.tobytes() != clean.tobytes()
        if changed and envelope is not None and key in envelope:
            lower, upper = envelope[key]
            bound_hit = (values != clean) & ((values == lower) | (values == upper))
            if bound_hit.any():
                clamp_affected.append(key)
            outside_to_bound = ((clean < lower) & (values == lower)) | ((clean > upper) & (values == upper))
            if (key not in targets and outside_to_bound.any()
                    and values.dtype == clean.dtype and np.where(outside_to_bound, clean, values).tobytes() == clean.tobytes()):
                clamp_only.append(key)
        if key in targets or (not restore and key in {"V", "I", "T"}):
            segment[key] = values
            continue
        if changed:
            restored.append(key)
        segment[key] = clean.view()
    n = len(mission.segment["t"])
    onset = metadata["onset_index"]
    if (any(values.shape != (n,) for values in segment.values())
            or not isinstance(onset, (int, np.integer)) or not 0 <= onset < n
            or metadata["family"] != family
            or not np.array_equal(segment["t"], mission.segment["t"], equal_nan=True)
            or not np.array_equal(segment["phase"], mission.segment["phase"])):
        raise EvaluationError(f"Attack copy contract failed for {mission.cell}/{mission.index}/{family}")
    for values in segment.values():
        values.flags.writeable = False
    return H1Copy(replace(mission, segment=segment), history, family, severity, seed, int(onset), tuple(restored),
                  tuple(key for key in clamp_only if key in restored), tuple(clamp_affected), tuple(sorted(targets)),
                  metadata.get("params", {}).get("source_file"))


def h1_positions(missions, split, scenario="main", population="full"):
    if split not in ("DEV", "TEST") or scenario not in ("main", "contaminated", "cold"):
        raise EvaluationError("Unknown H1 split or scenario")
    if population not in ("full", "envelope", "original"):
        raise EvaluationError("Unknown H1 population")
    indices = [m.index for m in missions]
    if any(a >= b for a, b in zip(indices, indices[1:])):
        raise EvaluationError("H1 missions must be in strictly increasing source order")
    if scenario == "cold":
        return range(5, min(20, len(indices)))
    minimum = 20 if population == "original" else H1_HISTORY_WINDOW
    candidates = indices[minimum:]
    if not candidates:
        raise EvaluationError("An H1 cell has no evaluation candidates")
    if split == "DEV":
        count = 100 if population == "original" else min(100, len(candidates))
    else:
        count = min(150, len(candidates))
    selected = set(spaced_indices(candidates, count))
    return [j for j in range(minimum, len(indices)) if indices[j] in selected]


def iter_h1_copies(missions, families, *, split, scenario="main", population="full", envelope=None, restore=True):
    """Stream one cell's copies using all earlier eligible missions for context."""
    if population == "envelope" and envelope is None:
        raise EvaluationError("Missing H1 envelope")
    for position in h1_positions(missions, split, scenario, population):
        mission = missions[position]
        if population == "envelope" and not h1_inside_envelope(mission.segment, envelope):
            continue
        clean_history = missions[:position]
        yield make_h1_copy(mission, clean_history)
        for family, transform in sorted(families.items()):
            for severity in SEVERITIES:
                a2 = restore.get(family, True) if isinstance(restore, dict) else restore
                copy = make_h1_copy(mission, clean_history, family, severity, transform,
                                    envelope=envelope, restore=a2)
                if scenario == "contaminated":
                    boundary = position - 5
                    contaminated = tuple(
                        make_h1_copy(missions[i], missions[:i], family, severity, transform,
                                     envelope=envelope, restore=a2).mission
                        for i in range(boundary, position)
                    )
                    copy = replace(copy, history=clean_history[:boundary] + contaminated)
                yield copy


def source_namespace(source, filename):
    name = f"_cpd_{Path(filename).stem}_{hashlib.sha256(source).hexdigest()}"
    module = ModuleType(name)
    module.__file__ = str(filename)
    sys.modules[name] = module
    try:
        exec(compile(source, str(filename), "exec"), module.__dict__)
    except BaseException:
        del sys.modules[name]
        raise
    return module.__dict__


def _attack_families(manifest, split, *, include_envelope=False, rehearsal_source=None):
    if split == "DEV":
        path = HERE / "redteam_h1" / "attacks_dev.py"
        expected = manifest["dev_module_sha256"]
    elif rehearsal_source is None:
        path = HERE / "redteam_h1" / "sealed" / "attacks.py"
        expected = manifest["sealed_sha256"]["attacks.py"]
    else:
        path = "synthetic_dev_families.py"
        expected = manifest["sealed_sha256"]["attacks.py"]
    source = path.read_bytes() if rehearsal_source is None else rehearsal_source
    if hashlib.sha256(source).hexdigest() != expected:
        raise EvaluationError("Attack module does not match its family manifest")
    module = source_namespace(source, path)
    families = module["FAMILIES"]
    inventory = set(manifest["dev_families"])
    if split == "TEST":
        selected = manifest["test_families"]
        inventory.update(selected)
        if len(families) != 14 or set(families) != inventory:
            raise EvaluationError("Unexpected family inventory")
        if include_envelope:
            raise EvaluationError("Use the declared DEV envelope")
        return {name: families[name] for name in selected}
    if len(families) != 7 or set(families) != inventory:
        raise EvaluationError("Unexpected family inventory")
    if include_envelope:
        return families, {key: (module[f"{key}_MIN"], module[f"{key}_MAX"]) for key in "VIT"}
    return families


def score_copy(detector, copy, fleet):
    mission = copy.mission
    context = H1Context(mission.cell, mission.index, mission.chamber_setpoint_c,
                        copy.history, fleet, mission.flight_conditions)
    result = detector(mission.segment, context)
    if isinstance(result, tuple):
        result = MissionScore(*result)
    elif not isinstance(result, MissionScore):
        result = MissionScore(float(result))
    trace = result.sample_scores
    if trace is not None:
        trace = np.asarray(trace, dtype=float)
        if trace.shape != mission.segment["t"].shape or not np.isfinite(trace).all():
            raise EvaluationError("Causal score trace must have one finite score per sample")
    return MissionScore(finite_score(result.score), trace)


def finite_score(score):
    score = float(score)
    if not math.isfinite(score):
        raise EvaluationError("A detector returned a nonfinite score")
    return score


@dataclass(frozen=True)
class RoadWindow:
    second: int
    frame_t: np.ndarray
    frame_id: np.ndarray
    # CAN ID -> (absolute elapsed frame times, DBC names, decoded rows).
    signals: Mapping[int, tuple[np.ndarray, tuple[str, ...], np.ndarray]]


def road_windows(frame_t, frame_id, frame_label, signals):
    if (not len(frame_t) or len(frame_t) != len(frame_id) or len(frame_t) != len(frame_label)
            or not np.isfinite(frame_t).all() or frame_t[0] < 0
            or (frame_t[1:] < frame_t[:-1]).any() or not np.isin(frame_label, (0, 1)).all()):
        raise EvaluationError("Invalid ROAD frame time base or labels")
    bins = np.arange(math.floor(frame_t[-1] / H2_WINDOW_SECONDS) + 2) * H2_WINDOW_SECONDS
    boundaries = np.searchsorted(frame_t, bins, side="left")
    by_id = {
        can_id: (ordinals, names, values, np.searchsorted(ordinals, boundaries))
        for can_id, (ordinals, names, values) in signals.items()
    }
    for second, (start, end) in enumerate(zip(boundaries, boundaries[1:])):
        window_signals = {}
        for can_id, (ordinals, names, values, offsets) in by_id.items():
            low, high = offsets[second:second + 2]
            if high > low:
                window_signals[can_id] = (frame_t[ordinals[low:high]], names, values[low:high])
        yield (RoadWindow(second, frame_t[start:end], frame_id[start:end], window_signals),
               bool(frame_label[start:end].any()))


# [amendment, pre-freeze review, DEV only, TEST unopened] Retain the exact labelled onset for evaluation.
def _road_frames(path):
    metadata = archive_metadata(path)
    with np.load(path, allow_pickle=False) as data:
        signals = {
            info["can_id"]: (data[key + "_frame"], tuple(info["signals"]), data[key + "_values"])
            for key, info in metadata["signals_by_id"].items()
        }
        frame_t, frame_id, frame_label = (data[key] for key in ("frame_t", "frame_id", "frame_label"))
    for values in (frame_t, frame_id, frame_label, *(row[2] for row in signals.values())):
        values.flags.writeable = False
    return frame_t, frame_id, frame_label, signals


def load_road_windows(path):
    yield from road_windows(*_road_frames(path))


def calibrate_threshold(clean_scores, target_fpr):
    scores = np.asarray(clean_scores, dtype=float)
    if scores.ndim != 1 or not scores.size or not np.isfinite(scores).all() or not 0 <= target_fpr < 1:
        raise EvaluationError("Calibration needs finite clean scores and an FPR in [0, 1)")
    allowed = math.floor(len(scores) * Fraction(str(target_fpr)))
    index = len(scores) - allowed - 1
    return float(np.partition(scores, index)[index])


def auroc(scores, labels):
    """Probability a positive outranks a negative, with half credit for ties."""
    scores = np.asarray(scores, dtype=float)
    labels = np.asarray(labels, dtype=bool)
    if scores.shape != labels.shape or not np.isfinite(scores).all():
        raise EvaluationError("Invalid AUROC inputs")
    positives = scores[labels]
    negatives = np.sort(scores[~labels])
    if not len(positives) or not len(negatives):
        return None
    left = np.searchsorted(negatives, positives, side="left")
    right = np.searchsorted(negatives, positives, side="right")
    return float(np.mean((left + right) / (2 * len(negatives))))


def rate(flags):
    return float(np.mean(flags)) if len(flags) else None


def h1_delay(result, onset, sample_count, threshold):
    if result.sample_scores is None:
        return sample_count - 1 - onset if result.score > threshold else None
    above = result.sample_scores > threshold
    crossings = np.flatnonzero((above & ~np.r_[False, above[:-1]])[onset:])
    return int(crossings[0]) if len(crossings) else None


def h2_delays(flags, labels):
    edges = np.flatnonzero(np.diff(np.r_[False, labels, False]))
    delays = []
    for start, end in edges.reshape(-1, 2):
        crossings = np.flatnonzero(flags[start:end])
        delays.append(int(crossings[0]) if len(crossings) else None)
    return delays


def delay_summary(values):
    observed = [value for value in values if value is not None]
    return {"observed": observed, "misses": len(values) - len(observed)}


def mission_bootstrap(strata, *, replicates=REPLICATES, seed=H1_SEED):
    """Each matrix row is one mission's vector of paired family-mean differences."""
    strata = [np.asarray(stratum, dtype=float) for stratum in strata]
    total = sum(len(stratum) for stratum in strata)
    if not total or any(stratum.ndim != 2 or not len(stratum) for stratum in strata):
        raise EvaluationError("Mission bootstrap needs a nonempty matrix for each cell")
    generator = rng(seed)
    draws = np.zeros((replicates, strata[0].shape[1]))
    for stratum in strata:
        for start in range(0, replicates, 128):
            batch = draws[start:start + 128]
            indices = generator.integers(len(stratum), size=(len(batch), len(stratum)))
            batch += stratum[indices].sum(axis=1)
    return draws / total


def moving_block_bootstrap(captures, *, block=ROAD_BLOCK, replicates=REPLICATES, seed=H2_SEED):
    """Each capture supplies paired flag differences and a window label vector."""
    if block < 1 or not captures or not any(np.any(labels) for _, labels in captures):
        raise EvaluationError("Block bootstrap needs captures with positive windows")
    data = []
    width = captures[0][0].shape[1]
    for differences, labels in captures:
        n = len(labels)
        if not n or differences.shape != (n, width):
            raise EvaluationError("Window differences and labels do not align")
        size = min(block, n)
        lengths = np.minimum(size, n - np.arange(0, n, size))
        values = np.column_stack((labels, differences * labels[:, None]))
        cumulative = np.vstack((np.zeros(width + 1, dtype=int), np.cumsum(values, axis=0)))
        data.append((n, size, lengths, cumulative))
    generator = rng(seed)
    draws = np.empty((replicates, width))
    filled = 0
    while filled < replicates:
        batch = min(256, replicates - filled)
        totals = np.zeros((batch, width + 1), dtype=int)
        for n, size, lengths, cumulative in data:
            starts = generator.integers(n - size + 1, size=(batch, len(lengths)))
            totals += (cumulative[starts + lengths] - cumulative[starts]).sum(axis=1)
        valid = totals[totals[:, 0] > 0]
        draws[filled:filled + len(valid)] = valid[:, 1:] / valid[:, :1]
        filled += len(valid)
    return draws


def holm_adjust(p_values):
    p_values = np.asarray(p_values, dtype=float)
    order = np.argsort(p_values, kind="stable")
    adjusted = np.empty(len(order))
    adjusted[order] = np.minimum(1, np.maximum.accumulate(p_values[order] * np.arange(len(order), 0, -1)))
    return adjusted


def comparison_report(estimates, draws, baselines, clean_fpr, cap, *, alpha=0.05):
    """Invert the all-reject Holm test for a common lower margin."""
    replicates, count = draws.shape
    if len(baselines) != count or not count or not replicates:
        raise EvaluationError("Bootstrap draws must cover every comparison")
    raw_p = (1 + (draws <= 0).sum(axis=0)) / (replicates + 1)
    adjusted = holm_adjust(raw_p)
    intervals = np.quantile(draws, (alpha / 2, 1 - alpha / 2), axis=0)
    ordered_draws = np.sort(draws, axis=0)
    cutoffs = []
    for rank in range(count):
        budget = Fraction(str(alpha)) * (replicates + 1) / (count - rank)
        if budget < 1:
            raise EvaluationError("Too few bootstrap replicates for Holm inversion")
        # At this rank at least rank + 1 comparisons must reject the margin.
        individual = ordered_draws[math.floor(budget) - 1]
        cutoffs.append(np.sort(individual)[-(rank + 1)])
    lower = float(min(cutoffs))
    return {
        "comparisons": {
            name: {
                "difference": float(estimates[i]),
                "interval_95": intervals[:, i].tolist(),
                "holm_adjusted_p": float(adjusted[i]),
                "holm_adjusted_lower_95": lower,
            }
            for i, name in enumerate(baselines)
        },
        "supported": lower > 0 and clean_fpr <= cap,
    }


@dataclass(frozen=True)
class H1Row:
    cell: str
    mission_index: int
    family: str | None
    severity: float | None
    scores: Mapping[str, float]
    delays: Mapping[str, Mapping[float, int | None]]
    targets: tuple[str, ...] = ()


def h1_calibration(missions_by_cell, detectors, fleet):
    scores = defaultdict(list)
    for cell, missions in missions_by_cell.items():
        other_cells = {name: past for name, past in fleet.items() if name != cell}
        for copy in iter_h1_copies(missions, {}, split="DEV"):
            for name, detector in detectors.items():
                scores[name].append(score_copy(detector, copy, other_cells if name == "B2" else {}).score)
    return {
        name: {fpr: calibrate_threshold(scores[name], fpr) for fpr in H1_FPRS}
        for name in detectors
    }


def score_h1(missions_by_cell, families, detectors, thresholds, fleet, *, split, scenario="main",
             population="full", envelope=None, restore=True, audit=None):
    rows = []
    for cell, missions in missions_by_cell.items():
        other_cells = {name: past for name, past in fleet.items() if name != cell}
        for copy in iter_h1_copies(missions, families, split=split, scenario=scenario, population=population,
                                   envelope=envelope, restore=restore):
            scores, delays = {}, {}
            for name, detector in detectors.items():
                result = score_copy(detector, copy, other_cells if name == "B2" else {})
                scores[name] = result.score
                if copy.onset_index is not None and result.sample_scores is not None:
                    delays[name] = {
                        fpr: h1_delay(result, copy.onset_index, len(copy.mission.segment["t"]), threshold)
                        for fpr, threshold in thresholds[name].items()
                    }
            if audit is not None and copy.family is not None:
                h1_copy_audit(audit, copy)
            rows.append(H1Row(cell, copy.mission.index, copy.family, copy.severity, scores, delays, copy.targets))
    return rows


def h1_copy_audit(audit, copy):
    entry = audit.setdefault(copy.family, dict(copies=0, clamp_affected=0, clamp_only=0, substantive=0,
                                               clamp_by_channel={}, restored_by_channel={}))
    entry["copies"] += 1
    entry["clamp_affected"] += bool(copy.clamp_affected_channels)
    substantive = set(copy.restored_channels) - set(copy.clamp_only_channels)
    entry["clamp_only"] += bool(copy.restored_channels) and not substantive
    entry["substantive"] += bool(substantive)
    for key, channels in (("clamp_by_channel", copy.clamp_affected_channels),
                          ("restored_by_channel", copy.restored_channels)):
        for channel in channels:
            entry[key][channel] = entry[key].get(channel, 0) + 1


def h1_population_counts(missions, split, envelope):
    positions = h1_positions(missions, split)
    outside = sum(not h1_inside_envelope(missions[j].segment, envelope) for j in positions)
    removed = min(len(missions), H1_HISTORY_WINDOW) - min(len(missions), 20)
    return {"eligible": len(missions), "history_excluded": min(len(missions), H1_HISTORY_WINDOW),
            "additional_history_excluded_vs_p2": removed, "sampled": len(positions),
            "envelope_excluded": outside, "envelope_excluded_fraction": outside / len(positions),
            "evaluated": len(positions) - outside}


def partial_auroc(clean, attacked, limit=.02):
    """Tie-aware ROC integral with McClish standardization."""
    clean = np.sort(clean)
    attacked = np.asarray(attacked)
    if not len(clean) or not attacked.size:
        raise EvaluationError("Partial AUROC requires both classes")
    # Only clean-score ties can create horizontal ROC segments.
    top = clean[max(0, len(clean) - math.ceil(limit * len(clean)) - 1):]
    levels = np.unique(top)
    left = np.searchsorted(clean, levels, side="left")
    right = np.searchsorted(clean, levels, side="right")
    x0, x1 = 1 - right / len(clean), 1 - left / len(clean)
    use = x0 < limit
    levels, x0, x1 = levels[use], x0[use], x1[use]
    positives = attacked.reshape(-1)
    greater = np.count_nonzero(positives[:, None] > levels, axis=0) / positives.size
    equal = np.count_nonzero(positives[:, None] == levels, axis=0) / positives.size
    width = np.minimum(x1, limit) - x0
    area = np.sum(width * (greater + .5 * equal * width / (x1 - x0)))
    return float(.5 * (1 + (area - .5 * limit ** 2) / (limit - .5 * limit ** 2)))


def h1_endpoints(rows, thresholds, families):
    clean = [r for r in rows if r.family is None]
    attacked = [r for r in rows if r.family is not None]
    groups = {family: {severity: [r for r in attacked if (r.family, r.severity) == (family, severity)]
                       for severity in SEVERITIES} for family in sorted(families)}
    if not clean or any(not subset for by_severity in groups.values() for subset in by_severity.values()):
        raise EvaluationError("Incomplete H1 copy grid")
    report = {}
    for name, method_thresholds in thresholds.items():
        clean_scores = [r.scores[name] for r in clean]
        matched = calibrate_threshold(clean_scores, .01)
        tpr = {
            fpr: {family: {severity: rate([r.scores[name] > limit for r in subset])
                           for severity, subset in by_severity.items()}
                  for family, by_severity in groups.items()}
            for fpr, limit in method_thresholds.items()
        }

        def auc(subset):
            scores = clean_scores + [r.scores[name] for r in subset]
            return auroc(scores, [False] * len(clean_scores) + [True] * len(subset))

        per_cell = {cell: {fpr: rate([r.scores[name] > limit for r in clean if r.cell == cell])
                           for fpr, limit in method_thresholds.items()} for cell in sorted({r.cell for r in clean})}
        report[name] = {
            "threshold": method_thresholds,
            "clean_fpr": {fpr: rate([score > limit for score in clean_scores])
                          for fpr, limit in method_thresholds.items()},
            "macro_tpr_at_severity_0.5": {
                fpr: float(np.mean([by_severity[0.5] for by_severity in by_family.values()]))
                for fpr, by_family in tpr.items()
            },
            "tpr": tpr,
            "per_cell_clean_fpr": per_cell,
            "fpr_matched": {
                "threshold": matched, "clean_fpr": rate([score > matched for score in clean_scores]),
                "macro_tpr": rate([r.scores[name] > matched for r in attacked if r.severity == .5]),
                "standardized_pauroc_at_2pct": partial_auroc(clean_scores, [r.scores[name] for r in attacked
                                                                           if r.severity == .5]),
            },
            "auroc": auc(attacked),
            "auroc_by_family": {family: {severity: auc(subset) for severity, subset in by_severity.items()}
                                for family, by_severity in groups.items()},
            "delay_samples": {
                fpr: delay_summary([r.delays[name][fpr] for r in attacked if name in r.delays])
                for fpr in method_thresholds
            } if any(name in r.delays for r in attacked) else {},
        }
        channels = h1_family_channels(attacked)
        report[name]["by_channel"] = {
            fpr: {channel: {severity: rate([by_family[f][severity] for f in members])
                            for severity in SEVERITIES} for channel, members in channels.items()}
            for fpr, by_family in tpr.items()
        }
    return report


def h1_family_channels(rows):
    targets = defaultdict(set)
    for row in rows:
        if row.family is not None:
            targets[row.family].update(row.targets)
    # Mixed families enter both groups because they target both types of telemetry.
    return {"V/I": sorted(f for f, keys in targets.items() if keys & {"V", "I"}),
            "T": sorted(f for f, keys in targets.items() if "T" in keys)}


def h1_primary(rows, thresholds, families, clean_fpr, *, replicates=REPLICATES,
               fpr=H1_PRIMARY_FPR, cap=H1_TEST_CLEAN_FPR_CAP, baselines=H1_HOLM_BASELINES, block=None):
    primary = defaultdict(dict)
    for row in rows:
        if row.severity == 0.5:
            key = (row.cell, row.mission_index)
            if row.family in primary[key]:
                raise EvaluationError(f"Duplicate H1 primary copy for {key}/{row.family}")
            primary[key][row.family] = row
    clean_keys = {(row.cell, row.mission_index) for row in rows if row.family is None}
    if set(primary) != clean_keys or any(set(by_family) != set(families)
                                        for by_family in primary.values()):
        raise EvaluationError("H1 primary copies are not paired")
    by_cell = defaultdict(list)
    contrasts = ("B1", *baselines)
    family_order = sorted(families)
    family_differences = []
    for (cell, _), paired in sorted(primary.items()):
        hits = np.array([[paired[family].scores[name] > thresholds[name][fpr] for name in ("D1", *contrasts)]
                         for family in family_order], dtype=int)
        differences = hits[:, :1] - hits[:, 1:]
        family_differences.append(differences)
        by_cell[cell].append(differences.sum(axis=0))
    strata = [np.asarray(missions) for missions in by_cell.values()]
    family_count = len(families)
    overall = np.concatenate(strata).mean(axis=0) / family_count
    paired = np.concatenate(strata)[:, 1:]
    boot = np.vstack([paired[indices].mean(axis=1)
                      for indices in h1_bootstrap_indices([len(s) for s in strata], replicates, block)])
    result = comparison_report(overall[1:], boot / family_count, baselines, clean_fpr, cap)
    result["clean_fpr"] = clean_fpr
    result["fpr_cap_passed"] = clean_fpr <= cap
    result["per_cell"] = {
        cell: {name: {"difference": float(value), "direction": int(np.sign(value))}
               for name, value in zip(contrasts, stratum.mean(axis=0) / family_count)}
        for cell, stratum in zip(by_cell, strata)
    }
    by_family = np.mean(family_differences, axis=0)
    channels = h1_family_channels(rows)
    by_channel = {name: np.mean(by_family[[family_order.index(f) for f in members]], axis=0)
                  for name, members in channels.items() if members}
    for label, estimates in (("family", dict(zip(family_order, by_family))), ("channel", by_channel)):
        result[f"per_{label}"] = {
            key: {name: {"difference": float(x), "direction": int(np.sign(x))}
                  for name, x in zip(contrasts, values)} for key, values in estimates.items()
        }
    result["sign_counts"] = {
        axis: {name: {label: sum(effects[name]["direction"] == sign for effects in result[f"per_{axis}"].values())
                      for label, sign in (("positive", 1), ("zero", 0), ("negative", -1))}
               for name in contrasts} for axis in ("cell", "family", "channel")
    }
    return result


def h1_bootstrap_indices(sizes, replicates, block=None):
    generator = rng(H1_SEED)
    for start in range(0, replicates, 128):
        batch = min(128, replicates - start)
        samples, offset = [], 0
        for n in sizes:
            if block is None:
                draws = generator.integers(n, size=(batch, n))
            else:
                width = min(n, block)
                starts = generator.integers(n - width + 1, size=(batch, math.ceil(n / width)))
                draws = (starts[..., None] + np.arange(width)).reshape(batch, -1)[:, :n]
            samples.append(draws + offset)
            offset += n
        yield np.concatenate(samples, axis=1)


def h1_secondary(rows, families, *, replicates=REPLICATES, block=None):
    names = ("D1", *H1_HOLM_BASELINES)
    grid = defaultdict(dict)
    for r in rows:
        if r.severity in (None, .5):
            grid[r.cell, r.mission_index][r.family] = [r.scores[name] for name in names]
    cells = defaultdict(int)
    clean, attacked = [], []
    for (cell, _), copies in sorted(grid.items()):
        cells[cell] += 1
        clean.append(copies[None])
        attacked.append([copies[family] for family in sorted(families)])
    clean, attacked = np.asarray(clean), np.asarray(attacked)

    def effects(indices):
        c, a = clean[indices], attacked[indices]
        matched, partial = [], []
        for i in range(len(names)):
            threshold = calibrate_threshold(c[:, i], .01)
            matched.append(np.mean(a[:, :, i] > threshold))
            partial.append(partial_auroc(c[:, i], a[:, :, i]))
        matched, partial = np.asarray(matched), np.asarray(partial)
        return np.stack((matched[0] - matched[1:], partial[0] - partial[1:]))

    estimates = effects(np.arange(len(clean)))
    draws = np.stack([effects(draw) for batch in h1_bootstrap_indices(list(cells.values()), replicates, block)
                      for draw in batch], axis=1)
    return {key: comparison_report(estimates[j], draws[j], H1_HOLM_BASELINES, 0., 1.)
            for j, key in enumerate(("fpr_matched", "standardized_pauroc"))}


def h1_decision(rows, thresholds, families, endpoints, *, replicates=REPLICATES, block=None):
    primary = h1_primary(rows, thresholds, families, endpoints["D1"]["clean_fpr"][.01], replicates=replicates,
                         block=block)
    secondary = h1_secondary(rows, families, replicates=replicates, block=block)
    matched = secondary["fpr_matched"]["comparisons"]
    agrees = {name: bool(np.sign(primary["comparisons"][name]["difference"])
                         == np.sign(matched[name]["difference"])) for name in H1_HOLM_BASELINES}
    primary["fpr_matched_sign_agreement"] = agrees
    primary["supported"] = primary["supported"] and all(agrees.values())
    return primary, secondary


@dataclass(frozen=True)
class RoadScores:
    kind: str
    labels: np.ndarray
    scores: Mapping[str, np.ndarray]
    onset_seconds: float | None = None
    attacked_duration_seconds: float | None = None


def _score_road(captures, factories, *, split):
    folder = "road_test" if split == "TEST" else "road"
    result = {}
    for name, entry in sorted(captures.items()):
        detectors = {method: factory() for method, factory in factories.items()}
        labels, scores = [], {method: [] for method in detectors}
        path = checked_archive(entry, folder, name)
        frames = _road_frames(path)
        positive_times = frames[0][frames[2] == 1]
        onset = float(positive_times[0]) if len(positive_times) else None
        duration = float(positive_times[-1] - onset) if len(positive_times) else None
        for window, label in road_windows(*frames):
            labels.append(label)
            for method, detector in detectors.items():
                scores[method].append(finite_score(detector(window)))
        label_array = np.array(labels, dtype=bool)
        if (entry["type"] == "ambient") == label_array.any():
            raise EvaluationError(f"Unexpected labels for ROAD capture {name}")
        result[name] = RoadScores(entry["type"], label_array,
                                  {method: np.array(values) for method, values in scores.items()}, onset, duration)
    return result


def h2_calibration(calibration, methods):
    if any(record.kind != "ambient" or record.labels.any() for record in calibration.values()):
        raise EvaluationError("H2 calibration requires ambient-only windows")
    return {
        method: calibrate_threshold(np.concatenate([record.scores[method]
                                                   for record in calibration.values()]), H2_FPR)
        for method in methods
    }


def h2_endpoints(captures, thresholds, *, ambient_by_method=None, exclude_unscorable=False):
    by_kind = defaultdict(list)
    for capture in captures.values():
        by_kind[capture.kind].append(capture)
    report = {}
    for method, limit in thresholds.items():
        def summarize(records):
            scorable = [not exclude_unscorable or h2_scorable(record) for record in records]
            masks = [np.ones_like(record.labels) if eligible else ~record.labels
                     for record, eligible in zip(records, scorable)]
            labels = np.concatenate([record.labels[mask] for record, mask in zip(records, masks)])
            scores = np.concatenate([record.scores[method][mask] for record, mask in zip(records, masks)])
            flags = scores > limit
            delays = [delay for record, eligible in zip(records, scorable) if eligible
                      for delay in h2_delays(record.scores[method] > limit, record.labels)]
            return {"positive_windows": int(labels.sum()), "negative_windows": int((~labels).sum()),
                    "unscorable_captures": scorable.count(False), "tpr": rate(flags[labels]), "fpr": rate(flags[~labels]),
                    "auroc": auroc(scores, labels), "delay_seconds": delay_summary(delays)}

        by_type = {kind: summarize(records) for kind, records in by_kind.items()}
        if ambient_by_method is not None:
            by_type["ambient"] = summarize([captures[name] for name in ambient_by_method[method]])
        report[method] = {
            "threshold": limit,
            "by_type": by_type,
            "by_capture": {name: summarize([record]) for name, record in captures.items()},
        }
    return report


def h2_first_close(labels, onset, duration):
    if onset is None or not math.isfinite(onset) or onset < 0:
        raise EvaluationError("H2 attack capture lacks a valid onset")
    if duration is None or not math.isfinite(duration) or duration < 0:
        raise EvaluationError("H2 attack capture lacks a valid labelled duration")
    first = math.floor(onset / H2_WINDOW_SECONDS)
    if first >= len(labels) or not labels[first] or labels[:first].any():
        raise EvaluationError("H2 attack onset and window labels disagree")
    return (first + 1) * H2_WINDOW_SECONDS


def h2_scorable(capture):
    if capture.kind == "ambient":
        return True
    close = h2_first_close(capture.labels, capture.onset_seconds, capture.attacked_duration_seconds)
    return close - capture.onset_seconds <= capture.attacked_duration_seconds


def h2_capture_delay(flags, labels, onset, duration):
    h2_first_close(labels, onset, duration)
    closes = (np.flatnonzero(flags & labels) + 1) * H2_WINDOW_SECONDS
    delays = closes - onset
    eligible = delays[(delays >= 0) & (delays <= min(H2_DEADLINE_SECONDS, duration))]
    return float(eligible[0]) if len(eligible) else None


def h2_false_alarm_gate(captures, thresholds, ambient_by_method=None):
    """Pool clean windows across attack types and report both false-alarm checks."""
    attacks = [row for row in captures.values() if row.kind in H2_ATTACK_TYPES]
    ambient = tuple(name for name, row in captures.items() if row.kind == "ambient")
    gate = {}
    for method, limit in thresholds.items():
        names = ambient if ambient_by_method is None else ambient_by_method[method]
        clean = [captures[name].scores[method] for name in names]
        ambient_flags = np.concatenate(clean) > limit if clean else np.empty(0, dtype=bool)
        attack_flags = (np.concatenate([row.scores[method][~row.labels] for row in attacks]) > limit
                        if attacks else np.empty(0, dtype=bool))
        ambient_fpr = rate(ambient_flags)
        within_fpr = rate(attack_flags)
        ambient_pass = ambient_fpr is not None and ambient_fpr <= H2_FALSE_ALARM_CAP
        within_pass = within_fpr is not None and within_fpr <= H2_FALSE_ALARM_CAP
        gate[method] = {"ambient_fpr": ambient_fpr, "ambient_negative_windows": len(ambient_flags),
                        "within_capture_fpr": within_fpr, "within_capture_negative_windows": len(attack_flags),
                        "ambient_pass": ambient_pass, "within_capture_pass": within_pass,
                        "passed": ambient_pass and within_pass}
    return gate


def h2_capture_results(captures, thresholds, *, ambient_by_method=None):
    gate = h2_false_alarm_gate(captures, thresholds, ambient_by_method)
    table = {}
    counts = {}
    for kind in H2_ATTACK_TYPES:
        rows = {}
        for name, capture in captures.items():
            if capture.kind != kind:
                continue
            scorable = h2_scorable(capture)
            delays = {method: h2_capture_delay(capture.scores[method] > limit, capture.labels,
                                               capture.onset_seconds, capture.attacked_duration_seconds)
                      if scorable else None
                      for method, limit in thresholds.items()}
            rows[name] = {"onset_seconds": capture.onset_seconds,
                          "attacked_duration_seconds": capture.attacked_duration_seconds,
                          "deadline_seconds": min(H2_DEADLINE_SECONDS, capture.attacked_duration_seconds),
                          "scorable": scorable,
                          "methods": {
                method: {"detected": (delay is not None and gate[method]["passed"]) if scorable else None,
                         "alarm_delay_seconds": delay if gate[method]["passed"] else None,
                         "ungated_alarm_delay_seconds": delay}
                for method, delay in delays.items()}}
        table[kind] = rows
        scorable_rows = [row for row in rows.values() if row["scorable"]]
        counts[kind] = {"total": len(scorable_rows), "unscorable": len(rows) - len(scorable_rows), "detected": {
            method: sum(row["methods"][method]["detected"] for row in scorable_rows)
            for method in thresholds}}
    totals = {method: sum(row["detected"][method] for row in counts.values()) for method in thresholds}
    return {"deadline_max_seconds": H2_DEADLINE_SECONDS, "false_alarm_cap": H2_FALSE_ALARM_CAP,
            "false_alarm_gate": gate, "by_capture": table, "by_type": counts,
            "pooled": {"total": sum(row["total"] for row in counts.values()),
                       "unscorable": sum(row["unscorable"] for row in counts.values()), "detected": totals}}


def h2_primary(capture_results):
    if any(row["total"] + row.get("unscorable", 0) != H2_TEST_CAPTURES
           for row in (capture_results["by_type"][kind] for kind in H2_ATTACK_TYPES)):
        raise EvaluationError("H2 primary requires five masquerades and five fabrications")
    pooled = capture_results["pooled"]
    detected = pooled["detected"]
    gate = capture_results["false_alarm_gate"]["F"]
    checks = {"f_strictly_beats_each_baseline": all(detected["F"] > detected[name] for name in H2_BASELINES),
              "f_passes_false_alarm_gate": gate["passed"],
              "f_ambient_fpr_within_cap": gate["ambient_pass"]}
    return {"method": "F", "supported": all(checks.values()), "criteria": checks, "pooled": pooled,
            "by_type": capture_results["by_type"], "f_false_alarm_gate": gate, "cap": H2_FALSE_ALARM_CAP}


def h2_window_report(captures, thresholds, method, baselines, clean_fpr, *, replicates):
    paired = []
    for capture in captures.values():
        if capture.kind in H2_ATTACK_TYPES and h2_scorable(capture):
            flags = np.column_stack([capture.scores[name] > thresholds[name] for name in (method, *baselines)])
            paired.append((flags[:, :1].astype(int) - flags[:, 1:], capture.labels))
    if not paired:
        return {"comparisons": None, "supported": False}
    means = np.concatenate([differences[labels] for differences, labels in paired]).mean(axis=0)
    draws = moving_block_bootstrap(paired, replicates=replicates)
    report = comparison_report(means, draws, baselines, clean_fpr, H2_FALSE_ALARM_CAP)
    return report


def h2_window_comparisons(captures, thresholds, *, replicates=REPLICATES):
    report = h2_window_report(captures, thresholds, "F", H2_BASELINES, 0, replicates=replicates)
    return {"method": "F", "comparisons": report["comparisons"],
            "interpretation": "descriptive within these captures"}


def h2_superseded_verdicts(captures, thresholds, ambient_fpr, *, replicates=REPLICATES):
    masquerades = {name: row for name, row in captures.items() if row.kind == "masquerade"}
    scorable = {name: row for name, row in masquerades.items() if h2_scorable(row)}
    ambient_pass = ambient_fpr is not None and ambient_fpr <= H2_FALSE_ALARM_CAP
    window = h2_window_report(scorable, thresholds, "P", H2_BASELINES[:3],
                              ambient_fpr if ambient_fpr is not None else math.inf, replicates=replicates)
    by_capture = {
        name: {method: h2_capture_delay(row.scores[method] > thresholds[method], row.labels,
                                      row.onset_seconds, min(1.0, row.attacked_duration_seconds))
               if name in scorable else None
               for method in H2_METHODS}
        for name, row in masquerades.items()
    }
    hits = {method: sum(delays[method] is not None for delays in by_capture.values()) for method in H2_METHODS}
    checks = {"p_detects_at_least_three": hits["P"] >= 3,
              "p_strictly_beats_each_baseline": all(hits["P"] > hits[method] for method in H2_BASELINES),
              "p_ambient_fpr_within_cap": ambient_pass}
    scope = {"status": "superseded secondary", "method": "P", "ambient_fpr": ambient_fpr,
             "ambient_fpr_cap": H2_FALSE_ALARM_CAP, "scorable": len(scorable),
             "unscorable": sorted(masquerades.keys() - scorable.keys())}
    return {"05e1652": {**scope, **window},
            "review_round": {**scope, "detected": hits, "delay_seconds_by_capture": by_capture,
                             "criteria": checks, "supported": all(checks.values())}}


def h2_fusion_budget(fusion):
    counts = fusion.get("max_exceedances")
    n = fusion.get("calibration_windows")
    if (fusion.get("components") != list(H2_FUSION_COMPONENTS) or type(n) is not int or n <= 0
            or not isinstance(counts, dict) or set(counts) != set(H2_FUSION_COMPONENTS)
            or any(type(value) is not int or value < 0 for value in counts.values())
            or sum(counts.values()) != math.floor(H2_FPR * n)):
        raise EvaluationError("H2 fusion exceedance counts must sum to the 1% calibration budget")
    return counts


def h2_upper_tail(scores, reference):
    return {method: (len(clean) - np.searchsorted(clean, scores[method], side="left") + 1) / (len(clean) + 1)
            for method, clean in reference.items()}


def h2_fusion_scores(scores, reference, fusion):
    budget = h2_fusion_budget(fusion)
    if any(len(reference[method]) != fusion["calibration_windows"] for method in H2_FUSION_COMPONENTS):
        raise EvaluationError("H2 fusion reference size differs from the allocation pin")
    exceedances = {method: len(clean) - np.searchsorted(clean, scores[method], side="left")
                   for method, clean in reference.items()}
    # The add-one ratio is below one exactly when the inclusive count is at most k.
    return 1 - np.minimum.reduce([(exceedances[method] + 1) / (budget[method] + 2)
                                  for method in H2_FUSION_COMPONENTS])


def h2_fusion_reference(rows, calibration):
    return {method: np.sort(np.concatenate([rows[name].scores[method] for name in calibration]))
            for method in H2_FUSION_COMPONENTS}


def h2_add_fusion(rows, reference, fusion):
    return {name: replace(row, scores={**row.scores, "F": h2_fusion_scores(row.scores, reference, fusion)})
            for name, row in rows.items()}


def h2_calibration_roles(groups):
    return {method: H2_C2_CALIBRATION if method == "C2" else groups["calibration"]
            for method in (*H2_METHODS, "F")}


def h2_score_dev(dev, factories):
    groups = h2_dev_groups(dev)
    calibration = h2_calibration_roles(groups)
    fabrication = {name for name, entry in dev.items() if entry["type"] == "targeted fabrication"}
    if (len(dev) != 23 or len(groups["selection"]) != 8 or len(fabrication) != 8
            or any(dev.get(name, {}).get("type") != "ambient" for name in H2_C2_CALIBRATION)):
        raise EvaluationError("Unexpected P1b DEV ROAD inventory")
    names = set().union(*calibration.values(), groups["selection"], fabrication)
    rows = _score_road({name: dev[name] for name in names}, factories, split="DEV")
    return rows, calibration


def h2_c2_threshold(scores):
    """Use the independent threshold capture and enforce the pooled calibration cap."""
    return max(calibrate_threshold(scores[H2_C2_THRESHOLD], H2_FPR),
               calibrate_threshold(np.concatenate([scores[name] for name in H2_C2_CALIBRATION]), H2_FPR))


def h2_summarize_dev(rows, calibration):
    thresholds = {method: h2_calibration({name: rows[name] for name in calibration[method]}, (method,))[method]
                  for method in H2_METHODS if method != "C2"} | {
        "C2": h2_c2_threshold({name: rows[name].scores["C2"] for name in calibration["C2"]}),
        "F": 0.0,
    }
    if rate(np.concatenate([rows[name].scores["F"] for name in calibration["F"]]) > 0) > H2_FPR:
        raise EvaluationError("H2 fusion exceeded the DEV ambient calibration budget")
    metrics = {"methods": h2_endpoints(rows, thresholds, ambient_by_method=calibration, exclude_unscorable=True),
               "capture_detection": h2_capture_results(rows, thresholds, ambient_by_method=calibration),
               "window_comparisons": h2_window_comparisons(rows, thresholds)}
    return thresholds, metrics


def h2_dev_metrics(dev, factories, fusion):
    rows, calibration = h2_score_dev(dev, factories)
    reference = h2_fusion_reference(rows, calibration["F"])
    thresholds, metrics = h2_summarize_dev(h2_add_fusion(rows, reference, fusion), calibration)
    return thresholds, reference, metrics


def select_candidate(candidates, objective):
    """Evaluate up to 30 logged DEV configurations, favoring the first on ties."""
    candidates = tuple(candidates)
    if not 1 <= len(candidates) <= 30:
        raise EvaluationError("Tuning requires one through 30 logged configurations per method")
    return max(candidates, key=lambda candidate: finite_score(objective(candidate)))


def h1_dev_objective(name, detector, dev, families):
    groups = h1_dev_groups(dev)
    fleet = {cell: dev[cell] for cell in groups["fit"]}
    calibration = {cell: dev[cell] for cell in groups["calibration"]}
    selection = {cell: dev[cell] for cell in groups["selection"]}
    detectors = {name: detector}
    thresholds = h1_calibration(calibration, detectors, fleet)
    rows = score_h1(selection, families, detectors, thresholds, fleet, split="DEV")
    return h1_endpoints(rows, thresholds, families)[name]["macro_tpr_at_severity_0.5"][H1_PRIMARY_FPR]


def h2_dev_objective(name, factory, dev_manifest):
    groups = h2_dev_groups(dev_manifest)
    factories = {name: factory}
    calibration = _score_road({c: dev_manifest[c] for c in groups["calibration"]}, factories, split="DEV")
    selection = _score_road({c: dev_manifest[c] for c in groups["selection"]}, factories, split="DEV")
    thresholds = h2_calibration(calibration, factories)
    result = h2_endpoints(selection, thresholds)[name]["by_type"]["masquerade"]["tpr"]
    if result is None:
        raise EvaluationError("H2 selection captures contain no attacked windows")
    return result


def _git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=False)
    if result.returncode:
        raise EvaluationError(f"Git could not verify {' '.join(args)}")
    return result.stdout


def _frozen_method_path(relative):
    if not isinstance(relative, str) or not re.fullmatch(r"[A-Za-z0-9_./-]+", relative):
        raise EvaluationError("Invalid method path in freeze configuration")
    posix = PurePosixPath(relative)
    if (not relative.startswith(PREFIX) or relative != posix.as_posix()
            or ".." in posix.parts or len(posix.parts) < 3
            or posix.parts[2].casefold() in {"derived", "out", "redteam_h1", ".git", ".aws", ".agents", ".codex"}):
        raise EvaluationError(f"Method freeze path is outside the allowed source area: {relative}")
    return relative


def _committed_file(commit, relative, *, expected=None, text=False):
    path = ROOT / relative
    if path.resolve() != path:
        raise EvaluationError(f"Freeze path is not a regular workspace path: {relative}")
    local = path.read_bytes()
    if text:
        local = local.replace(b"\r\n", b"\n")
    if commit is not None:
        committed = _git("show", f"{commit}:{relative}")
        if text:
            committed = committed.replace(b"\r\n", b"\n")
        if local != committed:
            raise EvaluationError(f"Working file differs from committed freeze: {relative}")
    if expected is not None and hashlib.sha256(local).hexdigest() != expected:
        raise EvaluationError(f"Frozen SHA-256 mismatch: {relative}")
    return local


def _expected_digest(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise EvaluationError("Every frozen file must have a lowercase SHA-256 digest")
    return value


def _constant_zero(_segment, _context):
    return 0.0


def verify_h1_configs(commit, entries, names, config_paths):
    if set(entries) != set(names):
        raise EvaluationError("Freeze must pin the exact H1 configuration set")
    configs = {}
    for name in names:
        entry = entries[name]
        path = _frozen_method_path(entry["path"])
        if not path.startswith(PREFIX + "frozen/h1_") or not path.endswith(".json") or path in config_paths:
            raise EvaluationError("Each H1 detector needs a distinct frozen configuration")
        config_paths.add(path)
        config = json.loads(_committed_file(commit, path, expected=_expected_digest(entry["sha256"]), text=True))
        if name == "B1":
            if config:
                raise EvaluationError("B1 must have an empty configuration")
            configs[name] = {"params": {}, "files": {}}
            continue
        if config["source"] != PREFIX + "h1_methods.py" or not isinstance(config["params"], dict):
            raise EvaluationError(f"Invalid H1 source or parameters for {name}")
        for file, digest in config["files"].items():
            _committed_file(commit, _frozen_method_path(file), expected=_expected_digest(digest),
                            text=file == config["source"])
        if config["source"] not in config["files"]:
            raise EvaluationError(f"H1 configuration omits its source for {name}")
        if name == "B5" and config["params"].get("forest_artifact") not in config["files"]:
            raise EvaluationError("H1 B5 configuration omits its forest")
        configs[name] = config
    return configs


def verify_h1_environment(locked):
    actual = {"python": platform.python_version(), "numpy": np.__version__}
    if locked["versions"] != actual:
        raise EvaluationError(f"H1 runtime version mismatch. Freeze requires {locked['versions']}, got {actual}")


def verify_h1_freeze(commit, locked):
    verify_h1_environment(locked)
    if set(locked["inputs"]) != set(H1_REQUIRED_INPUTS):
        raise EvaluationError("H1 freeze has a missing or unexpected input")
    inputs = {path: _committed_file(commit, path, expected=_expected_digest(digest), text=True)
              for path, digest in locked["inputs"].items()}
    paths = set()
    configs = verify_h1_configs(commit, locked["methods"], H1_METHODS, paths)
    configs.update(verify_h1_configs(commit, locked["ablations"], H1_ABLATIONS, paths))
    original = verify_h1_configs(commit, locked["original"], H1_ORIGINAL, paths)
    if __package__:
        from . import selim_audit
    else:
        import selim_audit
    if list(locked["selim_sources"].items()) != list(selim_audit.SOURCES.items()):
        raise EvaluationError("H1 Selim freeze inventory differs from the pinned reader")
    for name, digest in locked["selim_sources"].items():
        if file_sha256(selim_audit.ROOT / name) != _expected_digest(digest):
            raise EvaluationError(f"H1 Selim source hash mismatch for {name}")
    return commit, inputs, (configs, original, locked["dev"], locked["b5_training"])


# [amendment, pre-freeze review, DEV only, TEST unopened] Verify H2's sources and runtime before scoring.
def verify_h2_environment(versions):
    actual = {"python": platform.python_version(), "numpy": np.__version__}
    if versions != actual:
        raise EvaluationError(f"H2 runtime version mismatch. Freeze requires {versions}, got {actual}")


def verify_h2_continuous_source(model_bytes, source):
    import gzip

    model = json.loads(gzip.decompress(model_bytes))
    if model["continuous_source"].encode("utf-8").replace(b"\r\n", b"\n") != source:
        raise EvaluationError("Embedded H2 continuous source differs from the pinned source")


def verify_h2_freeze(commit, locked):
    verify_h2_environment(locked["versions"])
    if set(locked["inputs"]) != set(H2_REQUIRED_INPUTS) or set(locked["methods"]) != {*H2_METHODS, "F"}:
        raise EvaluationError("H2 freeze must pin each required input and the exact method set")
    inputs = {
        path: _committed_file(commit, path, expected=_expected_digest(digest), text=True)
        for path, digest in locked["inputs"].items()
    }
    definitions = {}
    config_paths = set()
    sources = {"P": H2_ROUND2_SOURCE, "C1": H2_CONTINUOUS_SOURCE, "C2": H2_ROUND3_SOURCE,
               "C3": H2_CONTINUOUS_SOURCE, "C4": H2_REVIEW_SOURCE}
    for name in (*H2_METHODS, "F"):
        entry = locked["methods"][name]
        path = _frozen_method_path(entry["path"])
        if path in config_paths or not path.startswith(H2_STAGE) or not path.endswith(".json"):
            raise EvaluationError("Each H2 method needs a distinct staged JSON configuration")
        config_paths.add(path)
        config = json.loads(_committed_file(
            commit, path, expected=_expected_digest(entry["sha256"]), text=True,
        ))
        if name == "F":
            fusion = config["params"]
            h2_fusion_budget(fusion)
            continue
        source, params = config["source"], config["params"]
        if source != sources[name] or not isinstance(params, dict) or params.get("method") != name:
            raise EvaluationError(f"Invalid frozen H2 source or parameters for {name}")
        model = _frozen_method_path(params["model_path"])
        if not model.startswith(H2_STAGE) or not model.endswith("_model.json.gz"):
            raise EvaluationError(f"Invalid frozen H2 model path for {name}")
        required = {source, model}
        if name in ("P", "C2", "C4"):
            required.add(H2_CONTINUOUS_SOURCE)
        if name == "C2":
            required.add(H2_REVIEW_SOURCE)
        if set(config["files"]) != required:
            raise EvaluationError(f"Incomplete frozen H2 files for {name}")
        artifacts = {
            file: _committed_file(commit, file, expected=_expected_digest(digest), text=file != model)
            for file, digest in config["files"].items()
        }
        if name == "P":
            verify_h2_continuous_source(artifacts[model], artifacts[H2_CONTINUOUS_SOURCE])
        definitions[name] = (source, artifacts.pop(source), params, artifacts)
    return commit, inputs, (definitions, fusion, locked["dev"])


def verify_freeze(study, *, working_tree=False):
    """Validate all pins, binding them to Git HEAD unless preparing a DEV freeze."""
    if study not in ("h1", "h2"):
        raise EvaluationError(f"Unknown study {study}")
    commit = None if working_tree else _git("rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip()
    freeze_path = f"{PREFIX}{study}_freeze.json"
    locked = json.loads(_committed_file(commit, freeze_path, text=True))
    if study == "h1":
        return verify_h1_freeze(commit, locked)
    return verify_h2_freeze(commit, locked)


def _detector_factories(definitions):
    factories = {}
    for name, (source, contents, params, artifacts) in definitions.items():
        builder = source_namespace(contents, ROOT / source).get("build_detector")
        if not callable(builder):
            raise EvaluationError(f"Frozen source for {name} lacks build_detector")

        def factory(builder=builder, params=params, artifacts=artifacts):
            detector = builder(json.loads(json.dumps(params)), dict(artifacts))
            if not callable(detector):
                raise EvaluationError("build_detector must return a scoring callable")
            return detector

        factories[name] = factory
    return factories


@contextmanager
def locked_ledger(path):
    lock = path.with_suffix(".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise EvaluationError("TEST ledger is locked") from exc
    os.close(fd)
    try:
        yield
    finally:
        lock.unlink()


def record_test_event(study, commit, path=None, *, result=None, allow_h1_rerun=False):
    path = HERE / "out" / "test_ledger.jsonl" if path is None else path
    event = {"hypothesis": study, "commit": commit, "event": "started"}
    with locked_ledger(path):
        existing = []
        if path.exists():
            with path.open(encoding="utf-8") as ledger:
                existing = [entry for entry in map(json.loads, ledger) if entry["hypothesis"] == study]
        prior = existing if result is None else existing[:-1]
        rerun = (study == "h1" and allow_h1_rerun
                 and [entry["event"] for entry in prior] == ["started", "aborted_prescoring"])
        if result is None:
            if (prior or allow_h1_rerun) and not rerun:
                raise EvaluationError(f"A TEST run is already on record for {study}")
        else:
            if existing[-1:] != [event] or (prior and not rerun):
                raise EvaluationError(f"TEST completion requires a matching authorized start for {study}")
            event.update(event="completed", result_file=result.name, result_sha256=file_sha256(result))
        with path.open("a", encoding="utf-8") as ledger:
            ledger.write(json.dumps(event) + "\n")
            ledger.flush()
            os.fsync(ledger.fileno())
    return rerun


def h1_ledger_claim(commit, path=None, *, allow_rerun=False):
    return record_test_event("h1", commit, path, allow_h1_rerun=allow_rerun)


def write_test_output(study, suffix, commit, result, *, rehearsal_out=None):
    folder = HERE / "out" if rehearsal_out is None else rehearsal_out
    path = folder / f"{study}_test_{suffix}.json"
    if rehearsal_out is not None:
        result = {"label": REHEARSAL_LABEL, **result}
    content = json.dumps({"frozen_commit": commit, **result}, indent=2, allow_nan=False)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(content + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return path


def verify_h1_rerun_conditions(conditions, stdout_path, cells):
    previous = {}
    prefix = "H1 conditions TEST"
    for line in stdout_path.read_text(encoding="utf-16").splitlines():
        if not line.startswith(prefix):
            continue
        match = re.fullmatch(r"H1 conditions TEST (VAH\d{2}) ([1-9][0-9]*) ([a-f0-9]{64})", line)
        if match is None or match[1] in previous:
            raise EvaluationError("Malformed or duplicate H1 run 1 condition record")
        previous[match[1]] = {"mission_count": int(match[2]), "sha256": match[3]}
    if set(previous) != set(cells) or previous != conditions:
        raise EvaluationError("Regenerated H1 TEST condition counts or hashes differ from run 1")


def assert_h1_dev_metrics(actual, expected):
    # JSON round-trip normalizes numeric object keys. All values are deterministic under the pinned versions.
    if json.loads(json.dumps(actual, allow_nan=False)) != expected:
        raise EvaluationError("Recomputed H1 DEV thresholds or metrics differ from the freeze")


def h1_preflight(commit, recompute, expected, *, ledger=None, dry=False):
    assert_h1_dev_metrics(recompute(), expected)
    if not dry:
        h1_ledger_claim(commit, ledger)


def h1_scorers(configs):
    if __package__:
        from . import h1_methods
    else:
        import h1_methods
    return {name: h1_methods.build_detector(config["params"],
                                            {p: (ROOT / p).read_bytes() for p in config["files"] if p != config.get("source")})
            if name != "B1" else _constant_zero for name, config in configs.items()}


def h1_thresholds(endpoints):
    return {name: {float(q): limit for q, limit in endpoint["threshold"].items()}
            for name, endpoint in endpoints.items()}


def h1_selim_copies(mission, history, adapter, variant, interpolation):
    def transform(segment, generator, severity):
        return adapter(segment, generator, severity, variant=variant, interpolation=interpolation)

    return [make_h1_copy(mission, history, "external_selim", severity, transform) for severity in SEVERITIES]


def selim_trivial(segment, envelope):
    rest = segment["phase"] == "rest_post_landing"
    return bool(np.any(segment["I"][rest] != 0.) or not h1_inside_envelope(segment, envelope))


def h1_selim(test, detectors, thresholds, fleet, envelope):
    if __package__:
        from .selim_adapter import SOURCES, VARIANTS, attack_selim
    else:
        from selim_adapter import SOURCES, VARIANTS, attack_selim
    variants = {}
    for interpolation in ("zero_order_hold", "linear"):
        variants[interpolation] = {}
        for variant in VARIANTS:
            clean, copies = [], []
            names = tuple(detectors) + (("trivial_rule",) if variant == "full" else ())
            for missions in test.values():
                for j in h1_positions(missions, "TEST"):
                    mission = missions[j]
                    if not h1_inside_envelope(mission.segment, envelope):
                        continue
                    history = missions[:j]
                    clean.append(make_h1_copy(mission, history))
                    copies.extend(h1_selim_copies(mission, history, attack_selim, variant, interpolation))

            def observed(copy, name):
                return score_copy(detectors[name], copy, fleet if name == "B2" else {}).score

            # Score once at each detector, then reuse the score for both thresholds.
            clean_scores = {n: [observed(c, n) for c in clean] for n in detectors}
            copy_scores = {n: [observed(c, n) for c in copies] for n in detectors}
            if "trivial_rule" in names:
                clean_scores["trivial_rule"] = [selim_trivial(c.mission.segment, envelope) for c in clean]
                copy_scores["trivial_rule"] = [selim_trivial(c.mission.segment, envelope) for c in copies]
            groups = {"pooled": list(range(len(copies))),
                      **{source: [j for j, c in enumerate(copies) if c.source_file == source] for source in SOURCES}}
            variants[interpolation][variant] = {
                "clean_fpr": {n: {q: rate(np.asarray(clean_scores[n]) > thresholds.get(n, {}).get(q, 0.))
                                  for q in H1_FPRS} for n in names},
                "by_source": {source: {
                    "counts": {s: sum(copies[j].severity == s for j in indices) for s in SEVERITIES},
                    "tpr": {n: {q: {s: rate([copy_scores[n][j] > thresholds.get(n, {}).get(q, 0.)
                                             for j in indices if copies[j].severity == s])
                                    for s in SEVERITIES} for q in H1_FPRS} for n in names},
                } for source, indices in groups.items()},
            }
    return variants


def replay_h1_dev(commit, inputs, definitions, *, dry=False):
    if __package__:
        from . import h1_dev
    else:
        import h1_dev
    configs, original_configs, expected, training = definitions
    p1b, family_manifest = (json.loads(inputs[key]) for key in (P1B, FAMILY_MANIFEST))
    dev = _load_evtol(p1b, "DEV", load_h1_conditions(json.loads(inputs[H1_CONDITIONS["DEV"]]), "DEV"))
    dev_families, envelope = _attack_families(family_manifest, "DEV", include_envelope=True)
    h1_preflight(commit, lambda: h1_dev.recompute_pinned(
        configs, original_configs, (dev, dev_families, envelope), training),
                 expected, dry=dry)
    return dev, envelope


def _h1_rehearsal_families(manifest):
    path = HERE / "redteam_h1" / "attacks_dev.py"
    dev_source = path.read_bytes()
    if hashlib.sha256(dev_source).hexdigest() != manifest["dev_module_sha256"]:
        raise EvaluationError("Attack module does not match its family manifest")
    source = dev_source + b'''

def _rehearsal_alias(name, transform):
    def alias(segment, generator, severity):
        output, metadata = transform(segment, generator, severity)
        if name == "temp_suppress_bias":
            # A synthetic off-target edit exercises the substantive A2-off branch.
            output["V"][0] = segment["V"][0] - 0.001
        return output, {**metadata, "family": "rehearsal_" + name}
    return alias

FAMILIES.update({"rehearsal_" + name: _rehearsal_alias(name, transform)
                 for name, transform in FAMILIES.items()})
'''
    synthetic_manifest = {**manifest,
                          "test_families": [f"rehearsal_{name}" for name in manifest["dev_families"]],
                          "sealed_sha256": {"attacks.py": hashlib.sha256(source).hexdigest()}}
    return _attack_families(synthetic_manifest, "TEST", rehearsal_source=source)


def _run_h1_test(commit, inputs, definitions, *, allow_rerun=False, rehearsal_out=None):
    if __package__:
        from . import p1b_prepare
    else:
        import p1b_prepare
    configs, original_configs, expected, _ = definitions
    dev, envelope = replay_h1_dev(commit, inputs, definitions, dry=True)
    p1b, family_manifest = (json.loads(inputs[key]) for key in (P1B, FAMILY_MANIFEST))
    ledger = None if rehearsal_out is None else rehearsal_out / "rehearsal_ledger.jsonl"
    rerun = h1_ledger_claim(commit, ledger, allow_rerun=allow_rerun)
    if rehearsal_out is None:
        p1b_prepare.prepare_h1_conditions("TEST")
        conditions = json.loads((ROOT / H1_CONDITIONS["TEST"]).read_bytes())
        if rerun:
            verify_h1_rerun_conditions(conditions, HERE / "out" / "h1_test.stdout.log", TEST_CELLS)
        test = _load_evtol(p1b, "TEST", load_h1_conditions(conditions, "TEST"))
        families = _attack_families(family_manifest, "TEST")
    else:
        cells = H1_REHEARSAL_CELLS
        entries = {cell: p1b["evtol"]["cells"]["DEV"][cell] for cell in cells}
        folder = rehearsal_out / "conditions"
        manifest_path = rehearsal_out / "h1_conditions_dev.json"
        p1b_prepare._write_h1_conditions(entries, folder, manifest_path, REHEARSAL_LABEL)
        conditions = json.loads(manifest_path.read_bytes())
        if rerun:
            verify_h1_rerun_conditions(conditions, rehearsal_out / "h1_rehearsal_run1.stdout.log", cells)
        test = _load_evtol(p1b, "DEV", load_h1_conditions(conditions, "DEV", folder=folder), rehearsal_cells=cells)
        families = _h1_rehearsal_families(family_manifest)
    groups = h1_dev_groups(dev)
    fleet = {cell: dev[cell] for cell in groups["fit"]}
    detectors = h1_scorers(configs)
    thresholds = h1_thresholds(expected["primary_and_ablations"])
    audit = {}

    def score(*, population="full", scenario="main", restore=True, selected=families, log=None):
        return score_h1(test, selected, detectors, thresholds, fleet, split="TEST", scenario=scenario,
                        population=population, envelope=envelope, restore=restore, audit=log)

    full_rows = score(log=audit)
    counts = {cell: h1_population_counts(missions, "TEST", envelope) for cell, missions in test.items()}
    included = {(cell, m.index) for cell, missions in test.items()
                for m in missions if h1_inside_envelope(m.segment, envelope)}
    main_rows = [r for r in full_rows if (r.cell, r.mission_index) in included]
    endpoints = h1_endpoints(main_rows, thresholds, families)
    primary, secondary = h1_decision(main_rows, thresholds, families, endpoints)
    write_test_output("h1", "primary", commit, {"primary": primary}, rehearsal_out=rehearsal_out)
    sensitivity = {"full_population": h1_endpoints(full_rows, thresholds, families)}
    sensitivity["full_population_decision"], sensitivity["full_population_secondary"] = h1_decision(
        full_rows, thresholds, families, sensitivity["full_population"])
    block_primary, block_secondary = h1_decision(main_rows, thresholds, families, endpoints, block=H1_BLOCK)
    sensitivity["moving_block"] = {"primary": block_primary, "secondary": block_secondary}
    substantive = {name: families[name] for name, entry in audit.items()
                   if entry["substantive"] / entry["copies"] > .01}
    if substantive:
        off = score(population="envelope", selected=substantive, restore=False)
        scenarios = {family: {family} for family in substantive}
        if len(substantive) > 1:
            scenarios["all_triggered_families"] = set(substantive)
        sensitivity["A2_off"] = {}
        for scenario, disabled_families in scenarios.items():
            disabled = [r for r in main_rows if r.family not in disabled_families]
            disabled.extend(r for r in off if r.family in disabled_families)
            endpoints_off = h1_endpoints(disabled, thresholds, families)
            decision_off, secondary_off = h1_decision(disabled, thresholds, families, endpoints_off)
            sensitivity["A2_off"][scenario] = {"families": sorted(disabled_families), "endpoints": endpoints_off,
                                                "decision": decision_off, "secondary": secondary_off,
                                                "decision_flipped": primary["supported"] != decision_off["supported"]}
    primary["A2_dependent"] = any(entry["decision_flipped"] for entry in sensitivity.get("A2_off", {}).values())
    robustness = {scenario: h1_endpoints(score(population="envelope" if scenario == "contaminated" else "full",
                                              scenario=scenario), thresholds, families)
                  for scenario in ("contaminated", "cold")}
    p2_limits = h1_thresholds(expected["original"])
    p2_fleet = {cell: dev[cell] for cell in (*groups["fit"], *groups["selection"])}
    p2_rows = score_h1(test, families, h1_scorers(original_configs), p2_limits, p2_fleet, split="TEST",
                       population="original", envelope=envelope, restore=False)
    p2 = h1_endpoints(p2_rows, p2_limits, families)
    p2_primary = h1_primary(p2_rows, p2_limits, families, p2["D1"]["clean_fpr"][.05], fpr=.05, cap=.10,
                            baselines=H1_ORIGINAL[2:])
    ablations = {name: endpoints["D1"]["macro_tpr_at_severity_0.5"][.01] -
                 endpoints[name]["macro_tpr_at_severity_0.5"][.01] for name in H1_ABLATIONS}
    result = {"test": endpoints, "primary": primary, "original": {"endpoints": p2, "primary": p2_primary},
              "secondary": secondary, "ablations": ablations, "sensitivity": sensitivity, "robustness": robustness,
              "copy_audit": audit, "population": counts, "test_condition_hashes": conditions,
              "selim": h1_selim(test, detectors, thresholds, fleet, envelope)}
    path = write_test_output("h1", "results", commit, result, rehearsal_out=rehearsal_out)
    record_test_event("h1", commit, ledger, result=path, allow_h1_rerun=allow_rerun)
    return result


# [amendment, pre-freeze review, DEV only, TEST unopened] Reserve the one H2 run in the same ledger as H1.
def h2_ledger_claim(commit, path=None):
    record_test_event("h2", commit, path)


def h2_preflight(commit, recompute, expected, *, ledger=None, dry=False):
    thresholds, reference, metrics = recompute()
    actual = {"thresholds": thresholds, "metrics": metrics}
    if json.loads(json.dumps(actual, allow_nan=False)) != expected:
        raise EvaluationError("Recomputed H2 DEV thresholds or metrics differ from the freeze")
    if not dry:
        h2_ledger_claim(commit, ledger)
    return thresholds, reference


def replay_h2_dev(commit, dev, frozen, *, dry=False):
    definitions, fusion, expected_dev = frozen
    factories = _detector_factories(definitions)
    thresholds, reference = h2_preflight(commit, lambda: h2_dev_metrics(dev, factories, fusion),
                                         expected_dev, dry=dry)
    return factories, thresholds, reference


def _run_h2_test(commit, p1b, frozen, *, rehearsal_out=None):
    _, fusion, _ = frozen
    dev = p1b["road"]["captures"]["DEV"]
    expected = dict.fromkeys(("ambient", "masquerade", "targeted fabrication"), H2_TEST_CAPTURES)
    if rehearsal_out is None:
        entries = p1b["road"]["captures"]["TEST"]
        if dev.keys() & entries.keys():
            raise EvaluationError("Unexpected P1b TEST capture inventory")
    else:
        entries = {name: dev[name] for kind, count in expected.items()
                   for name in sorted(n for n, entry in dev.items() if entry["type"] == kind)[:count]}
    counts = {kind: sum(entry["type"] == kind for entry in entries.values()) for kind in expected}
    if counts != expected or len(entries) != sum(expected.values()):
        raise EvaluationError("Unexpected P1b TEST capture inventory")
    ledger = None if rehearsal_out is None else rehearsal_out / "rehearsal_ledger.jsonl"
    factories, thresholds, reference = replay_h2_dev(commit, dev, frozen, dry=True)
    h2_ledger_claim(commit, ledger)
    split = "TEST" if rehearsal_out is None else "DEV"
    test = h2_add_fusion(_score_road(entries, factories, split=split), reference, fusion)
    capture_results = h2_capture_results(test, thresholds)
    decision = h2_primary(capture_results)
    write_test_output("h2", "primary", commit, {"primary": decision}, rehearsal_out=rehearsal_out)
    flags = {name: {"type": row.kind, "scorable": h2_scorable(row), "attacked": row.labels.tolist(),
                    "flags": {method: (row.scores[method] > limit).tolist() for method, limit in thresholds.items()}}
             for name, row in test.items()}
    flags_path = write_test_output("h2", "window_flags", commit, {"window_seconds": H2_WINDOW_SECONDS,
                                                              "captures": flags}, rehearsal_out=rehearsal_out)
    result = {"test": h2_endpoints(test, thresholds, exclude_unscorable=True),
              "primary": decision, "capture_detection": capture_results,
              "window_flags_file": flags_path.name, "window_flags_sha256": file_sha256(flags_path),
              "secondary": {
                  "window_comparisons": h2_window_comparisons(test, thresholds),
                  "superseded_verdicts": h2_superseded_verdicts(
                      test, thresholds, capture_results["false_alarm_gate"]["P"]["ambient_fpr"]),
              }}
    path = write_test_output("h2", "results", commit, result, rehearsal_out=rehearsal_out)
    record_test_event("h2", commit, ledger, result=path)
    return result


def run_test(study, *, allow_h1_rerun=False):
    commit, inputs, definitions = verify_freeze(study)
    if allow_h1_rerun and (study != "h1" or H1_RERUN_FLAG.encode("ascii") not in inputs[PREFIX + "h1_protocol.md"]):
        raise EvaluationError("The H1 rerun flag requires authorization in the frozen H1 protocol")
    if study == "h1":
        result = _run_h1_test(commit, inputs, definitions, allow_rerun=allow_h1_rerun)
    else:
        result = _run_h2_test(commit, json.loads(inputs[P1B]), definitions)
    return {"frozen_commit": commit, **result}


def _run_dev_rehearsal(study):
    """Test-only entry point, using DEV inputs and a fresh scratch ledger."""
    started = perf_counter()
    commit, inputs, definitions = verify_freeze(study, working_tree=True)
    out = HERE / "out" / "rehearsal" / f"{study}-{time_ns()}"
    out.mkdir(parents=True)
    print(f"{REHEARSAL_LABEL} ({study}, {out})", flush=True)
    if study == "h1":
        expected = json.loads(inputs[H1_CONDITIONS["DEV"]])
        lines = [REHEARSAL_LABEL]
        for cell in H1_REHEARSAL_CELLS:
            entry = expected[cell]
            lines.append(f"H1 conditions TEST {cell} {entry['mission_count']} {entry['sha256']}")
        (out / "h1_rehearsal_run1.stdout.log").write_text("\n".join(lines) + "\n", encoding="utf-16")
        historical = [{"hypothesis": "h1", "commit": "synthetic-run-1", "event": "started"},
                      {"hypothesis": "h1", "event": "aborted_prescoring"}]
        (out / "rehearsal_ledger.jsonl").write_text(
            "".join(json.dumps(event) + "\n" for event in historical), encoding="utf-8")
        result = _run_h1_test(commit, inputs, definitions, allow_rerun=True, rehearsal_out=out)
        if not result["sensitivity"].get("A2_off"):
            raise EvaluationError("H1 rehearsal did not exercise the A2-off scoring branch")
    else:
        _run_h2_test(commit, json.loads(inputs[P1B]), definitions, rehearsal_out=out)
    return {"label": REHEARSAL_LABEL, "study": study, "output_directory": str(out),
            "elapsed_seconds": perf_counter() - started}


def run_dev_preflight(study, *, working_tree=False):
    commit, inputs, definitions = verify_freeze(study, working_tree=working_tree)
    if study == "h1":
        replay_h1_dev(commit, inputs, definitions, dry=True)
    else:
        dev = json.loads(inputs[P1B])["road"]["captures"]["DEV"]
        replay_h2_dev(commit, dev, definitions, dry=True)
    return {"study": study, "dev_preflight": "passed", "frozen_commit": commit, "ledger_claimed": False}


def dev_copy_check():
    """Exercise every DEV copy with a dummy scorer and return only counts."""
    def dummy(_segment, _context):
        return 0.0

    manifest = json.loads((ROOT / P1B).read_bytes())
    families = _attack_families(json.loads((ROOT / FAMILY_MANIFEST).read_bytes()), "DEV")
    counts = {"clean": 0, "attacked": 0}
    for missions in _load_evtol(manifest, "DEV").values():
        for copy in iter_h1_copies(missions, families, split="DEV"):
            score_copy(dummy, copy, {})
            counts["clean" if copy.family is None else "attacked"] += 1
    return {**counts, "total": sum(counts.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("dev-copy-check", help="count H1 DEV copies using a dummy detector")
    dry = commands.add_parser("dev-preflight", help="verify freeze pins and DEV replay without reserving a TEST run")
    dry.add_argument("study", choices=("h1", "h2"))
    dry.add_argument("--working-tree", action="store_true", help="verify pins before the freeze commit exists")
    test = commands.add_parser("test", help="run a frozen TEST protocol")
    test.add_argument("study", choices=("h1", "h2"))
    test.add_argument(H1_RERUN_FLAG, dest="allow_h1_rerun", action="store_true", help="authorize the documented H1 rerun")
    args = parser.parse_args()
    try:
        if args.command == "dev-copy-check":
            result = dev_copy_check()
        elif args.command == "dev-preflight":
            result = run_dev_preflight(args.study, working_tree=args.working_tree)
        else:
            result = run_test(args.study, allow_h1_rerun=args.allow_h1_rerun)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Evaluation stopped: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
