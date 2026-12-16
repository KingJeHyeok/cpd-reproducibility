"""Prepare the fixed P1b splits with python -I analysis/cpd/p1b_prepare.py."""

from array import array
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
from itertools import accumulate, combinations, islice
import hashlib
import json
import math
from pathlib import Path
import re
import runpy
import statistics
import struct
import sys
import zipfile


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EVTOL = Path("C:/BMS/external/cmu_evtol")
ROAD = Path("C:/BMS/external/road/road.zip")
DERIVED = HERE / "derived"
AUDIT = HERE / "out" / "p1_audit.json"
DBC_MEMBER = "road/signal_extractions/DBC/anonymized.dbc"
TEST_CELLS = {"VAH17", "VAH22", "VAH24", "VAH25"}
TEST_AMBIENT = {
    "ambient_dyno_drive_basic_short", "ambient_dyno_drive_extended_long",
    "ambient_dyno_idle_radio_infotainment", "ambient_dyno_reverse",
    "ambient_highway_street_driving_diagnostics",
}
TEST_FABRICATIONS = {
    "correlated_signal_attack_3", "max_engine_coolant_temp_attack",
    "max_speedometer_attack_3", "reverse_light_off_attack_3", "reverse_light_on_attack_3",
}
P1 = runpy.run_path(str(HERE / "p1_audit.py"))
GAP = P1["MAX_WINDOW_GAP_SECONDS"]
WINDOW = P1["REST_WINDOW_SECONDS"]
PHASE_FLAGS = (
    "nonstandard_takeoff", "missing_or_nonstandard_cruise", "missing_or_nonstandard_landing",
    "discharge_phase_time_discontinuity", "late_or_nonmonotonic_rest_start",
)
NPY_TYPES = {"b": "|i1", "B": "|u1", "i": "<i4", "I": "<u4", "q": "<i8", "d": "<f8"}
CONDITION_FIELDS = (
    "discharge_energy_wh", "discharge_charge_ah", "mean_discharge_current_a",
    "peak_discharge_current_a", "flight_duration_s", "end_discharge_voltage_v",
    "rest_start_temperature_c", "rest_start_voltage_v", "chamber_setpoint_c",
)


def file_hash(path, algorithm="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def write_array(archive, name, values, shape=None):
    """Write NumPy's public, unpickled NPY 1.0 layout using the standard library."""
    shape = (len(values),) if shape is None else shape
    dtype = NPY_TYPES[values.typecode]
    if math.prod(shape) != len(values) or values.itemsize != int(dtype[-1]):
        raise ValueError(f"Array shape or item size mismatch: {name}")
    if sys.byteorder != "little" and values.itemsize > 1:
        values = values[:]
        values.byteswap()
    header = repr({"descr": dtype, "fortran_order": False, "shape": shape}).encode("ascii")
    header += b" " * (-(len(header) + 11) % 64) + b"\n"
    with archive.open(f"{name}.npy", "w") as stream:
        stream.write(b"\x93NUMPY\x01\x00" + struct.pack("<H", len(header)) + header)
        stream.write(memoryview(values).cast("B"))


def write_archive(path, metadata, arrays):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".npz.tmp")
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
            with archive.open("metadata.json", "w") as stream:
                stream.write(json.dumps(metadata, separators=(",", ":"), allow_nan=False).encode("utf-8"))
            for name, values, shape in arrays:
                write_array(archive, name, values, shape)
        sha256 = file_hash(temporary)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return {"path": path.relative_to(REPO).as_posix(), "sha256": sha256}


def window_exclusion(observed, flags):
    if not observed:
        return "no observed rest"
    if any(flag in flags for flag in (*PHASE_FLAGS, "readme_cycle_number_match")):
        return "discharge or README flag"
    first = previous = observed[0]
    for current in islice(observed, 1, None):
        if not math.isfinite(current[0]) or not 0 <= current[0] - previous[0] <= GAP:
            return "gap or reversed time within window"
        if current[0] >= first[0] + WINDOW:
            endpoints = (row[column] for row in (first, previous, current) for column in (1, 3))
            if not all(map(math.isfinite, endpoints)):
                return "nonfinite voltage or temperature endpoint"
            return None
        previous = current
    return "rest shorter than 600 seconds"


def mission_parts(segments, start, stop, rpt_starts, cell, number, protocol):
    takeoff, cruise, landing = flight_parts(segments, start, stop)
    cursor = start + 1
    cursor += int(cruise is not None) + int(landing is not None)
    rest_start = cursor
    while (landing and cursor < stop and segments[cursor].step in {7, 8, 9}
           and segments[cursor].is_rest):
        cursor += 1
    charge_start = cursor
    while cursor < stop and segments[cursor].step in {0, 1} and segments[cursor].first_current > 0:
        cursor += 1
    rests = segments[rest_start:charge_start]
    charge = segments[charge_start:cursor]
    post_charge = segments[cursor] if (
        charge and cursor < stop and segments[cursor].step in {2, 3} and segments[cursor].is_rest
    ) else None
    flags = []
    if abs(takeoff.duration - 75) > 2:
        flags.append(PHASE_FLAGS[0])
    nominal_cruise = P1["CRUISE_SECONDS"].get(cell, 1000 if cell == "VAH22" else 800)
    if not cruise or abs(cruise.duration - nominal_cruise) > 2:
        flags.append(PHASE_FLAGS[1])
    if not landing or abs(landing.duration - 105) > 2:
        flags.append(PHASE_FLAGS[2])
    phases = [part for part in (takeoff, cruise, landing) if part]
    if any(not 0 <= right.start - left.end <= GAP for left, right in zip(phases, phases[1:])):
        flags.append(PHASE_FLAGS[3])
    if not rests:
        flags.append("missing_post_landing_rest")
    if rests and not 0 <= rests[0].start - landing.end <= GAP:
        flags.append(PHASE_FLAGS[4])
    charge_steps = [part.step for part in charge]
    has_cc_cv = set(charge_steps) == {0, 1}
    if not has_cc_cv:
        flags.append("missing_or_partial_cc_cv_charge")
    elif charge_steps != [0, 1]:
        flags.append("fragmented_charge")
    if not post_charge:
        flags.append("missing_post_charge_rest")
    attached = phases + rests + charge + ([post_charge] if post_charge else [])
    readme_cycles = sorted({part.cycle for part in attached} & P1["READ_ME_ISSUES"].get(cell, set()))
    if readme_cycles:
        flags.append("readme_cycle_number_match")
    rpt = bisect_right(rpt_starts, start)
    if rpt < len(rpt_starts) and rpt_starts[rpt] < stop:
        flags.append("characterization_follows")
    observed = [row for part in rests for row in part.rest_samples]
    if any(not 0 <= right[0] - left[0] <= GAP for left, right in zip(observed, islice(observed, 1, None))):
        flags.append("rest_sampling_discontinuity")
    complete = bool(landing and rests and has_cc_cv and post_charge and not set(PHASE_FLAGS) & set(flags))
    issue = window_exclusion(observed, flags)
    reasons = []
    if not complete:
        reasons.append("incomplete P1 mission")
    if charge_steps != [0, 1]:
        reasons.append("charge is not exactly one CC run followed by one CV run")
    if issue:
        reasons.append(issue)
    mission = {
        "cell": cell,
        "mission_index": number,
        "cycle_counter": takeoff.cycle,
        "readme_protocol": protocol,
        "readme_flagged_cycle_matches": readme_cycles,
        "rest_duration_s": observed[-1][0] - observed[0][0] if observed else None,
        "chamber_setpoint_c": P1["CHAMBER_C"].get(cell),
        "eligible": not reasons,
        "eligibility_reasons": reasons or ["meets P1 eligibility rules"],
        "window_exclusion": issue,
        "complete": complete,
        "flags": flags,
    }
    return mission, observed, charge_start, cursor


def flight_parts(segments, start, stop):
    cruise = segments[start + 1] if start + 1 < stop and segments[start + 1].step == 5 else None
    landing = segments[start + 2] if (
        cruise and start + 2 < stop and segments[start + 2].step == 6
        and segments[start + 2].first_current < -4000
    ) else None
    return segments[start], cruise, landing


def discharge_conditions(rows):
    """Integrate positive discharge magnitudes on the tester's elapsed-time axis."""
    previous_t, previous_v, previous_i = first = next(rows)
    previous_i = max(-previous_i / 1000, 0.0)
    charge_as = energy_ws = 0.0
    peak_a = previous_i
    for time_s, voltage_v, current_ma in rows:
        current_a = max(-current_ma / 1000, 0.0)
        dt = time_s - previous_t
        if not all(map(math.isfinite, (time_s, voltage_v, current_ma))) or not 0 <= dt <= GAP:
            return (None,) * 6
        charge_as += dt * (previous_i + current_a) / 2
        energy_ws += dt * (previous_i * previous_v + current_a * voltage_v) / 2
        peak_a = max(peak_a, current_a)
        previous_t, previous_v, previous_i = time_s, voltage_v, current_a
    duration_s = previous_t - first[0]
    if not all(map(math.isfinite, first)) or duration_s <= 0:
        return (None,) * 6
    return energy_ws / 3600, charge_as / 3600, charge_as / duration_s, peak_a, duration_s, previous_v


def condition_rows(path):
    cell = path.stem
    segments = list(P1["read_segments"](path))
    starts = list(P1["takeoff_candidates"](segments))
    offsets = list(accumulate((part.n for part in segments), initial=0))
    with path.open("rb") as stream:
        next(stream)
        position = 0
        for number, (start, stop) in enumerate(zip(starts, starts[1:] + [len(segments)]), 1):
            _, _, landing = flight_parts(segments, start, stop)
            values = (None,) * 8
            if landing:
                first, end = offsets[start], offsets[start + 3]
                for _ in islice(stream, first - position):
                    pass
                # Consume the whole range even if an invalid row invalidates its integration.
                rows = [tuple(map(float, line.split(b",", 3)[:3]))
                        for line in islice(stream, end - first)]
                if len(rows) != end - first:
                    raise ValueError(f"Truncated discharge in {cell} mission {number}")
                position = end
                rest = segments[start + 3] if start + 3 < stop else None
                rest_start = (None, None)
                if rest and rest.step in {7, 8, 9} and rest.is_rest and rest.rest_samples:
                    first_rest = rest.rest_samples[0]
                    rest_start = tuple(value if math.isfinite(value) else None
                                       for value in (first_rest[3], first_rest[1]))
                values = (*discharge_conditions(iter(rows)), *rest_start)
            yield (number, *values, P1["CHAMBER_C"].get(cell))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8"))


def prepare_h1_conditions(split):
    manifest = json.loads((HERE / "out" / "p1b_manifest.json").read_text(encoding="utf-8"))
    entries = manifest["evtol"]["cells"][split]
    folder = DERIVED / ("evtol_conditions" if split == "DEV" else "evtol_segments_test")
    if (split == "DEV" and TEST_CELLS.intersection(entries)) or (split == "TEST" and set(entries) != TEST_CELLS):
        raise ValueError("Unexpected eVTOL condition split")
    _write_h1_conditions(entries, folder, HERE / "out" / f"h1_conditions_{split.lower()}.json", split)


def _write_h1_conditions(entries, folder, manifest_path, split):
    result = {}
    for cell, expected in sorted(entries.items()):
        if not re.fullmatch(r"VAH\d{2}", cell):
            raise ValueError(f"Unsafe eVTOL source cell {cell}")
        source = EVTOL / f"{cell}.csv"
        if file_hash(source, "md5") != expected["source_md5"]:
            raise ValueError(f"{source.name} differs from P1b")
        rows = list(condition_rows(source))
        if len(rows) != expected["mission_count"]:
            raise ValueError(f"Mission count differs from P1b for {cell}")
        path = folder / f"{cell}.conditions.json"
        write_json(path, {"fields": ["mission_index", *CONDITION_FIELDS], "rows": rows})
        result[cell] = {"mission_count": len(rows), "sha256": file_hash(path)}
        print(f"H1 conditions {split} {cell} {len(rows)} {result[cell]['sha256']}", flush=True)
    write_json(manifest_path, result)


def charge_rows(path, boundaries, destinations, columns, phases):
    """Read selected CC/CV rows by source index so restarted clocks stay unambiguous."""
    with path.open("rb") as stream:
        next(stream)
        row_index = 0
        for start, stop, phase in boundaries:
            destination = next(destinations)
            selected = islice(stream, start - row_index, stop - row_index)
            offset = destination
            for line in selected:
                fields = line.split(b",")
                for column, value in zip(columns, (fields[0], fields[1], fields[2], fields[7])):
                    column[offset] = float(value)
                phases[offset] = phase
                offset += 1
            if offset != destination + stop - start:
                raise ValueError(f"Truncated charge run in {path.name}")
            row_index = stop


def prepare_cell(path, split, protocol, p1_cell):
    cell = path.stem
    segments = list(P1["read_segments"](path))
    row_offsets = list(accumulate((part.n for part in segments), initial=0))
    starts = list(P1["takeoff_candidates"](segments))
    rpt_starts = [index for index, part in enumerate(segments) if P1["is_rpt_start"](part)]
    columns = [array("d") for _ in range(4)]
    phases = array("B")
    boundaries, destinations, missions = [], [], []
    for number, (start, stop) in enumerate(zip(starts, starts[1:] + [len(segments)]), 1):
        mission, observed, charge_start, charge_stop = mission_parts(
            segments, start, stop, rpt_starts, cell, number, protocol,
        )
        mission["offset"] = len(phases)
        for column, samples in zip(columns, zip(*observed)):
            column.extend(samples)
        phases.extend(bytes(len(observed)))
        mission["rest_sample_count"] = len(observed)
        for index in range(charge_start, charge_stop):
            part = segments[index]
            boundaries.append((row_offsets[index], row_offsets[index + 1], part.step + 1))
            destinations.append(len(phases))
            for column in columns:
                column.extend(array("d", [0]) * part.n)
            phases.extend(bytes(part.n))
        mission["sample_count"] = len(phases) - mission["offset"]
        missions.append(mission)
        if p1_cell is not None:
            previous = p1_cell["missions"][number - 1]
            actual = tuple(mission[key] for key in ("complete", "flags", "window_exclusion"))
            expected = tuple(previous[key] for key in ("complete", "flags", "window_exclusion"))
            p1_rest = previous["post_landing_rest"]
            if (actual != expected or len(observed) != (sum(run[4] for run in p1_rest["runs"]) if p1_rest else 0)
                    or mission["cycle_counter"] != previous["takeoff_tester_cycle"]):
                raise ValueError(f"Segmentation differs from P1 for {cell} mission {number}")
    charge_rows(path, boundaries, iter(destinations), columns, phases)
    summary = {"mission_count": len(missions)}
    if p1_cell is not None:
        summary.update({
            "eligible_missions": sum(item["eligible"] for item in missions),
            "complete_missions": sum(item["complete"] for item in missions),
            "missions_with_rest": sum(item["rest_sample_count"] > 0 for item in missions),
            "missions_with_charge": sum(item["sample_count"] > item["rest_sample_count"] for item in missions),
            "samples": len(phases),
        })
        if (summary["mission_count"], summary["eligible_missions"]) != (
            p1_cell["mission_attempts"], p1_cell["split_eligible_missions"],
        ):
            raise ValueError(f"Mission counts differ from P1 for {cell}")
    output = DERIVED / ("evtol_segments_test" if split == "TEST" else "evtol_segments") / f"{cell}.npz"
    arrays = [(name, values, None) for name, values in zip(("t", "V", "I", "T"), columns)]
    arrays.append(("phase", phases, None))
    return {**write_archive(output, {"missions": missions}, arrays), **summary}


def prepare_evtol(audit):
    readme = EVTOL / "README.txt"
    protocols = dict(re.findall(r"^(VAH\d{2})\.csv: (.+)$", readme.read_text(encoding="utf-8"), re.M))
    if file_hash(readme, "md5") != audit["files"]["README.txt"]["md5"]:
        raise ValueError("eVTOL README differs from P1")
    proposal = audit["split_proposal"]
    if set(proposal["test_cells"]) != TEST_CELLS or set(protocols) != TEST_CELLS | set(proposal["dev_cells"]):
        raise ValueError("Unexpected eVTOL source cells or split")
    files = {"DEV": {}, "TEST": {}}
    for cell, protocol in sorted(protocols.items()):
        split = "TEST" if cell in TEST_CELLS else "DEV"
        source = EVTOL / f"{cell}.csv"
        source_md5 = file_hash(source, "md5")
        if source_md5 != audit["files"][source.name]["md5"]:
            raise ValueError(f"{source.name} differs from P1")
        entry = prepare_cell(source, split, protocol, audit["dev_cells"].get(cell))
        files[split][cell] = {**entry, "source_md5": source_md5}
        print(f"eVTOL {split} {cell}: {entry['mission_count']} missions", flush=True)
    return files


MESSAGE = re.compile(r"BO_\s+(\d+)\s+(\w+):\s+(\d+)\s+\w+")
SIGNAL = re.compile(
    r'SG_\s+(\w+)\s*:\s*(\d+)\|(\d+)@([01])([+-])\s+'
    r'\(([^,]+),([^)]+)\)\s+\[[^\]]+\]\s+"[^"]*"\s+.+'
)


@dataclass(frozen=True)
class Signal:
    name: str
    little_endian: bool
    shift: int
    mask: int
    sign_bit: int
    factor: float
    offset: float


@dataclass
class Message:
    dlc: int
    signals: list[Signal]

    @property
    def array_type(self):
        if any(signal.factor != 1 or signal.offset != 0 for signal in self.signals):
            return "d"
        return "q" if any(signal.mask >= 2**31 for signal in self.signals) else "i"

    def decoder(self):
        # Compile bit plans once per message. The inner loop runs for every raw frame.
        positions = [(s.shift, s.mask, s.sign_bit, s.little_endian, s.factor, s.offset) for s in self.signals]
        if all(not little and factor == 1 and offset == 0 for _, _, _, little, factor, offset in positions):
            if all(sign == 0 for _, _, sign, _, _, _ in positions):
                unsigned = [(shift, mask) for shift, mask, *_ in positions]
                return lambda payload: [(payload >> shift) & mask for shift, mask in unsigned]
            signed = [(shift, mask, sign) for shift, mask, sign, *_ in positions]
            return lambda payload: [(((payload >> shift) & mask) ^ sign) - sign for shift, mask, sign in signed]

        def decode(payload):
            little_word = int.from_bytes(payload.to_bytes(self.dlc, "big"), "little")
            result = []
            for shift, mask, sign, little, factor, offset in positions:
                raw = ((((little_word if little else payload) >> shift) & mask) ^ sign) - sign
                result.append(raw if factor == 1 and offset == 0 else raw * factor + offset)
            return result

        return decode


def parse_dbc(source):
    messages = {}
    current = None
    for line in source.splitlines():
        line = line.strip()
        if line.startswith("BO_ "):
            match = MESSAGE.fullmatch(line)
            if not match:
                raise ValueError(f"Unsupported DBC message: {line}")
            can_id, dlc = int(match[1]), int(match[3])
            if can_id & 0x80000000:
                can_id &= 0x1FFFFFFF
            if can_id in messages:
                raise ValueError(f"Duplicate DBC ID {can_id}")
            current = messages[can_id] = Message(dlc, [])
        elif line.startswith("SG_ "):
            match = SIGNAL.fullmatch(line)
            if not match or current is None:
                raise ValueError(f"Unsupported DBC signal: {line}")
            name, start, width, order, sign, factor, offset = match.groups()
            start, width = int(start), int(width)
            little = order == "1"
            shift = start if little else 8 * current.dlc - (start ^ 7) - width
            if (width < 1 or shift < 0 or shift + width > 8 * current.dlc
                    or any(signal.name == name for signal in current.signals)):
                raise ValueError(f"Invalid or duplicate DBC signal: {line}")
            current.signals.append(Signal(
                name, little, shift, (1 << width) - 1,
                1 << (width - 1) if sign == "-" else 0, float(factor), float(offset),
            ))
    if not all(message.signals for message in messages.values()):
        raise ValueError("DBC has a message without signals")
    return messages


def read_label_rule(fields):
    interval = fields.get("injection_interval")
    if interval is None:
        return None
    low = math.ceil(Decimal(str(interval[0])) * 1_000_000)
    high = math.floor(Decimal(str(interval[1])) * 1_000_000)
    target = int(fields["injection_id"], 16)
    pattern = fields["injection_data_str"].upper()
    if low > high or not re.fullmatch(r"[X0-9A-F]+", pattern):
        raise ValueError("Invalid ROAD label metadata")
    mask = int(re.sub("[0-9A-F]", "F", pattern).replace("X", "0"), 16)
    bits = int(pattern.replace("X", "0"), 16)
    return low, high, target, len(pattern), mask, bits


class Verification:
    """Compare emitted DBC rows to the official CSV in order, with no numeric tolerance on values."""

    def __init__(self, reference, member):
        self.reference = reference
        self.member = member
        header = reference.readline().decode("utf-8-sig").strip().split(",")
        expected = ["Label", "Time", "ID", *(f"Signal_{slot}_of_ID" for slot in range(1, 23))]
        if header != expected:
            raise ValueError(f"Unexpected publisher CSV header: {member}")
        self.compared = self.matched = self.ids = self.slots = self.matched_slots = 0
        self.timestamps = self.labels = self.missing = 0
        self.timestamp_error = 0.0
        self.extra_decoded = 0

    def check(self, can_id, raw_time, decoded, label):
        row = self.reference.readline()
        if not row:
            self.extra_decoded += 1
            return
        fields = row.rstrip().rstrip(b",").split(b",")
        self.compared += 1
        same_id = int(fields[2]) == can_id
        self.ids += same_id
        time_error = abs(float(fields[1]) - raw_time)
        self.timestamp_error = max(time_error, self.timestamp_error)
        self.timestamps += int(time_error == 0)
        self.labels += int(int(fields[0]) == label)
        expected = [float(token) if token else math.nan for token in fields[3:]]
        while expected and math.isnan(expected[-1]):
            expected.pop()
        self.slots += max(len(expected), len(decoded))
        if same_id and expected == decoded:
            self.matched += 1
            self.matched_slots += len(decoded)
        elif same_id:
            self.matched_slots += sum(a == b for a, b in zip(expected, decoded))

    def finish(self):
        self.missing = sum(1 for _ in self.reference)
        rows = self.compared + self.extra_decoded + self.missing
        return {
            "publisher_csv_member": self.member,
            "rows_in_publisher_csv": self.compared + self.missing,
            "rows_compared": self.compared,
            "extra_decoded_rows": self.extra_decoded,
            "missing_decoded_rows": self.missing,
            "exact_id_and_signals_rows": self.matched,
            "exact_match_rate": self.matched / rows,
            "exact_id_rows": self.ids,
            "signal_slots_compared": self.slots,
            "signal_slots_exact": self.matched_slots,
            "exact_raw_float_timestamp_rows": self.timestamps,
            "max_abs_timestamp_difference_s": self.timestamp_error,
            "metadata_label_agreement_rows": self.labels,
        }


@dataclass
class SignalRows:
    ordinal: array
    values: array


def decode_capture(stream, messages, decoders, fields, kind, verifier, count_labels):
    frame_t, frame_id = array("d"), array("I")
    frame_label, status = array("B"), array("B")
    series = {can_id: SignalRows(array("I"), array(message.array_type)) for can_id, message in messages.items()}
    decoder_info = {can_id: (message.dlc * 2, decoders[can_id], series[can_id])
                    for can_id, message in messages.items()}
    rule = read_label_rule(fields)
    timestamp, _, _ = stream.peek(128).split(None, 2)
    origin = float(timestamp[1:-1])
    low, high, target, pattern_width, mask, bits = rule or (0, -1, -1, 0, 0, 0)
    for ordinal, line in enumerate(stream):
        timestamp, _, frame = line.split()
        raw_time = float(timestamp[1:-1]) - origin
        micros = round(raw_time * 1_000_000)
        identifier, payload = frame.split(b"#", 1)
        can_id = int(identifier, 16)
        frame_t.append(micros / 1_000_000)
        frame_id.append(can_id)
        label = int(can_id == target and low <= micros <= high and len(payload) == pattern_width
                    and int(payload, 16) & mask == bits)
        frame_label.append(label)
        entry = decoder_info.get(can_id)
        if entry is None:
            status.append(0)
            continue
        width, decoder, data = entry
        if len(payload) != width:
            status.append(1)
            continue
        decoded = decoder(int(payload, 16))
        status.append(2)
        data.ordinal.append(ordinal)
        data.values.extend(decoded)
        if verifier is not None:
            verifier.check(can_id, raw_time, decoded, label)
    counts = {
        "raw_rows": len(frame_t),
        "decoded_rows": status.count(2),
        "undefined_id_rows": status.count(0),
        "unexpected_dlc_rows": status.count(1),
    }
    if count_labels:
        counts["metadata_positive_rows"] = frame_label.count(1)
    if count_labels and rule is not None:
        target_rows = series.get(target)
        counts["decoded_metadata_positive_rows"] = (
            sum(frame_label[index] for index in target_rows.ordinal) if target_rows else 0
        )
    arrays = [("frame_t", frame_t, None), ("frame_id", frame_id, None),
              ("frame_label", frame_label, None), ("frame_decode_status", status, None)]
    signal_index = {}
    for can_id, rows in series.items():
        if not rows.ordinal:
            continue
        names = [signal.name for signal in messages[can_id].signals]
        key = f"id_{can_id:03x}"
        signal_index[key] = {"can_id": can_id, "signals": names}
        arrays.extend([
            (f"{key}_frame", rows.ordinal, None),
            (f"{key}_values", rows.values, (len(rows.ordinal), len(names))),
        ])
    metadata = {"capture_type": kind, "timestamp_origin_s": origin, "signals_by_id": signal_index}
    return counts, arrays, metadata, frame_t, series


def ambient_correlations(frame_t, series, messages):
    # Use one second or wider spacing on long runs, and exclude gaps in the raw frame stream.
    spacing = max(1, math.ceil(frame_t[-1] / 512))
    grid = []
    for time in range(spacing, math.floor(frame_t[-1]) + 1, spacing):
        frame = bisect_right(frame_t, time) - 1
        if frame >= 0 and time - frame_t[frame] <= 1:
            grid.append((time, frame))
    min_overlap = max(30, math.ceil(0.8 * len(grid)))
    signals = {}
    for can_id, data in series.items():
        if not data.ordinal:
            continue
        rows = []
        for time, frame in grid:
            row = bisect_right(data.ordinal, frame) - 1
            rows.append(row if row >= 0 and time - frame_t[data.ordinal[row]] <= 1 else None)
        if len(rows) - rows.count(None) < min_overlap:
            continue
        names = [signal.name for signal in messages[can_id].signals]
        for slot, name in enumerate(names):
            values = tuple(data.values[row * len(names) + slot] if row is not None else None for row in rows)
            observed = [value for value in values if value is not None]
            if min(observed) != max(observed):
                normalized = unit_centered(observed) if len(values) == len(observed) else None
                signals[f"0x{can_id:03X}/{name}"] = (values, normalized)
    edges = {}
    for (left, (a, a_full)), (right, (b, b_full)) in combinations(sorted(signals.items()), 2):
        if a_full is not None and b_full is not None:
            coefficient = math.sumprod(a_full, b_full)
        else:
            overlap = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
            if len(overlap) < min_overlap:
                continue
            common_a, common_b = map(unit_centered, zip(*overlap))
            if common_a is None or common_b is None:
                continue
            coefficient = math.sumprod(common_a, common_b)
        if abs(coefficient) >= 0.90:
            edges[left, right] = coefficient
    return edges, {"grid_samples": len(grid), "grid_spacing_s": spacing, "signals_compared": len(signals)}


def unit_centered(values):
    mean = math.fsum(values) / len(values)
    centered = [value - mean for value in values]
    norm = math.hypot(*centered)
    return tuple(value / norm for value in centered) if norm else None


def correlation_groups(by_pair):
    edges = {}
    for pair, coefficients in by_pair.items():
        consistent = max(
            ([item for item in coefficients if item[1] > 0], [item for item in coefficients if item[1] < 0]),
            key=len,
        )
        if len(consistent) < 3:
            continue
        edges[pair] = {
            "signals": list(pair),
            "median_r": round(statistics.median(value for _, value in consistent), 6),
            "supporting_captures": {capture: round(value, 6) for capture, value in consistent},
        }
    # Complete-link groups, so every reported pair within a group passed the recurrence rule.
    ordered = sorted(edges, key=lambda pair: (
        -len(edges[pair]["supporting_captures"]), -abs(edges[pair]["median_r"]), pair,
    ))
    joinable = sorted({signal for pair in ordered for signal in pair})
    assigned = set()
    groups = []
    for left, right in ordered:
        if left in assigned or right in assigned:
            continue
        group = [left, right]
        for signal in joinable:
            if signal not in assigned and signal not in group and all(
                tuple(sorted((signal, member))) in edges for member in group
            ):
                group.append(signal)
        assigned.update(group)
        groups.append({"signals": sorted(group), "pairs": [
            edges[pair] for pair in combinations(sorted(group), 2)
        ]})
    return groups


def prepare_road(audit):
    sha256 = file_hash(ROAD)
    if sha256 != audit["zip"]["sha256"]:
        raise ValueError("ROAD zip differs from P1")
    files = {"DEV": {}, "TEST": {}, "excluded": {}}
    by_pair = defaultdict(list)
    grid_details = {}
    with zipfile.ZipFile(ROAD) as archive:
        P1["validate_members"](archive)
        dbc_bytes = archive.read(DBC_MEMBER)
        messages = parse_dbc(dbc_bytes.decode("utf-8"))
        decoders = {identifier: message.decoder() for identifier, message in messages.items()}
        for folder in ("ambient", "attacks"):
            metadata = json.loads(archive.read(f"road/{folder}/capture_metadata.json"))
            for name, fields in sorted(metadata.items()):
                kind = P1["capture_type"](name)
                base = name.removesuffix("_masquerade")
                split = "TEST" if base in TEST_AMBIENT | TEST_FABRICATIONS else "DEV"
                if kind in {"fuzzing", "accelerator exploit"}:
                    split = "excluded"
                previous = audit["captures"][name]
                if (split, kind) != (previous["proposed_role"], previous["type"]):
                    raise ValueError(f"Split differs from P1 for {name}")
                if split == "excluded":
                    files[split][name] = kind
                    continue
                raw_member = previous["raw"]
                reference = previous["decoded"][-1] if previous["decoded"] else None
                with archive.open(raw_member) as stream:
                    if reference:
                        with archive.open(reference) as csv_stream:
                            verifier = Verification(csv_stream, reference)
                            decoded = decode_capture(stream, messages, decoders, fields, kind, verifier, split == "DEV")
                            verification = verifier.finish()
                    else:
                        decoded = decode_capture(stream, messages, decoders, fields, kind, None, split == "DEV")
                        verification = {"status": "no publisher decoded CSV"}
                counts, arrays, capture_metadata, frame_t, series = decoded
                if split == "DEV" and kind == "ambient":
                    edges, grid_details[name] = ambient_correlations(frame_t, series, messages)
                    for pair, value in edges.items():
                        by_pair[pair].append((name, value))
                capture_metadata.update({"capture": name, "source_zip_member": raw_member})
                path = DERIVED / ("road_test" if split == "TEST" else "road") / f"{name}.npz"
                files[split][name] = {
                    **write_archive(path, capture_metadata, arrays), "type": kind, "source_zip_member": raw_member,
                    "source_zip_member_crc32": f"{archive.getinfo(raw_member).CRC:08x}",
                    **counts, "verification": verification,
                }
                rate = verification.get("exact_match_rate")
                result = f"{rate:.6%} exact decode rows" if rate is not None else "no publisher CSV"
                print(f"ROAD {split} {name}: {counts['decoded_rows']} decoded rows, {result}", flush=True)
                del decoded, arrays, frame_t, series
    if set(audit["captures"]) != {name for partition in files.values() for name in partition}:
        raise ValueError("Capture inventory differs from P1")
    return {
        "source_zip_sha256": sha256,
        "dbc": {
            "member": DBC_MEMBER, "sha256": hashlib.sha256(dbc_bytes).hexdigest(),
            "messages": len(messages), "signals": sum(len(message.signals) for message in messages.values()),
        },
        "captures": files,
        "counts": {split: dict(Counter(
            entries.values() if split == "excluded" else (item["type"] for item in entries.values()),
        )) for split, entries in files.items()},
        "descriptive_dev_ambient": describe_correlations(by_pair, grid_details),
    }


def describe_correlations(by_pair, grid_details):
    return {
        "alignment": "Regular elapsed-time grid at 1 s or wider for at most 512 grid points. "
                     "Drop grid points with no raw frames in the previous second. For each ID use its latest "
                     "frame up to 1 s old. Require each pair to share at least 30 fresh points and at least "
                     "80% of the retained grid, and center both signals on that overlap.",
        "pair_rule": "Within-capture zero-lag Pearson |r| >= 0.90, same sign in at least 3 DEV ambient "
                     "captures. Every pair in a group meets that rule. "
                     "Anonymous values can share trends or encoding without a confirmed physical relationship.",
        "grid_by_capture": grid_details,
        "groups": correlation_groups(by_pair),
    }


def write_manifest(audit, evtol, road):
    manifest = {
        "phase": "P1b data preparation",
        "p1_audit_sha256": file_hash(AUDIT),
        "evtol": {
            "source_readme_md5": audit["cmu_evtol"]["files"]["README.txt"]["md5"],
            "cells": evtol,
            "counts": {split: {"cells": len(cells), "missions": sum(item["mission_count"] for item in cells.values())}
                       for split, cells in evtol.items()},
            "segmentation": {
                "source_order": "One-based takeoff attempt index in file order. Preserve original sample order "
                                "and experiment-relative seconds, including clock discontinuities.",
                "run_boundary": "Consecutive rows with the same raw tester cycle token and Ns form one run.",
                "takeoff": "P1 high-discharge Ns=4 at <= -4000 mA, with a preceding zero-current Ns=3 within "
                           "35 s or a nominal 75 s takeoff (+/- 2 s) followed by high-load cruise and landing.",
                "discharge": "Ns=5 cruise and high-discharge Ns=6 landing immediately follow. Nominal landing "
                             "105 s and cruise 800 s unless the README specifies otherwise. Nominal durations "
                             "use +/- 2 s, with phase gaps from 0 to 35 s. VAH22 uses its documented 1,000 s cruise.",
                "rest": "Immediately after landing, consecutive Ns=7/8/9 runs with every sample within "
                        "1 mA of zero. Rest duration is last minus first observed rest timestamp in seconds.",
                "charge": "Immediately following Ns=0/1 runs whose first current is positive, through the "
                          "last contiguous such run within the attempt. A following zero-current Ns=2/3 "
                          "run is required for P1 completeness and excluded from the sample arrays.",
                "eligibility": "P1 complete mission, exactly one CC then one CV run, no matched README cycle, "
                               "first rest within 0 to 35 s from landing end, and coverage to 600 s from the "
                               "first rest timestamp with steps from 0 to 35 s and finite endpoint V/T support. "
                               "Unmatched README notes and repeated raw cycle counters can make flags ambiguous.",
            },
            "storage": "NPZ arrays t (s), V (V), I (mA), T (degrees C) and phase (0 rest, 1 CC, 2 CV). "
                       "metadata.json lists mission offsets and counts for slicing all five arrays. "
                       "All P1 attempts remain indexed, including those with partial or empty segments.",
        },
        "road": {
            **road,
            "label_rule": "For an attack capture, label 1 when the original elapsed time in integer microseconds "
                          "is within the closed publisher injection interval, the CAN ID matches injection_id, "
                          "and every non-X nibble in injection_data_str matches. Other rows, including ambient, "
                          "receive 0. A matching frame may also occur naturally in a fabrication capture. "
                          "These are metadata-derived labels and do not use the publisher CSV as input.",
            "decoder_verification_rule": "Pair decodable frames and publisher CSV rows in capture order. "
                                         "An exact row has the same decimal ID and all the same nonmissing "
                                         "signal values in DBC declaration order. Compare values with exact "
                                         "numeric equality. Unpaired rows count against the rate. Timestamp "
                                         "and label agreements are separate checks. Identical CSV duplicates "
                                         "from P1's ZIP inventory are represented by one copy.",
            "storage": "Each NPZ has frame_t (elapsed seconds from raw capture start), frame_id (decimal), "
                       "frame_label, and frame_decode_status (0 undefined ID, 1 DLC mismatch, 2 decoded). "
                       "For each ID, id_<hex>_frame contains zero-based raw frame ordinals and "
                       "id_<hex>_values has one column per DBC signal. Use frame_t and frame_label at those "
                       "ordinals for the common per-ID time/label series. metadata.json gives the columns' names.",
        },
    }
    output = HERE / "out" / "p1b_manifest.json"
    temporary = output.with_suffix(".json.tmp")
    try:
        temporary.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    print(output, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sidecars = parser.add_mutually_exclusive_group()
    sidecars.add_argument("--h1-conditions-dev", action="store_const", dest="conditions", const="DEV")
    sidecars.add_argument("--h1-conditions-sealed", action="store_const", dest="conditions", const="TEST")
    args = parser.parse_args()
    if args.conditions:
        prepare_h1_conditions(args.conditions)
        return
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    evtol = prepare_evtol(audit["cmu_evtol"])
    road = prepare_road(audit["road"])
    write_manifest(audit, evtol, road)


if __name__ == "__main__":
    main()
