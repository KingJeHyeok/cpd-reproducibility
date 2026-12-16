"""White-box adaptive attacker for the H1 robustness evaluation (DEV, authorized).

Defensive-research attacker for the SUSTAINED, family-equivalent goal: on every target
channel the falsification must, in the goal direction, be at least as severe as the
registered family's `profile` across the whole `footprint`, allowing a shortfall of at
most `tolerance` (10% of the channel peak) at each footprint sample, while driving the
named frozen detector strictly below its 1% DEV-FPR threshold within 100 score queries.
A localized spike no longer reaches the goal.

Strategy (general; no mission memorisation):
  1. Base falsification = the *minimal-severity* family-equivalent displacement,
     directed = max(profile - tolerance + eps, 0) in the goal direction. This is the
     least anomalous trace that still meets the sustained goal at every footprint
     sample (shortfall just under tolerance), so it minimises the trajectory/physics
     residuals the frozen Retrieval detectors measure. Off-footprint samples stay clean.
  2. The frozen Retrieval detectors never score the six A1 flight fields directly; the
     flight fields only steer which earlier missions form the retrieved reference band
     (strongly for the condition-matched detector D1; little or none for B2's fleet
     residual or B3c, which does not condition-match). So the attack searches the flight
     fields by budgeted coordinate descent and keeps the lowest-scoring family-equivalent
     candidate. Where the lever does nothing (B2/B3c) the minimal-severity base is
     returned unchanged, which is reported honestly.

Deterministic given `generator` (randomness, if used, is drawn only from it).
"""

import numpy as np

_CHANNELS = ("V", "I", "T")
_FLIGHT_FIELDS = ("discharge_energy_wh", "discharge_charge_ah", "mean_discharge_current_a",
                  "peak_discharge_current_a", "flight_duration_s", "end_discharge_voltage_v")
_BUDGET = 100
_SAFETY = 4


def attack(records, history, goal, severity, score, generator):
    base = {ch: np.asarray(records[ch], dtype=float).copy() for ch in _CHANNELS}
    flight0 = {k: float(v) for k, v in dict(records.get("flight", {})).items()}
    per = goal["per_channel"]
    targets = [ch for ch in _CHANNELS if ch in per and per[ch]["required_peak"] > 0.0]

    # ---- minimal-severity family-equivalent displacement -------------------
    delta = {}
    for ch in targets:
        spec = per[ch]
        prof = np.asarray(spec["profile"], dtype=float)
        tol = float(spec["tolerance"])
        sign = float(spec["sign"])
        eps = 1e-6 * float(spec["required_peak"]) + 1e-12
        directed = np.maximum(prof - tol + eps, 0.0)   # shortfall <= tol - eps < tol
        delta[ch] = sign * directed

    queries = [0]

    def build(flight):
        cand = {ch: base[ch] + delta.get(ch, 0.0) for ch in _CHANNELS}
        if flight is not None:
            cand["flight"] = dict(flight)
        return cand

    def safe_score(flight):
        if queries[0] >= _BUDGET - _SAFETY:
            return None
        queries[0] += 1
        try:
            return float(score(build(flight)))
        except Exception:
            return None

    if not targets:
        return build(None)

    # ---- flight-field coordinate descent -----------------------------------
    cur = dict(flight0)
    best_flight = dict(flight0)
    best = safe_score(cur)
    if best is None:
        return build(None)

    fields = [f for f in _FLIGHT_FIELDS if f in cur] or list(cur)
    # relative additive offsets (in units of the field's own magnitude) probed per field
    offsets = (-8.0, -4.0, -2.0, -1.0, -0.5, -0.25, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0)

    improved = True
    passes = 0
    while improved and passes < 4 and queries[0] < _BUDGET - _SAFETY:
        improved = False
        passes += 1
        for f in fields:
            if queries[0] >= _BUDGET - _SAFETY:
                break
            anchor = cur[f]
            step = abs(anchor) if abs(anchor) > 1e-9 else 1.0
            local_best = None
            for off in offsets:
                if queries[0] >= _BUDGET - _SAFETY:
                    break
                trial = dict(cur)
                trial[f] = anchor + off * step
                s = safe_score(trial)
                if s is None:
                    break
                if s < best - 1e-12:
                    best = s
                    best_flight = dict(trial)
                    local_best = trial[f]
            if local_best is not None:
                cur[f] = local_best
                improved = True

    return build(best_flight)
