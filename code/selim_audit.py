"""Audit the four pinned Selim v2 MAT files, without running a detector."""

from __future__ import annotations

import hashlib
import io
import json
import math
from pathlib import Path
import struct
import zlib

import numpy as np


ROOT = Path("C:/BMS/external/selim_fdi")
SOURCES = {
    "Datamodel_with_noises_Case1.mat": "d0438c28a938d7ce6dfdb25d85277c964b0b5b210c0c92469b1cd5ba4c71d840",
    "Datamodel_with_noises_case1_updated.mat": "be4e5c08d2e8f2ef1f8b8e4b2435d968dd90af3e49e12b666a8c9be18af5983d",
    "Datamodel_with_noises_Case2.mat": "d1677dfbffe8fe179bea4e88dc77692bd5e284e915bacb44b99313e9c34e3395",
    "Datamodel_with_noises_case2_updated.mat": "a04d6e04e99a395b8b7f8e9c5adab58ca394b8282c5464d35243f60a79c82ac4",
}
NOISE_FIELDS = {"V": "voltageFDIA", "I": "currentFDIA"}
_STORAGE = {2: "u1", 4: "<u2", 5: "<i4", 6: "<u4", 9: "<f8"}
_LOG_PATHS = {
    "Voltage_Sensor.V": "BatterySOHEstimation/Voltage Sensor/V",
    "Controlled_Current_Source.i": "BatterySOHEstimation/Controlled Current Source/i",
}
_QUANTILES = (0, 0.05, 0.5, 0.95, 0.99, 1)


def _elements(data):
    """Read little-endian Level 5 elements, including compact tags."""
    pos = 0
    while pos < len(data):
        tag, size = struct.unpack_from("<II", data, pos)
        if tag >> 16:
            size = tag >> 16
            if size > 4:
                raise ValueError("Invalid compact MAT element")
            yield tag & 0xFFFF, data[pos + 4:pos + 4 + size]
            pos += 8
        else:
            start, end = pos + 8, pos + 8 + size
            if end > len(data):
                raise ValueError("Truncated MAT element")
            yield tag, data[start:end]
            # MATLAB's compressed top-level elements are not padded.
            pos = end if tag == 15 else (end + 7) & ~7


class _Matrix:
    def __init__(self, payload):
        if not payload:
            self.kind, self.name, self.shape, self.parts = 0, "", (0, 0), []
            return
        flags, *parts = _elements(payload)
        self.kind = flags[1][0]
        if self.kind == 17:  # mxOPAQUE has a different header from ordinary arrays.
            self.name = bytes(parts[0][1]).decode("ascii")
            self.shape = (1,)
            self.parts = parts[1:]
        else:
            self.shape = tuple(int(x) for x in np.frombuffer(parts[0][1], "<i4"))
            self.name = bytes(parts[1][1]).decode("ascii")
            self.parts = parts[2:]

    def struct_rows(self):
        width = struct.unpack("<I", self.parts[0][1])[0]
        names = [word.rstrip(b"\0").decode("ascii")
                 for word, in struct.iter_unpack(f"{width}s", self.parts[1][1])]
        values = self.parts[2:]
        if len(values) != len(names) * math.prod(self.shape):
            raise ValueError("Invalid field count in MAT struct")
        for row in range(math.prod(self.shape)):
            first = row * len(names)
            yield dict(zip(names, (_Matrix(item) for _, item in values[first:first + len(names)])))

    def description(self):
        dtype = {2: "struct", 6: "float64", 9: "uint8", 13: "uint32", 17: "MatlabOpaque"}
        return {"shape": self.shape, "dtype": dtype[self.kind]}

    def numeric(self):
        tag, data = self.parts[0]
        values = np.frombuffer(data, _STORAGE[tag]).reshape(self.shape, order="F")
        return values.astype(np.float64, copy=False) if self.kind == 6 else values

    def string(self):
        return bytes(self.parts[0][1]).decode("utf-8")


def _read_release(name, *, embedded=False):
    path = ROOT / name
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCES[name]:
        raise ValueError(f"Selim release hash mismatch for {name}")
    loadmat = None
    if not embedded:
        try:
            from scipy.io import loadmat
        except ModuleNotFoundError as exc:
            if exc.name != "scipy":
                raise

    if loadmat is not None:
        mat = loadmat(io.BytesIO(data), mat_dtype=True, squeeze_me=False)
        workspace = memoryview(mat["__function_workspace__"].tobytes())
        top = {key: {"shape": value.shape, "dtype": ("MatlabOpaque" if value.dtype.names else str(value.dtype))}
               for key, value in mat.items() if not key.startswith("__")}
        ts = float(mat["Ts"].item())
        reader = "scipy.io.loadmat + embedded MCOS reader"
    else:
        # Only the four verified Level 5 files are accepted by this fallback.
        if data[126:128] != b"IM":
            raise ValueError(f"Expected little-endian MATLAB Level 5 in {name}")
        matrices = {}
        for tag, payload in _elements(memoryview(data)[128:]):
            if tag == 15:
                (tag, payload), = _elements(memoryview(zlib.decompress(payload)))
            if tag != 14:
                raise ValueError(f"Unexpected MAT element in {name}")
            matrix = _Matrix(payload)
            matrices[matrix.name] = matrix
        workspace = matrices.pop("").parts[0][1]
        top = {key: value.description() for key, value in matrices.items()}
        ts = float(matrices["Ts"].numeric().item())
        reader = "embedded Level 5/MCOS reader"

    if bytes(workspace[:8]) != b"\x00\x01IM\x00\x00\x00\x00":
        raise ValueError(f"Unexpected MCOS workspace header in {name}")
    _, wrapper = next(_elements(workspace[8:]))
    opaque = next(_Matrix(wrapper).struct_rows())["MCOS"]
    if tuple(bytes(payload) for _, payload in opaque.parts[:2]) != (b"MCOS", b"FileWrapper__"):
        raise ValueError(f"Unexpected MCOS workspace wrapper in {name}")
    cells = _Matrix(opaque.parts[2][1])
    records = [next(item.struct_rows()) for _, payload in cells.parts if payload
               and (item := _Matrix(payload)).kind == 2 and item.shape == (1, 1)]
    top["__function_workspace__"] = {"shape": (1, len(workspace)), "dtype": "uint8"}
    return top, ts, reader, records


def _signal_fields(records):
    required = {*NOISE_FIELDS.values(), "tout", "BatterySOHEstimationSimlog"}
    (fields,) = (record for record in records if required <= record.keys())
    return fields


def _noise(fields):
    values = {channel: fields[name].numeric() for channel, name in NOISE_FIELDS.items()}
    if any(x.shape != (1, 1, 3601) or not np.isfinite(x).all() for x in values.values()):
        raise ValueError("Unexpected dimensions or non-finite Selim noise")
    t = fields["tout"].numeric().ravel()
    if t[0] != 0.0 or t[-1] != 36000.0:
        raise ValueError("Unexpected Selim simulation time span")
    step_s = float((t[-1] - t[0]) / (3601 - 1))
    return step_s, {channel: signal.ravel().copy() for channel, signal in values.items()}


def load_noise(name):
    """Return the inferred source step in seconds and the published V/A offsets."""
    _, _, _, records = _read_release(name, embedded=True)
    return _noise(_signal_fields(records))


def _stats(values):
    unique, counts = np.unique(values, return_counts=True)
    return {
        "quantile_probabilities": _QUANTILES,
        "signed_quantiles": np.quantile(values, _QUANTILES).tolist(),
        "absolute_quantiles": np.quantile(np.abs(values), _QUANTILES).tolist(),
        "mean": float(values.mean()),
        "rms": float(np.sqrt(np.mean(values ** 2))),
        "sd": float(values.std()),
        "zeros": int(np.count_nonzero(values == 0)),
        "unique_count": int(unique.size),
        "discrete_counts": list(zip(unique.tolist(), counts.tolist())) if unique.size <= 10 else None,
    }


def audit_release(name):
    top, ts, reader, records = _read_release(name)
    fields = _signal_fields(records)
    step_s, noise = _noise(fields)
    log, = (record for record in records if {"series", "sharedTimes", "metadata"} <= record.keys())
    physical = {row["path"].string(): row for row in log["series"].struct_rows()}
    clean = {path: physical[path]["values"].numeric().ravel() for path in _LOG_PATHS}
    metadata = json.loads(log["metadata"].string())
    units = {entry["block_path"]: entry["terminal"]["annotations"]["unit"]
             for entry in metadata["channel_data_paths"] if entry["block_path"] in _LOG_PATHS.values()}
    t = fields["tout"].numeric().ravel()
    dt = np.diff(t)
    model, = (record for record in records if {"ModelVersion", "SimulationMode"} <= record.keys())
    values = {key: field.numeric().ravel() for key, field in fields.items() if field.kind == 6}
    result = {
        "sha256": SOURCES[name],
        "reader": reader,
        "top_level": top,
        "out": {key: (field.description() if field.kind != 13 else
                      {"shape": field.shape, "dtype": "uint32 MCOS reference"})
                for key, field in fields.items()},
        "Ts_s": ts,
        "noise_step_s_inferred": step_s,
        "noise_milliunits": {channel: _stats(signal * 1000) for channel, signal in noise.items()},
        "tout_seconds": [float(t[0]), float(t[-1])],
        "tout_dt_min_median_max_s": np.quantile(dt, (0, 0.5, 1)).tolist(),
        "tout_nonpositive_steps": int(np.count_nonzero(dt <= 0)),
        "model_version": model["ModelVersion"].string(),
        "simulation_mode": model["SimulationMode"].string(),
        "clean": {path: {**physical[path]["values"].description(),
                         "group": int(physical[path]["group"].numeric().item()),
                         "unit": units[_LOG_PATHS[path]],
                         "range": [float(signal.min()), float(signal.max())]}
                  for path, signal in clean.items()},
        "log_time_groups": {int(row["group"].numeric().item()): {
            **row["times"].description(), "equals_tout": bool(np.array_equal(row["times"].numeric().ravel(), t))}
            for row in log["sharedTimes"].struct_rows()},
        "numeric_field_sha256": {key: hashlib.sha256(x.tobytes()).hexdigest()
                                 for key, x in (values | clean).items()},
    }
    if "realCurrent" in values:
        indices = np.searchsorted(t, np.arange(values["realCurrent"].size) * ts, side="right") - 1
        result["real_current_equals_simlog_on_Ts_grid"] = bool(
            np.array_equal(values["realCurrent"], clean["Controlled_Current_Source.i"][indices]))
    return result


def main():
    metadata = json.loads((ROOT / "metadata.json").read_text(encoding="utf-8-sig"))
    publisher_hashes = {entry["filename"]: entry["content_details"]["sha256_hash"]
                        for entry in metadata["files"]}
    if publisher_hashes != SOURCES:
        raise ValueError("Local Selim metadata disagrees with the pinned release hashes")
    print(json.dumps({name: audit_release(name) for name in SOURCES}, indent=2))


if __name__ == "__main__":
    main()
