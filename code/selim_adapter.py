"""Replay published Selim offsets on offline eVTOL telemetry copies."""

from __future__ import annotations

from functools import lru_cache
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

if __package__:
    from .selim_audit import SOURCES, load_noise
else:
    from selim_audit import SOURCES, load_noise


_FAMILY = "external_selim"
_CHANNELS = ("V", "I")
VARIANTS = ("voltage_only", "charge_current_only", "full")


@lru_cache(maxsize=len(SOURCES))
def _waveform(source):
    step_s, noise = load_noise(source)
    for signal in noise.values():
        signal.flags.writeable = False
    return step_s, noise


def attack_selim(seg, rng, severity, *, variant="full", interpolation="zero_order_hold"):
    """Apply paired V/A offsets from the start of a rest-and-charge segment.

    Choose a release uniformly, then a shared uniform source sample offset
    among those that cover the segment. Use elapsed seconds and zero-order
    hold on the inferred source clock. For segments longer than the source,
    start at source sample zero and keep samples beyond its duration clean.
    Severity multiplies both channels linearly in [0, 1].
    """
    gain = float(severity)
    if not np.isfinite(gain) or not 0.0 <= gain <= 1.0:
        raise ValueError("Selim severity must be finite and in [0, 1]")
    if variant not in VARIANTS or interpolation not in ("zero_order_hold", "linear"):
        raise ValueError("Unknown Selim replay variant")
    t = np.asarray(seg["t"], dtype=float)
    if t.ndim != 1 or t.size == 0 or not np.isfinite(t).all() or np.any(t[1:] < t[:-1]):
        raise ValueError("Selim replay expects nonempty, finite, nondecreasing times in seconds")
    inputs = {key: np.asarray(seg[key], dtype=float) for key in _CHANNELS}
    if any(x.shape != t.shape or not np.isfinite(x).all() for x in inputs.values()):
        raise ValueError("Selim replay expects finite V and I vectors aligned with t")

    source = tuple(SOURCES)[int(rng.integers(len(SOURCES)))]
    step_s, noise = _waveform(source)
    elapsed = (t - t[0]) / step_s
    last_sample = len(noise["V"]) - 1
    max_offset = max(0, last_sample - int(np.ceil(elapsed[-1])))
    offset = int(rng.integers(max_offset + 1))
    active = elapsed <= last_sample - offset
    channels = ("V",) if variant == "voltage_only" else ("I",) if variant == "charge_current_only" else _CHANNELS
    if variant == "charge_current_only":
        phase = np.asarray(seg["phase"])
        if phase.shape != t.shape:
            raise ValueError("Selim charge-only replay needs aligned phase labels")
        active &= phase == "charge"
    positions = offset + elapsed[active]

    out = dict(seg)
    for key in ("t", "T", "phase"):
        if key in seg:
            out[key] = np.array(seg[key], copy=True)
    for key in _CHANNELS:
        out[key] = inputs[key].copy()
    for key in channels:
        samples = (np.interp(positions, np.arange(len(noise[key])), noise[key]) if interpolation == "linear"
                   else noise[key][np.floor(positions).astype(np.intp)])
        out[key][active] += gain * samples

    return out, {
        "family": _FAMILY,
        "goal": "G4/estimation disruption",
        "channels": list(channels),
        "onset_index": int(np.flatnonzero(active)[0]) if active.any() else 0,
        "params": {
            "source_file": source,
            "source_sha256": SOURCES[source],
            "source_offset_index": offset,
            "source_offset_s": offset * step_s,
            "source_step_s_inferred": step_s,
            "resampling": interpolation,
            "variant": variant,
            "applied_samples": int(np.count_nonzero(active)),
            "severity": gain,
        },
    }


def _dev_segment(cell):
    directory = Path(__file__).resolve().parent / "derived" / "evtol_segments"
    path = directory / f"{cell}.npz"
    if path.resolve() != path:
        raise ValueError(f"Unexpected DEV archive path for {cell}")
    with ZipFile(path) as archive:
        missions = json.loads(archive.read("metadata.json"))["missions"]
    mission = [m for m in missions if m["eligible"]][20]
    if mission["cell"] != cell:
        raise ValueError(f"Unexpected DEV mission cell in {path.name}")
    offset = mission["offset"]
    section = slice(offset, offset + mission["sample_count"])
    with np.load(path, allow_pickle=False) as archive:
        seg = {key: archive[key][section].copy() for key in ("t", "V", "I", "T")}
        phase = archive["phase"][section].copy()
    seg["I"] /= 1000.0  # P1b stores mA. H1 takes A.
    seg["phase"] = np.where(phase == 0, "rest_post_landing", "charge")
    seg["charge_phase"] = phase
    return mission["mission_index"], seg


def self_test():
    """Check replay shapes, determinism, and phase/channel scope on DEV."""
    for source in SOURCES:
        step, noise = _waveform(source)
        assert step == 10.
        assert all(values.shape == (3601,) and np.isfinite(values).all() for values in noise.values())
    rows = []
    for cell in ("VAH01", "VAH06", "VAH10"):
        mission, seg = _dev_segment(cell)
        saved = {key: arr.copy() for key, arr in seg.items()}
        seed_key = json.dumps([cell, mission, _FAMILY, 1.0], separators=(",", ":"))
        seed = int.from_bytes(hashlib.sha256(seed_key.encode("utf-8")).digest(), "big")
        first, meta = attack_selim(seg, np.random.default_rng(seed), 1.0)
        again, again_meta = attack_selim(seg, np.random.default_rng(seed), 1.0)
        assert first.keys() == seg.keys() == again.keys() and meta == again_meta
        assert (meta["family"], meta["goal"], meta["channels"], meta["onset_index"]) == (
            _FAMILY, "G4/estimation disruption", list(_CHANNELS), 0)
        assert meta["params"]["applied_samples"] == len(seg["t"])
        for key in seg:
            assert first[key].shape == seg[key].shape
            assert np.array_equal(first[key], again[key]) and np.array_equal(seg[key], saved[key])
            if np.issubdtype(first[key].dtype, np.number):
                assert np.isfinite(first[key]).all()
            if key not in _CHANNELS:
                assert np.array_equal(first[key], seg[key])
        rest = seg["phase"] == "rest_post_landing"
        assert rest.any() and (~rest).any()
        params = meta["params"]
        step_s, noise = _waveform(params["source_file"])
        source_indices = params["source_offset_index"] + ((seg["t"] - seg["t"][0]) // step_s).astype(int)
        for key in _CHANNELS:
            expected = noise[key][source_indices]
            np.testing.assert_array_equal(first[key], seg[key] + expected)
            assert np.any(first[key][rest] != seg[key][rest]) and np.any(first[key][~rest] != seg[key][~rest])
        for gain in (0.0, 0.25, 0.5):
            scaled, scaled_meta = attack_selim(seg, np.random.default_rng(seed), gain)
            assert scaled_meta["params"] == {**params, "severity": gain}
            for key in _CHANNELS:
                np.testing.assert_array_equal(scaled[key], seg[key] + gain * noise[key][source_indices])
        for interpolation in ("zero_order_hold", "linear"):
            voltage, _ = attack_selim(seg, np.random.default_rng(seed), 1.,
                                      variant="voltage_only", interpolation=interpolation)
            current, meta_i = attack_selim(seg, np.random.default_rng(seed), 1.,
                                          variant="charge_current_only", interpolation=interpolation)
            paired, meta_pair = attack_selim(seg, np.random.default_rng(seed), 1.,
                                            variant="full", interpolation=interpolation)
            assert meta_i["params"]["source_offset_index"] == meta_pair["params"]["source_offset_index"]
            assert meta_i["params"]["source_file"] == meta_pair["params"]["source_file"]
            np.testing.assert_array_equal(voltage["I"], seg["I"])
            np.testing.assert_array_equal(voltage["V"], paired["V"])
            np.testing.assert_array_equal(current["V"], seg["V"])
            np.testing.assert_array_equal(current["I"][rest], seg["I"][rest])
            np.testing.assert_array_equal(current["I"][~rest], paired["I"][~rest])
        rows.append({"cell": cell, "mission": mission, "samples": len(rest), "checks": "passed"})
    return rows


if __name__ == "__main__":
    print(json.dumps(self_test(), indent=2))
