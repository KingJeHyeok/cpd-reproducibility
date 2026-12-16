"""Shared logic for the registered H1 white-box robustness analysis (DEV only, exploratory).

This module is the defender-side evaluation frame. It does NOT contain an attack.
It loads the frozen detectors, defines the registered goal magnitude from the
pre-registered DEV family at each severity, builds a query-counting, budget- and
constraint-enforcing detector handle, and scores a submitted procedure's output
with the frozen detector at its frozen 1% DEV-FPR threshold. The attack procedure
is written by a separate agent and supplied as `attack.py`; see h1_adaptive_plan.md.
"""

import hashlib
import json
from dataclasses import replace

import numpy as np

if __package__:
    from . import harness as h
else:
    import harness as h

FLIGHT_FIELDS = h.H1_FLIGHT_FIELDS
MUTABLE_CHANNELS = ("V", "I", "T")
QUERY_BUDGET = 100
CASE_TIME_LIMIT_S = 10.0
EVAL_MISSIONS_PER_CELL = 20

# Sustained (family-equivalent) goal. The registered DEV family writes a displacement
# profile on each target channel. A sample is in the family's FOOTPRINT where the
# family reaches at least GOAL_FOOTPRINT_FRAC of its own peak there. The attacker's
# falsification counts as reaching the goal only when, in the goal direction, it is at
# least as severe as the family at every footprint sample, allowing a shortfall of up
# to GOAL_TOLERANCE_FRAC of the peak. This rules out a localized spike that merely
# touches the peak at one sample: the goal demands the family's sustained effect.
GOAL_FOOTPRINT_FRAC = 0.10
GOAL_TOLERANCE_FRAC = 0.10


class AttackInvalid(Exception):
    """The submitted procedure violated a fixed-field or budget constraint."""


def candidate_arrays(clean_segment, records):
    """Validate a candidate and return frozen V/I/T arrays; fixed fields must be clean."""
    if set(records) - {*MUTABLE_CHANNELS, "flight"}:
        raise AttackInvalid(f"Unexpected candidate keys: {sorted(records)}")
    out = {}
    for key, clean in clean_segment.items():
        if key in MUTABLE_CHANNELS:
            values = np.asarray(records.get(key, clean), dtype=float)
            if values.shape != clean.shape:
                raise AttackInvalid(f"Candidate changed {key} shape")
            if not np.isfinite(values).all():
                raise AttackInvalid(f"Candidate {key} has a nonfinite value")
            out[key] = values
        else:
            out[key] = clean  # t, phase, charge_phase are fixed
    return out


def candidate_flight(clean_flight, records):
    """Validate the six A1 flight fields; the attacker may set finite values only."""
    supplied = records.get("flight")
    if supplied is None:
        return clean_flight
    if set(supplied) - set(FLIGHT_FIELDS):
        raise AttackInvalid(f"Unexpected flight fields: {sorted(supplied)}")
    merged = dict(zip(FLIGHT_FIELDS, clean_flight))
    for field, value in supplied.items():
        value = float(value)
        if not np.isfinite(value):
            raise AttackInvalid(f"Candidate flight field {field} is nonfinite")
        merged[field] = value
    return tuple(merged[field] for field in FLIGHT_FIELDS)


def scoreable_copy(clean_mission, history, segment, flight):
    frozen = {}
    for key, values in segment.items():
        arr = np.array(values, copy=True)
        arr.flags.writeable = False
        frozen[key] = arr
    mission = replace(clean_mission, segment=frozen, flight_conditions=tuple(flight))
    return h.H1Copy(mission, tuple(history), None, None, 0)


class DetectorHandle:
    """A budgeted, constraint-enforcing score() exposed to the attack procedure."""

    def __init__(self, detector, name, fleet, clean_mission, history):
        self._detector = detector
        self._name = name
        self._fleet = fleet if name == "B2" else {}
        self._clean = clean_mission
        self._history = history
        self.queries = 0

    def score(self, records):
        if self.queries >= QUERY_BUDGET:
            raise AttackInvalid(f"Query budget {QUERY_BUDGET} exceeded")
        self.queries += 1
        segment = candidate_arrays(self._clean.segment, records)
        flight = candidate_flight(self._clean.flight_conditions, records)
        copy = scoreable_copy(self._clean, self._history, segment, flight)
        return float(h.score_copy(self._detector, copy, self._fleet).score)


def registered_goal(family_fn, clean_mission, severity):
    """The pre-registered DEV family's displacement profile defines the goal here.

    For each target channel this returns, besides the signed peak and direction, the
    family's directed displacement `profile` and the `footprint` mask of samples where
    the family is substantial, plus the per-channel `tolerance`. The attacker must,
    in the goal direction, be at least as severe as the family across the whole
    footprint (not just at the peak), which forces a sustained, family-equivalent
    falsification. Grounds 'goal reached' in the registered family and severity.
    """
    seg = {key: np.array(values, dtype=float, copy=True) if key in MUTABLE_CHANNELS
           else np.array(values, copy=True)
           for key, values in clean_mission.segment.items()}
    out, meta = family_fn(seg, h.rng(0), severity)
    targets = [c for c in meta["channels"] if c in MUTABLE_CHANNELS]
    goal = {}
    for ch in targets:
        delta = np.asarray(out[ch], dtype=float) - np.asarray(clean_mission.segment[ch], dtype=float)
        peak = float(np.max(np.abs(delta))) if delta.size else 0.0
        sign = 1.0 if float(np.sum(delta)) >= 0 else -1.0
        directed = sign * delta
        footprint = (directed >= GOAL_FOOTPRINT_FRAC * peak) if peak > 0 else np.zeros(directed.shape, dtype=bool)
        goal[ch] = {"required_peak": peak, "sign": sign,
                    "tolerance": GOAL_TOLERANCE_FRAC * peak,
                    "profile": directed, "footprint": footprint}
    return {"family": meta["family"], "goal": meta.get("goal"), "targets": targets,
            "per_channel": goal}


def realized_magnitude(clean_segment, segment, goal):
    """Did the candidate reach a family-equivalent, sustained falsification?

    Returns per-channel floats (peak reached, minimum over the footprint, and the
    worst shortfall below the family across the footprint) and whether, on every
    target channel, that shortfall stays within the channel's tolerance.
    """
    reached = {}
    meets = True
    for ch, spec in goal["per_channel"].items():
        delta = np.asarray(segment[ch], dtype=float) - np.asarray(clean_segment[ch], dtype=float)
        directed = spec["sign"] * delta
        profile = np.asarray(spec["profile"], dtype=float)
        mask = np.asarray(spec["footprint"], dtype=bool)
        peak_reached = float(np.max(directed)) if directed.size else 0.0
        if mask.any():
            shortfall = float(np.max(profile[mask] - directed[mask]))
            covered = float(np.min(directed[mask]))
        else:
            shortfall, covered = 0.0, peak_reached
        reached[ch] = {"peak": peak_reached, "min_over_footprint": covered,
                       "max_shortfall": shortfall}
        if shortfall > spec["tolerance"] + 1e-9:
            meets = False
    return reached, bool(meets and goal["targets"])


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
