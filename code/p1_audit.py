"""P1 acquisition audit. Run from the repository with python -I analysis/cpd/p1_audit.py."""
import argparse
from bisect import bisect_left
from collections import Counter
import csv
from dataclasses import dataclass
import hashlib
from itertools import chain, groupby
import json
import math
import ntpath
from pathlib import Path, PureWindowsPath
import re
import shutil
import stat
import statistics
import zipfile


EXTERNAL = Path("C:/BMS/external")
OUTPUT = Path(__file__).resolve().parent / "out" / "p1_audit.json"
HELD_CELLS = {"VAH17", "VAH22", "VAH24", "VAH25"}
AMBIENT_TEST = {
    "ambient_dyno_drive_basic_short", "ambient_dyno_drive_extended_long",
    "ambient_dyno_idle_radio_infotainment", "ambient_dyno_reverse",
    "ambient_highway_street_driving_diagnostics",
}
TARGETED_TEST = {
    "correlated_signal_attack_3", "max_engine_coolant_temp_attack",
    "max_speedometer_attack_3", "reverse_light_off_attack_3", "reverse_light_on_attack_3",
}
READ_ME_ISSUES = {
    "VAH05": {1000}, "VAH09": {64, 92, 154, 691}, "VAH10": {248, 631, 735, 1151},
    "VAH11": {817, 1898}, "VAH13": {816, 817}, "VAH25": {461, 462},
    "VAH26": {872, 873}, "VAH27": {20, 256, 257, 585}, "VAH28": {256, 257, 619, 620, 1066, 1067},
}
CRUISE_SECONDS = {"VAH02": 1000, "VAH12": 400, "VAH13": 600, "VAH15": 1000, "VAH26": 600}
CHAMBER_C = {"VAH09": 20, "VAH10": 30, "VAH25": 20, "VAH30": 35}
CELL_HEADER = [
    "time_s", "Ecell_V", "I_mA", "EnergyCharge_W_h", "QCharge_mA_h",
    "EnergyDischarge_W_h", "QDischarge_mA_h", "Temperature__C", "cycleNumber", "Ns",
]
REST_WINDOW_SECONDS = 600
MAX_WINDOW_GAP_SECONDS = 35
REST_CURRENT_TOLERANCE_MA = 1
REFERENCE_MISSIONS = 20
EVAL_MISSIONS = 20
HTTP_502_FINGERPRINT = hashlib.sha256(b"error code: 502\n").hexdigest()


def digest(path, algorithm):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, algorithm).hexdigest()


def safe_filename(name):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in {".", ".."}:
        raise ValueError(f"Unsafe source filename {name!r}")
    return name


def verified_file(root, name, algorithm, expected, expected_size=None):
    path = root / safe_filename(name)
    if not path.is_file():
        return {"bytes": None, algorithm: None, "expected": expected, "status": "missing"}
    size = path.stat().st_size
    observed = digest(path, algorithm)
    matches = observed == expected.lower() and (expected_size is None or size == expected_size)
    return {"bytes": size, algorithm: observed, "expected": expected,
            "status": "ok" if matches else "mismatch"}


def validate_members(archive):
    rejected = []
    members = {}
    for member in archive.infolist():
        name = member.orig_filename
        parts = name.removesuffix("/").split("/")
        win = PureWindowsPath(name)
        mode = (member.external_attr >> 16) & 0o170000
        key = name.rstrip("/").casefold()
        if (win.drive or win.root or chr(92) in name or chr(0) in name
                or any(part in {"", ".", ".."} or ":" in part or part.rstrip(" .") != part
                       or ntpath.isreserved(part) for part in parts)
                or mode not in {0, stat.S_IFDIR, stat.S_IFREG}
                or key in members):
            rejected.append(name)
            continue
        members[key] = member
    if rejected:
        raise ValueError(f"Rejected unsafe or conflicting ZIP members: {rejected!r}")
    for key in members:
        for parent in Path(key).parents:
            parent_member = members.get(parent.as_posix())
            if parent_member is not None and not parent_member.is_dir():
                raise ValueError(f"ZIP path has a file ancestor: {key!r}")
    return sorted(members.values(), key=lambda member: member.filename)


def extract_road(archive, members, destination):
    # Use a new destination and exclusive writes. Never follow an existing extraction tree.
    if destination.exists() or destination.resolve() != destination.absolute():
        raise ValueError(f"Extraction requires a new, direct path: {destination}")
    destination.mkdir()
    for member in members:
        target = destination.joinpath(*member.filename.rstrip("/").split("/"))
        if member.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, target.open("xb") as output:
                shutil.copyfileobj(source, output)


def capture_type(name):
    if name.startswith("ambient_"):
        return "ambient"
    if name.endswith("_masquerade"):
        return "masquerade"
    if name.startswith("accelerator_"):
        return "accelerator exploit"
    if name.startswith("fuzzing_"):
        return "fuzzing"
    return "targeted fabrication"


def proposed_road_role(name, kind):
    if kind in {"fuzzing", "accelerator exploit"}:
        return "excluded"
    base = name.removesuffix("_masquerade")
    return "TEST" if base in (AMBIENT_TEST | TARGETED_TEST) else "DEV"


def interval_count(value):
    if value is None:
        return 0
    if len(value) == 2 and all(isinstance(endpoint, (int, float)) for endpoint in value):
        return 1
    return len(value)


def decoded_inventory(archive, member):
    with archive.open(member) as stream:
        columns = stream.readline().decode("utf-8-sig").strip().split(",")
        counts = Counter()
        for row in stream:
            counts[row.split(b",", 1)[0].decode("ascii")] += 1
    return {"header": columns, "row_labels": dict(sorted(counts.items()))}


def audit_road(do_extract):
    source = EXTERNAL / "road" / "road.zip"
    destination = source.parent / "extracted"
    with zipfile.ZipFile(source) as archive:
        members = validate_members(archive)
        files = {m.filename: {"bytes": m.file_size, "compressed_bytes": m.compress_size,
                              "crc32": f"{m.CRC:08x}"} for m in members if not m.is_dir()}
        extraction = "read directly from validated ZIP; external destination outside writable roots"
        if do_extract:
            extract_road(archive, members, destination)
            extraction = "extracted to new external destination"
        captures = {}
        role_counts = {role: Counter() for role in ("DEV", "TEST", "excluded")}
        decoded_labels_dev = {}
        for folder in ("ambient", "attacks"):
            metadata = json.loads(archive.read(f"road/{folder}/capture_metadata.json"))
            decoded_meta = json.loads(archive.read(f"road/signal_extractions/{folder}/metadata.json"))
            for name, fields in sorted(metadata.items()):
                kind = capture_type(name)
                role = proposed_road_role(name, kind)
                decoded = [f"road/signal_extractions/{group}/{name}.csv" for group in ("ambient", "attacks")
                           if f"road/signal_extractions/{group}/{name}.csv" in files]
                raw = f"road/{folder}/{name}.log"
                if raw not in files:
                    raise ValueError(f"Capture without raw file: {name}")
                captures[name] = {
                    "type": kind, "elapsed_seconds": fields["elapsed_sec"], "on_dyno": fields["on_dyno"],
                    "source_modified": fields.get("modified"), "metadata_interval_count": interval_count(
                        fields.get("injection_interval")), "raw": raw, "decoded": decoded,
                    "listed_in_decoded_metadata": name in decoded_meta, "proposed_role": role,
                }
                role_counts[role][kind] += 1
                if role == "DEV" and decoded:
                    decoded_labels_dev[name] = decoded_inventory(archive, decoded[-1])
        duplicates = []
        for name, capture in captures.items():
            copies = capture["decoded"]
            if len(copies) > 1:
                if any(files[copies[0]][key] != files[copies[1]][key] for key in ("bytes", "crc32")):
                    raise ValueError(f"Decoded copies differ: {name}")
                duplicates.append(name)
        dbc = archive.read("road/signal_extractions/DBC/anonymized.dbc").decode("utf-8")
        dbc_signals = re.findall(r'^\s*SG_\s+(\w+).*?"([^"]*)"', dbc, re.MULTILINE)
        return {
            "doi": "10.5281/zenodo.10462796", "licence": "CC BY 4.0", "vehicle_count": 1,
            "zip": {"bytes": source.stat().st_size, "sha256": digest(source, "sha256"),
                    "validated_members": len(members), "rejected_members": 0},
            "extraction": extraction, "extraction_destination": str(destination),
            "members": files, "captures": captures, "proposed_counts": role_counts,
            "decoded_duplicate_captures_by_crc32": sorted(duplicates),
            "decoded_labels_dev_only": decoded_labels_dev,
            "dbc": {"message_definitions": len(re.findall(r"^BO_", dbc, re.MULTILINE)),
                    "signal_definitions": len(dbc_signals),
                    "nonempty_units": sum(bool(unit) for _, unit in dbc_signals),
                    "named_signal_definitions": sum(not name.startswith("Unknown_")
                                                    for name, _ in dbc_signals)},
        }


def quantiles(values):
    if not values:
        return None
    ordered = sorted(values)
    return {
        label: round(statistics.quantiles(ordered, n=100, method="inclusive")[pct - 1], 6)
        if 0 < pct < 100 and len(ordered) > 1 else round(ordered[0 if pct < 100 else -1], 6)
        for label, pct in (("min", 0), ("p25", 25), ("median", 50), ("p75", 75), ("max", 100))
    }


@dataclass
class Segment:
    cycle: int
    step: int
    first: list[bytes]
    last: list[bytes]
    n: int
    rest_samples: list[tuple]

    @property
    def start(self):
        return float(self.first[0])

    @property
    def end(self):
        return float(self.last[0])

    @property
    def duration(self):
        return self.end - self.start

    @property
    def first_current(self):
        return float(self.first[2])

    @property
    def last_current(self):
        return float(self.last[2])

    @property
    def is_rest(self):
        return bool(self.rest_samples) and len(self.rest_samples) == self.n


def read_segments(path):
    with path.open("rb") as handle:
        header = next(handle).decode("utf-8-sig").strip().split(",")
        if header != CELL_HEADER:
            raise ValueError(f"Unexpected schema in {path.name}: {header}")
        for label, rows in groupby(handle, lambda line: tuple(line.rstrip().rsplit(b",", 2)[1:])):
            cycle, step = (int(float(field)) for field in label)
            first = last = next(rows).split(b",")
            n = 1
            rest_samples = []
            if step in {0, 2, 3, 7, 8, 9} and abs(float(first[2])) <= REST_CURRENT_TOLERANCE_MA:
                for row in chain((first,), (line.split(b",") for line in rows)):
                    if abs(float(row[2])) <= REST_CURRENT_TOLERANCE_MA:
                        rest_samples.append((float(row[0]), float(row[1]), float(row[2]), float(row[7])))
                    last = row
                    n += 1
                n -= 1
            else:
                for line in rows:
                    last = line.split(b",")
                    n += 1
            yield Segment(cycle, step, first, last, n, rest_samples)


def takeoff_candidates(segments):
    for index, segment in enumerate(segments):
        if segment.step != 4 or segment.first_current > -4000:
            continue
        recent_rest = (index > 0 and segments[index - 1].step == 3 and segments[index - 1].is_rest
                       and 0 <= segment.start - segments[index - 1].end <= 35)
        next_steps = [item.step for item in segments[index + 1:index + 3]]
        recognizable = (abs(segment.duration - 75) <= 2 and next_steps == [5, 6]
                        and segments[index + 1].first_current < -3000
                        and segments[index + 2].first_current < -4000)
        if recent_rest or recognizable:
            yield index


def is_rpt_start(segment):
    return (segment.step in {3, 4} and 3000 <= segment.duration <= 3700
            and -1000 <= segment.first_current <= -200 and -1000 <= segment.last_current <= -200)


def unpack_mission(segments, start, stop, rpt_starts, cell, ordinal):
    takeoff = segments[start]
    cruise = segments[start + 1] if start + 1 < stop and segments[start + 1].step == 5 else None
    landing = None
    cursor = start + (2 if cruise else 1)
    if cruise and cursor < stop:
        candidate = segments[cursor]
        if candidate.step == 6 and candidate.first_current < -4000:
            landing = candidate
            cursor += 1
    rests = []
    if landing:
        while cursor < stop and segments[cursor].step in {7, 8, 9} and segments[cursor].is_rest:
            rests.append(segments[cursor])
            cursor += 1
    charge_cursor = cursor
    while cursor < stop and segments[cursor].step in {0, 1} and segments[cursor].first_current > 0:
        cursor += 1
    charge = segments[charge_cursor:cursor]
    post_charge = segments[cursor] if (
        charge and cursor < stop and segments[cursor].step in {2, 3} and segments[cursor].is_rest
    ) else None
    flags = []
    if abs(takeoff.duration - 75) > 2:
        flags.append("nonstandard_takeoff")
    if not cruise or abs(cruise.duration - CRUISE_SECONDS.get(cell, 800)) > 2:
        flags.append("missing_or_nonstandard_cruise")
    if not landing or abs(landing.duration - 105) > 2:
        flags.append("missing_or_nonstandard_landing")
    phases = [phase for phase in (takeoff, cruise, landing) if phase]
    if any(not 0 <= right.start - left.end <= 35 for left, right in zip(phases, phases[1:])):
        flags.append("discharge_phase_time_discontinuity")
    if not rests:
        flags.append("missing_post_landing_rest")
    if rests and not 0 <= rests[0].start - landing.end <= MAX_WINDOW_GAP_SECONDS:
        flags.append("late_or_nonmonotonic_rest_start")
    if not charge or {phase.step for phase in charge} != {0, 1}:
        flags.append("missing_or_partial_cc_cv_charge")
    elif [phase.step for phase in charge] != [0, 1]:
        flags.append("fragmented_charge")
    if not post_charge:
        flags.append("missing_post_charge_rest")
    flagged_cycles = READ_ME_ISSUES.get(cell, set())
    attached = phases + rests + charge + ([post_charge] if post_charge else [])
    if any(phase.cycle in flagged_cycles for phase in attached):
        flags.append("readme_cycle_number_match")
    pending_rpt = bisect_left(rpt_starts, start + 1)
    has_following_rpt = pending_rpt < len(rpt_starts) and rpt_starts[pending_rpt] < stop
    if has_following_rpt:
        flags.append("characterization_follows")
    observed = [row for rest in rests for row in rest.rest_samples]
    deltas = [b[0] - a[0] for a, b in zip(observed, observed[1:])]
    if any(dt < 0 or dt > MAX_WINDOW_GAP_SECONDS for dt in deltas):
        flags.append("rest_sampling_discontinuity")
    complete = bool(landing and rests and {phase.step for phase in charge} == {0, 1} and post_charge)
    if complete and any(flag in flags for flag in (
        "nonstandard_takeoff", "missing_or_nonstandard_cruise", "missing_or_nonstandard_landing",
        "discharge_phase_time_discontinuity", "late_or_nonmonotonic_rest_start"
    )):
        complete = False

    changes = None
    window_issue = None
    disqualifying = {"nonstandard_takeoff", "missing_or_nonstandard_cruise",
                     "missing_or_nonstandard_landing", "discharge_phase_time_discontinuity",
                     "late_or_nonmonotonic_rest_start", "readme_cycle_number_match"}
    if not observed:
        window_issue = "no observed rest"
    elif disqualifying.intersection(flags):
        window_issue = "discharge or README flag"
    else:
        changes, window_issue = rest_changes(observed)
    rest_summary = None
    if observed:
        positive_dt = [dt for dt in deltas if dt > 0]
        rests_fields = [
            [part.cycle, part.step, round(part.start, 6), round(part.duration, 6), part.n]
            for part in rests
        ]
        rest_summary = {
            "runs": rests_fields, "observed_span_s": round(observed[-1][0] - observed[0][0], 6),
            "first_sample_after_landing_s": round(observed[0][0] - landing.end, 6),
            "median_positive_step_s": round(statistics.median(positive_dt), 6) if positive_dt else None,
            "max_step_s": round(max(positive_dt), 6) if positive_dt else None,
        }
    return {
        "mission": ordinal, "takeoff_tester_cycle": takeoff.cycle, "complete": complete,
        "takeoff_start_s": round(takeoff.start, 6), "cruise_start_s": round(cruise.start, 6) if cruise else None,
        "landing_start_s": round(landing.start, 6) if landing else None,
        "landing_end_s": round(landing.end, 6) if landing else None,
        "charge_start_s": round(charge[0].start, 6) if charge else None,
        "post_charge_rest_start_s": round(post_charge.start, 6) if post_charge else None,
        "post_landing_rest": rest_summary, "flags": flags, "window_exclusion": window_issue,
    }, changes


def rest_changes(samples):
    start = samples[0]
    target = start[0] + REST_WINDOW_SECONDS
    before = start
    for after in samples[1:]:
        if not math.isfinite(after[0]) or not 0 <= after[0] - before[0] <= MAX_WINDOW_GAP_SECONDS:
            return None, "gap or reversed time within window"
        if after[0] >= target:
            fraction = (target - before[0]) / (after[0] - before[0])
            end_v = before[1] + fraction * (after[1] - before[1])
            end_t = before[3] + fraction * (after[3] - before[3])
            changes = (start[3] - end_t, 1000 * (end_v - start[1]))
            if all(map(math.isfinite, changes)):
                return changes, None
            return None, "nonfinite voltage or temperature endpoint"
        before = after
    return None, "rest shorter than 600 seconds"


def audit_cell(path):
    cell = path.stem
    segments = list(read_segments(path))
    starts = list(takeoff_candidates(segments))
    rpt_starts = [i for i, segment in enumerate(segments) if is_rpt_start(segment)]
    missions = []
    changes = []
    for number, (start, stop) in enumerate(zip(starts, starts[1:] + [len(segments)]), 1):
        mission, change = unpack_mission(segments, start, stop, rpt_starts, cell, number)
        missions.append(mission)
        if change is not None:
            changes.append(change)
    rests = [mission["post_landing_rest"] for mission in missions if mission["post_landing_rest"]]
    last = segments[-1]
    end_discharge = next((item for item in reversed(segments) if item.last_current < -100), None)
    last_landing = next((mission for mission in reversed(missions) if mission["landing_end_s"] is not None), None)
    last_landing_segment = next((item for item in reversed(segments)
                                 if last_landing and round(item.end, 6) == last_landing["landing_end_s"]
                                 and item.step == 6 and item.last_current < -4000), None)
    return {
        "rows": sum(s.n for s in segments), "time_first_s": segments[0].start, "time_last_s": last.end,
        "mission_attempts": len(missions), "complete_missions": sum(m["complete"] for m in missions),
        "rest_events": len(rests), "rest_runs": sum(len(r["runs"]) for r in rests),
        "rest_duration_s": quantiles([r["observed_span_s"] for r in rests]),
        "rest_median_sample_step_s": quantiles([r["median_positive_step_s"] for r in rests
                                                if r["median_positive_step_s"] is not None]),
        "rest_first_sample_lag_s": quantiles([r["first_sample_after_landing_s"] for r in rests]),
        "rpt_start_count": len(rpt_starts),
        "split_eligible_missions": sum(m["complete"] and not m["window_exclusion"]
                                       and "fragmented_charge" not in m["flags"] for m in missions),
        "rpt_start_candidates": [{"cycle": segments[i].cycle, "time_s": round(segments[i].start, 6),
                                  "record_segment": i + 1}
                                 for i in rpt_starts],
        "flag_counts": dict(Counter(flag for mission in missions for flag in mission["flags"])),
        "window_exclusions": dict(Counter(m["window_exclusion"] for m in missions if m["window_exclusion"])),
        "end": {
            "last_step": last.step, "last_tester_cycle": last.cycle,
            "last_state": "rest" if last.is_rest else ("charge" if last.last_current > 1 else "discharge"),
            "last_voltage_v": float(last.last[1]), "last_mission_ordinal": len(missions) or None,
            "last_mission_flags": missions[-1]["flags"] if missions else [],
            "last_landing_duration_s": round(last_landing_segment.duration, 6) if last_landing_segment else None,
            "last_landing_voltage_v": float(last_landing_segment.last[1]) if last_landing_segment else None,
            "last_discharge_step": end_discharge.step if end_discharge else None,
            "last_discharge_voltage_v": float(end_discharge.last[1]) if end_discharge else None,
            "source_end_of_life_criterion": None,
        },
        "missions": missions,
    }, changes


def feasibility(by_cell):
    results = {}
    for column, metric in enumerate(("temperature_drop_c", "voltage_rise_mv")):
        series = {cell: [window[column] for window in windows] for cell, windows in by_cell.items() if windows}
        medians = {cell: statistics.median(values) for cell, values in series.items()}
        result = {
            "per_cell": {cell: {"n": len(values), **quantiles(values)} for cell, values in series.items()},
            "pooled": quantiles([value for values in series.values() for value in values]),
            "between_cell_medians_equal_weight": quantiles(list(medians.values())),
            "within_cell_deviations_from_own_median": quantiles([
                value - medians[cell] for cell, values in series.items() for value in values
            ]),
        }
        results[metric] = result
    return {"label": "descriptive, DEV units only", "window_seconds": REST_WINDOW_SECONDS, **results}


def audit_evtol():
    root = EXTERNAL / "cmu_evtol"
    manifest = root / "manifest.txt"
    inventory = {}
    for line in manifest.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        name, _, expected = line.split()
        if name in inventory:
            raise ValueError(f"Duplicate CMU manifest filename: {name}")
        inventory[name] = verified_file(root, name, "md5", expected)
    cell_names = sorted(Path(name).stem for name in inventory if re.fullmatch(r"VAH[0-9]{2}\.csv", name))
    dev = {}
    changes = {}
    for cell in cell_names:
        if cell not in HELD_CELLS and inventory[f"{cell}.csv"]["status"] == "ok":
            dev[cell], changes[cell] = audit_cell(root / f"{cell}.csv")
    impedance = {}
    for cell in dev:
        name = f"{cell}_impedance.csv"
        if name in inventory and inventory[name]["status"] == "ok":
            with (root / name).open(encoding="utf-8-sig", newline="") as handle:
                rows = csv.reader(handle)
                impedance[cell] = {"header": next(rows), "rows": sum(bool(row) for row in rows)}
    return {
        "doi": "10.1184/R1/14226830.v3", "licence": "CC BY 4.0",
        "manifest": {"bytes": manifest.stat().st_size, "sha256": digest(manifest, "sha256")},
        "files": inventory, "cell_schema": CELL_HEADER, "chamber_setpoints_c": CHAMBER_C,
        "readme_flagged_tester_cycle_numbers": {cell: sorted(v) for cell, v in READ_ME_ISSUES.items()},
        "impedance_files_absent_from_manifest": [cell for cell in cell_names
                                                  if f"{cell}_impedance.csv" not in inventory],
        "impedance_dev": impedance, "dev_cells": dev, "test_cells_metadata_only": sorted(HELD_CELLS),
        "mission_rest_run_fields": ["tester_cycle", "Ns", "start_s", "observed_span_s", "sample_count"],
        "split_proposal": {
            "dev_cells": sorted(set(cell_names) - HELD_CELLS), "test_cells": sorted(HELD_CELLS),
            "reference_first_eligible_missions_per_cell": REFERENCE_MISSIONS,
            "evaluation_last_eligible_missions_per_cell": EVAL_MISSIONS,
            "test_reference_target": len(HELD_CELLS) * REFERENCE_MISSIONS,
            "test_evaluation_target": len(HELD_CELLS) * EVAL_MISSIONS,
            "dev_reference_target": len(dev) * REFERENCE_MISSIONS,
            "dev_evaluation_target": len(dev) * EVAL_MISSIONS,
            "dev_cells_with_enough_eligible_missions": sum(
                audit["split_eligible_missions"] >= REFERENCE_MISSIONS + EVAL_MISSIONS
                for audit in dev.values()),
        },
        "feasibility": feasibility(changes),
    }


def inspect_mat(path):
    def describe(array, depth=0):
        result = {"shape": list(array.shape), "dtype": str(array.dtype)}
        if depth < 4 and array.dtype.names:
            result["fields"] = {name: describe(array[name], depth + 1) for name in array.dtype.names}
        elif depth < 4 and array.dtype.kind == "O" and array.size == 1:
            item = array.flat[0]
            if hasattr(item, "shape"):
                result["item"] = describe(item, depth + 1)
        return result

    try:
        from scipy.io import loadmat
        return {"reader": "scipy.io.loadmat", "variables": {
            name: describe(value) for name, value in loadmat(path).items() if not name.startswith("__")
        }}
    except (ImportError, NotImplementedError, ValueError) as scipy_error:
        try:
            import h5py
            variables = {}
            with h5py.File(path, "r") as handle:
                def add(name, link):
                    if isinstance(link, h5py.HardLink):
                        item = handle[name]
                        if isinstance(item, h5py.Dataset):
                            variables[name] = {"shape": list(item.shape), "dtype": str(item.dtype)}
                handle.visititems_links(add)
            return {"reader": "h5py", "variables": variables}
        except (ImportError, OSError, AttributeError) as hdf_error:
            return {"reader": None, "errors": [str(scipy_error), str(hdf_error)]}


def audit_selim():
    root = EXTERNAL / "selim_fdi"
    metadata_path = root / "metadata.json"
    manifest_path = root / "manifest.txt"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8-sig"))
    inventory = {}
    for item in metadata["files"]:
        name = item["filename"]
        details = item["content_details"]
        expected_size = details["size"]
        info = verified_file(root, name, "sha256", details["sha256_hash"], expected_size)
        info["expected_bytes"] = expected_size
        if info["status"] == "ok":
            info["mat_structure"] = inspect_mat(root / name)
        elif info["sha256"] == HTTP_502_FINGERPRINT:
            info["short_download_text"] = "error code: 502"
        inventory[name] = info
    return {
        "doi": metadata["doi"]["id"], "title": metadata["name"], "licence": metadata["data_licence"]["short_name"],
        "published": metadata["publish_date"], "case_variant_files": inventory,
        "metadata_files": {path.name: {"bytes": path.stat().st_size, "sha256": digest(path, "sha256")}
                           for path in (metadata_path, manifest_path)},
        "valid_mat_files": sum(file["status"] == "ok" for file in inventory.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract-road", action="store_true",
                        help="extract into the requested external directory when it is writable")
    args = parser.parse_args()
    audit = {"phase": "P1 acquisition audit", "proposals_applied": False}
    audit["road"] = audit_road(args.extract_road)
    audit["selim"] = audit_selim()
    audit["cmu_evtol"] = audit_evtol()
    OUTPUT.parent.mkdir(exist_ok=True)
    # Publish only after the audit finishes and the JSON serializes successfully.
    temporary = OUTPUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(audit, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
