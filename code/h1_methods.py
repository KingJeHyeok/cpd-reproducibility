"""H1 mission-level detectors. Frozen builders consume only explicit inputs."""

from dataclasses import dataclass
import json
import math

import numpy as np


REST_GRID = np.linspace(0, 600, 25)
CHARGE_GRID = np.geomspace(5, 5400, 24) - 5
PHASE_GRID = np.linspace(0, 1, 25)
TRACE_FLOOR = np.array([.002, .12, .005, .025, .12, .004, .02, .12, .002, .015, .12])
CONDITION_FLOOR = np.array([.12, .03, .10, .15, 10, .02, .75, .02, .5, 20])
PHYSICS_FLOOR = np.array([.002, .005, .025, .025, .05, .07, .003, .035, .02, .00025])
FOREST_DATA = "analysis/cpd/frozen/h1_b5_forest.json"
ROUND2_FOREST_DATA = "analysis/cpd/frozen/h1_b5_round2_forest.json"
HISTORY_WINDOW = 100

# The condition vector contains rest-start T and V, with no rest-start I.
CONTEXT_COLUMNS = [0, 1, 2, 3, 4, 5, 8, 9]
# Each row lists matching columns, trajectory rows and physics observables.
# Mixed observables exclude all of their input channels' start values.
LEAVE_CHANNEL_OUT_GROUPS = (
    ([*CONTEXT_COLUMNS, 6], [0, 2, 5, 8], [0, 1, 3, 4, 7, 9]),  # V or V/I
    (slice(None), [3, 6, 9], [2]),  # I
    ([*CONTEXT_COLUMNS, 7], [1, 4, 7, 10], []),  # T
    (CONTEXT_COLUMNS, [], [5, 6, 8]),  # Thermal response or V/T coupling
)


@dataclass(frozen=True)
class Features:
    start: tuple
    trace: np.ndarray
    physics: np.ndarray
    summary: np.ndarray


def elapsed(t):
    return np.maximum.accumulate(t - t[0]) if len(t) else t


def integral(t, y):
    return np.r_[0., np.cumsum(np.diff(t) * (y[1:] + y[:-1]) * .5)]


def grid(t, y, points):
    if not len(t):
        return np.zeros(len(points))
    return np.interp(points, t, y)


def normalize_time(t):
    return t / t[-1] if len(t) and t[-1] > 0 else t


def rms(values):
    return float(np.sqrt(np.mean(np.square(values)))) if len(values) else 0.


def slope(x, y, ridge=0.):
    if not len(x):
        return 0.
    x = x - x.mean()
    return float(np.dot(x, y) / (np.dot(x, x) + ridge + 1e-12))


def extract(segment):
    """Align the first ten rest minutes, elapsed charge and the CC/CV phases."""
    t, v, i, temp = (np.asarray(segment[key], dtype=float) for key in ("t", "V", "I", "T"))
    charge = segment["phase"] == "charge"
    if "charge_phase" in segment:
        cc = segment["charge_phase"] == 1
        cv = segment["charge_phase"] == 2
    else:  # For callers that supply only the public rest/charge phase marker.
        cc = charge & (v < 4.19)
        cv = charge & ~cc
    rt, ct, cct, cvt = (elapsed(t[mask]) for mask in (~charge, charge, cc, cv))
    rv, rtemp = v[~charge], temp[~charge]
    chv, chi, cht = v[charge], i[charge], temp[charge]
    absolute_charge = np.r_[CHARGE_GRID, 6000.]
    trace = np.stack((grid(rt, rv, REST_GRID), grid(rt, rtemp, REST_GRID),
                      *(grid(ct, y, absolute_charge) for y in (chv, chi, cht)),
                      *(grid(normalize_time(cct), y[cc], PHASE_GRID) for y in (v, i, temp)),
                      *(grid(normalize_time(cvt), y[cv], PHASE_GRID) for y in (v, i, temp))))

    # Second differences reduce the OCV trend in the CC dV/dI estimate.
    resistance = slope(np.diff(i[cc], n=2), np.diff(v[cc], n=2), ridge=.001)
    charge_ah = integral(ct, chi) / 3600
    heating = integral(ct, chi ** 2) * np.clip(abs(resistance), .005, .10) / 3600
    rest_v, rest_temp = trace[:2]
    cooling = rest_temp[0] - rest_temp
    relaxation = rest_v - rest_v[0]
    dv = chv[-1] - chv[0] if len(chv) else 0.
    dt = cht[-1] - cht[0] if len(cht) else 0.
    physics = np.array([
        resistance, rms(np.diff(v[cc], n=2) - resistance * np.diff(i[cc], n=2)),
        charge_ah[-1], dv / max(abs(charge_ah[-1]), .05),
        slope(charge_ah[:len(chv)], chv),
        dt / max(heating[-1], .02), slope(heating[:len(cht)], cht),
        relaxation[-1], slope(cooling, relaxation, ridge=.25),
        rms(np.diff(v, n=2)),
    ])
    summary = np.r_[trace[:, [0, 6, 12, 18, 24]].ravel(), physics,
                    [x[-1] if len(x) else 0. for x in (rt, ct, cct, cvt)]]
    start = (float(rtemp[0]), float(rv[0])) if len(rt) else (None, None)
    return Features(start, trace, physics, summary)


def condition(features, flight, chamber, index):
    return np.array([*(flight or (None,) * 6), *features.start, chamber, index], dtype=float)


class History:
    """Reuse a prefix only while every Mission object in that prefix is unchanged."""

    def __init__(self):
        self.missions = ()
        self.features = []
        self.conditions = []
        self.scores = {}
        self.aggregates = {}

    def update(self, missions, feature_for=None):
        if self.missions is missions:
            return
        common = 0
        for old, new in zip(self.missions, missions):
            if old is not new:
                break
            common += 1
        del self.features[common:]
        del self.conditions[common:]
        if common < len(self.missions):
            self.scores = {j: score for j, score in self.scores.items() if j < common}
            self.aggregates = {j: score for j, score in self.aggregates.items() if j < common}
        self.missions = missions
        if feature_for is None:
            return
        for mission in missions[common:]:
            feature = feature_for(mission)
            self.features.append(feature)
            self.conditions.append(condition(feature, mission.flight_conditions,
                                             mission.chamber_setpoint_c, mission.index))


def condition_scale(conditions):
    scale = CONDITION_FLOOR.copy()
    # Column-wise handling preserves missing setpoints without imputing them.
    for j, column in enumerate(conditions.T):
        data = column[np.isfinite(column)]
        if len(data):
            scale[j] = max(scale[j], 1.4826 * np.median(np.abs(data - np.median(data))))
    return scale


def distance_squared(reference, current, scale):
    delta = (reference - current) / scale
    common = np.isfinite(delta)
    return np.sum(np.where(common, delta, 0.) ** 2, axis=1) / np.maximum(common.sum(axis=1), 1)


def band(data, weights, floor, robust, median_center=False):
    center = np.einsum("n,n...->...", weights, data)
    if robust:
        median = np.median(data, axis=0)
        spread = 1.4826 * np.median(np.abs(data - median), axis=0)
        if median_center:
            center = median
    else:
        spread = np.std(data, axis=0, ddof=int(len(data) > 1))
    return center, np.maximum(spread, floor)


def tail_score(score, earlier, maximum=None, weight=0.):
    """Conservative empirical upper-tail rank with optional bounded extrapolation."""
    value = -np.log((1. + np.count_nonzero(earlier >= score, axis=0)) / (len(earlier) + 1.))
    if weight:
        excess = np.maximum(score - maximum, 0.) / np.maximum(maximum, .25)
        value += weight * np.minimum(np.log1p(excess), 1.)
    return value


def fixed_rank(score, earlier, maximum=None, weight=0., upper=None):
    """Keep empirical ties and reserve a bounded, monotone tail above the top rank."""
    maximum = np.max(earlier, axis=0) if maximum is None else maximum
    excess = np.maximum(np.asarray(score) - maximum, 0.)
    scale = np.maximum(np.abs(maximum), .25) / (1. + weight)
    fraction = excess / (scale + excess)
    if upper is not None:
        span = upper - maximum
        fraction *= 1. + scale / span
    return tail_score(score, earlier) + fraction


RANK_CEILING = math.log1p(HISTORY_WINDOW) + 1.


class Retrieval:
    def __init__(self, params, feature_for=lambda mission: extract(mission.segment)):
        self.params = params
        self.feature_for = feature_for
        self.history = History()
        self.last_context = None
        self.reference = {}
        self.fleet_cache = None
        self.calibration = params.get("per_cell_calibration")
        self.physics_only = params.get("physics_only", False)
        self.fixed = params.get("fixed_rank", False)
        self.leave_channel_out = params.get("matching") == "leave_channel_out"
        self.match_columns = {"all": slice(None), "landing": [2, 3, 5, 6, 7, 8, 9],
                              "flight": CONTEXT_COLUMNS, "leave_channel_out": None}[params.get("matching", "all")]

    def __call__(self, segment, context):
        return self.score(extract(segment), context)

    def fleet_pool(self, fleet):
        lists = tuple(fleet.values())
        if (self.fleet_cache is None or len(lists) != len(self.fleet_cache[0])
                or any(a is not b for a, b in zip(lists, self.fleet_cache[0]))):
            pools = []
            for missions in lists:
                if not missions:
                    continue
                features = [self.feature_for(mission) for mission in missions]
                conditions = np.stack([condition(f, m.flight_conditions, m.chamber_setpoint_c, m.index)
                                       for m, f in zip(missions, features)])
                pools.append((conditions, features))
            self.fleet_cache = lists, pools
        return self.fleet_cache[1]

    def references(self, position, current, pools, *, cache):
        key = current.tobytes() if self.params["match"] else b""
        if cache and key in self.reference:
            return self.reference[key]

        if pools is None:
            low = max(0, position - self.params["window"])
            features = self.history.features[low:position]
            conditions = np.asarray(self.history.conditions[low:position])
            if cache and self.params["match"]:
                scale = self.current_scale
            elif self.params["match"] and len(features):
                scale = condition_scale(conditions)
        else:
            features, condition_blocks = [], []
            window = self.params["window"]
            # A similar mission age is preferred within each other pack.
            for conditions, candidates in pools:
                center = int(np.searchsorted(conditions[:, -1], current[-1]))
                low = max(0, min(center - window // 2, len(candidates) - window))
                condition_blocks.append(conditions[low:low + window])
                features.extend(candidates[low:low + window])
            conditions = np.concatenate(condition_blocks) if condition_blocks else np.empty((0, 10))
            if self.params["match"] and len(features):
                scale = condition_scale(conditions)
        if not len(features):
            return None

        k = min(self.params["k"], len(features))
        if self.params["match"] and self.leave_channel_out:
            reference = self.channel_bands(features, conditions, current, scale, k)
        else:
            if self.params["match"]:
                order, weights = self.matched_neighbours(conditions, current, scale, self.match_columns, k)
                selected = [features[j] for j in order]
            else:
                selected = features[-k:]
                weights = np.full(k, 1. / k)
            robust = self.params.get("robust", True)
            median_center = self.params.get("center") == "median"
            trajectory = band(np.stack([f.trace for f in selected]), weights, TRACE_FLOOR[:, None], robust,
                              median_center)
            physics = (band(np.stack([f.physics for f in selected]), weights, PHYSICS_FLOOR, robust, median_center)
                       if self.params.get("physics") or self.params.get("noise") else None)
            reference = trajectory, physics
        if cache:
            self.reference[key] = reference
        return reference

    @staticmethod
    def matched_neighbours(conditions, current, scale, columns, k):
        distances = distance_squared(conditions[:, columns], current[columns], scale[columns])
        order = np.argsort(distances, kind="stable")[:k]
        weights = 1. / (1. + distances[order])
        return order, weights / weights.sum()

    def channel_bands(self, features, conditions, current, scale, k):
        trace_center = np.empty_like(features[0].trace)
        trace_spread = np.empty_like(trace_center)
        use_physics = self.params.get("physics") or self.params.get("noise")
        physics_center, physics_spread = np.empty_like(PHYSICS_FLOOR), np.empty_like(PHYSICS_FLOOR)
        robust = self.params.get("robust", True)
        median_center = self.params.get("center") == "median"
        for columns, trace_rows, physics_rows in LEAVE_CHANNEL_OUT_GROUPS:
            if not trace_rows and not use_physics:
                continue
            order, weights = self.matched_neighbours(conditions, current, scale, columns, k)
            if trace_rows:
                traces = np.stack([features[j].trace for j in order])[:, trace_rows]
                trace_center[trace_rows], trace_spread[trace_rows] = band(
                    traces, weights, TRACE_FLOOR[trace_rows, None], robust, median_center)
            if use_physics and physics_rows:
                values = np.stack([features[j].physics for j in order])[:, physics_rows]
                physics_center[physics_rows], physics_spread[physics_rows] = band(
                    values, weights, PHYSICS_FLOOR[physics_rows], robust, median_center)
        physics = (physics_center, physics_spread) if use_physics else None
        return (trace_center, trace_spread), physics

    def components(self, features, reference):
        if self.physics_only:
            physical = np.abs(features.physics) / PHYSICS_FLOOR
            # Individual observables are grouped as in D1 before calibrating.
            return np.r_[np.zeros(5), self.physics_components(physical)]
        if reference is None:
            return np.zeros(10)
        (trace_mean, trace_spread), physics_band = reference
        residuals = np.abs((features.trace - trace_mean) / trace_spread)
        trajectory = np.sqrt(np.mean(residuals ** 2, axis=1))
        if self.params.get("localized", False):
            trajectory = np.maximum(trajectory, np.mean(np.sort(residuals, axis=1)[:, -5:], axis=1))
        # Rest V/T and charge V/I/T each contribute once across their grids.
        trajectory = np.r_[trajectory[:2], np.max(trajectory[2:].reshape(3, 3), axis=0)]
        if physics_band is None:
            return np.r_[trajectory, np.zeros(5)]
        physical = np.abs((features.physics - physics_band[0]) / physics_band[1])
        return np.r_[trajectory, self.physics_components(physical)]

    def physics_components(self, physical):
        if self.params.get("physics_mode") == "consistency":
            return [physical[1], max(physical[3:5]), physical[6], physical[8], physical[9]]
        return [max(physical[0:2]), max(physical[2:5]), max(physical[5:7]),
                max(physical[7:9]), physical[9]]

    def aggregate_batch(self, scores):
        if self.physics_only:
            selected = scores[..., 5:10 if self.params.get("noise") else 9]
        elif self.params.get("noise") and not self.params.get("physics"):
            selected = scores[..., [0, 1, 2, 3, 4, 9]]
        else:
            selected = scores[..., :10 if self.params.get("noise") else 9 if self.params.get("physics") else 5]
        combine = self.params.get("combine", "mean")
        if combine == "max":
            return np.max(selected, axis=-1)
        if combine in ("top2", "top3"):
            return np.mean(np.sort(selected, axis=-1)[..., -int(combine[-1]):], axis=-1)
        return np.mean(selected, axis=-1)

    def aggregate(self, scores):
        return float(self.aggregate_batch(scores))

    def past_components(self, position):
        if position not in self.history.scores:
            reference = None if self.physics_only else self.references(
                position, self.history.conditions[position], self.pools, cache=False)
            self.history.scores[position] = self.components(self.history.features[position], reference)
        return self.history.scores[position]

    def component_history(self, position, window):
        return np.stack([self.past_components(j) for j in range(max(4, position - window), position)])

    def fixed_context(self, n):
        if not n:
            return None
        two_stage = self.calibration is not None
        component_rank = two_stage or bool(self.params.get("calibration"))
        component_weight = self.calibration["component_tail"] if two_stage else 0.
        mission_weight = self.calibration["mission_tail"] if two_stage else 0.

        def component_ranks(j, scores):
            if not component_rank:
                return scores
            if j == 0:
                return np.zeros_like(scores)
            earlier = np.stack([self.past_components(k) for k in range(max(0, j - HISTORY_WINDOW), j)])
            return fixed_rank(scores, earlier, weight=component_weight)

        indices = range(max(0, n - HISTORY_WINDOW), n)
        for j in indices:
            if j not in self.history.aggregates:
                self.history.aggregates[j] = self.aggregate(component_ranks(j, self.past_components(j)))
        earlier = np.array([self.history.aggregates[j] for j in indices])
        components = (np.stack([self.past_components(j) for j in indices]) if component_rank else None)
        return components, component_weight, earlier, mission_weight

    def calibrated_context(self, n):
        """Use only causal, walk-forward scores from this cell for both ranks."""
        if n < 5:
            return None
        window = self.calibration["components"]
        weight = self.calibration["component_tail"]
        earlier = self.component_history(n, window)
        previous = []
        for j in range(max(8, n - self.calibration["missions"]), n):
            if j not in self.history.aggregates:
                past = self.component_history(j, window)
                ranked = tail_score(self.past_components(j), past, past.max(axis=0) if weight else None, weight)
                self.history.aggregates[j] = self.aggregate(ranked)
            previous.append(self.history.aggregates[j])
        previous = np.asarray(previous)
        return (earlier, earlier.max(axis=0) if weight else None,
                previous, previous.max() if len(previous) else None)

    def raw_components(self, features, context, *, prepare_ranks=False):
        if self.last_context is None or (self.last_context.history is not context.history
                or self.last_context.cell != context.cell or self.last_context.mission_index != context.mission_index):
            history = tuple(m for m in context.history if m.cell == context.cell and m.index < context.mission_index)
            self.history.update(history, self.feature_for)
            self.last_context = context
            self.reference.clear()
            self.pools = self.fleet_pool(context.fleet) if self.params.get("fleet") else None
            self.current_scale = None
            if self.pools is None and history and self.params["match"] and not self.physics_only:
                self.current_scale = condition_scale(np.stack(self.history.conditions[-self.params["window"]:]))
            n = len(history)
            legacy_window = self.params.get("calibration", 0)
            if prepare_ranks:
                if self.fixed:
                    self.fixed_values = self.fixed_context(n)
                else:
                    self.legacy_values = self.component_history(n, legacy_window) if legacy_window and n >= 5 else None
                    self.calibrated_values = self.calibrated_context(n) if self.calibration else None

        current = condition(features, context.flight_conditions, context.chamber_setpoint_c, context.mission_index)
        n = len(self.history.features)
        reference = None if self.physics_only else self.references(n, current, self.pools, cache=True)
        return self.components(features, reference)

    def score(self, features, context):
        scores = self.raw_components(features, context, prepare_ranks=True)
        n = len(self.history.features)
        if self.fixed:
            if self.fixed_values is None:
                return 0.
            components, component_weight, earlier, mission_weight = self.fixed_values
            if components is not None:
                scores = fixed_rank(scores, components, weight=component_weight)
            return float(fixed_rank(self.aggregate(scores), earlier, weight=mission_weight,
                                    upper=RANK_CEILING if components is not None and n >= HISTORY_WINDOW else None))
        # Recompute earlier clean scores walk-forward. No mission serves as its own reference.
        if self.calibration:
            if self.calibrated_values is None:
                return 0.
            earlier, maximum, previous, previous_max = self.calibrated_values
            if not len(previous):
                return 0.
            combined = self.aggregate(tail_score(scores, earlier, maximum, self.calibration["component_tail"]))
            return float(tail_score(combined, previous, previous_max, self.calibration["mission_tail"]))
        if self.legacy_values is not None:
            scores = tail_score(scores, self.legacy_values)
        return self.aggregate(scores)


def expected_path(length):
    if length <= 1:
        return 0.
    if length == 2:
        return 1.
    # Exact harmonic number for the small leaves used by the forest.
    return 2 * sum(1. / j for j in range(1, length)) - 2 * (length - 1) / length


def isolation_tree(x, depth, rng):
    low, high = x.min(axis=0), x.max(axis=0)
    varying = np.flatnonzero(high > low)
    if depth == 0 or not varying.size:
        return expected_path(len(x))
    feature = rng.choice(varying)
    split = rng.uniform(low[feature], high[feature])
    left = x[:, feature] <= split
    if left.all() or not left.any():
        return expected_path(len(x))
    return (int(feature), float(split), isolation_tree(x[left], depth - 1, rng),
            isolation_tree(x[~left], depth - 1, rng))


class IsolationForest:
    """Standard random-feature, uniform-split Isolation Forest (no labels)."""

    def __init__(self, params, data):
        rng = np.random.default_rng(params["seed"])
        size = min(len(data), params["sample_size"])
        if size < 2:
            raise ValueError("Isolation Forest needs at least two clean training missions")
        self.normalizer = expected_path(size)
        self.trees = [isolation_tree(data[rng.choice(len(data), size, replace=False)], math.ceil(math.log2(size)), rng)
                      for _ in range(params["trees"])]

    def __call__(self, segment, context):
        return float(self.score_batch(extract(segment).summary[None])[0])

    def score_batch(self, x):
        def accumulate(node, rows, depth):
            if not isinstance(node, (list, tuple)):
                total[rows] += depth + node
                return
            feature, split, left, right = node
            mask = x[rows, feature] <= split
            if mask.any():
                accumulate(left, rows[mask], depth + 1)
            if not mask.all():
                accumulate(right, rows[~mask], depth + 1)

        total = np.zeros(len(x))
        rows = np.arange(len(x))
        for tree in self.trees:
            accumulate(tree, rows, 0)
        return 2. ** (-total / (len(self.trees) * self.normalizer))


def ecm_basis(segment, tau):
    t, v, i = (np.asarray(segment[key], dtype=float) for key in ("t", "V", "I"))
    dt = np.r_[0., np.clip(np.diff(t), 0., 120.)]
    carried_ah = np.r_[0., np.cumsum(dt[1:] * (i[1:] + i[:-1]) / 7200)]
    decay = np.exp(-dt / tau)
    filtered_i = np.empty(len(i))
    state = 0.
    for j, (a, current) in enumerate(zip(decay, i)):
        state = a * state + (1 - a) * current
        filtered_i[j] = state
    return v, i, dt, carried_ah, decay, filtered_i


class ECM:
    """One-RC Thevenin ECM, two-state EKF and two-sided Page CUSUM."""

    def __init__(self, params):
        self.params = params
        self.last_history = None
        self.model = None

    def basis_for(self, mission):
        return ecm_basis(mission.segment, self.params["tau"])

    def fit(self, history):
        bases = [self.basis_for(mission) for mission in history[-self.params["window"]:]]
        capacity = max(.1, float(np.median([basis[3][-1] for basis in bases])))
        designs, observations = [], []
        for v, i, _, ah, decay, filt in bases:
            z = ah / capacity
            design = np.column_stack((np.ones(len(v)), z, z * z, i, filt, np.cumprod(decay)))
            # Use one intercept per mission at fit time to separate ageing/initial OCV from dynamics.
            designs.append((design - design[0])[1::2, 1:])
            observations.append((v - v[0])[1::2])
        x, y = np.concatenate(designs), np.concatenate(observations)
        beta = np.linalg.solve(x.T @ x + np.diag([.1, .1, 1., 1., .3]), x.T @ y)
        beta[0] = np.clip(beta[0], .02, 2.)
        beta[1] = np.clip(beta[1], -.45 * beta[0], 1.)
        beta[2:4] = np.clip(beta[2:4], .001, .2)
        beta[4] = np.clip(beta[4], -.5, .1)
        # Innovation scale is estimated per cell from the observed past-fit voltage errors.
        residual = y - x @ beta
        sigma = max(.005, float(1.4826 * np.median(np.abs(residual - np.median(residual)))))
        intercept = float(np.median([v[0] - beta[4] - beta[2] * i[0] for v, i, *_ in bases]))
        return capacity, intercept, beta, sigma

    def innovations(self, segment, context):
        if self.last_history is not context.history:
            history = tuple(m for m in context.history if m.cell == context.cell and m.index < context.mission_index)
            self.model = self.fit(history) if history else None
            self.last_history = context.history
        if self.model is None:
            return np.zeros(len(segment["V"]))
        capacity, intercept, beta, sigma = self.model
        v, i, t = (np.asarray(segment[key], dtype=float) for key in ("V", "I", "t"))
        dt = np.r_[0., np.clip(np.diff(t), 0., 120.)]
        decay = np.exp(-dt / self.params["tau"])
        s1, s2, r0, rp, initial_pol = beta.tolist()
        z = float(np.clip((v[0] - intercept - initial_pol - r0 * i[0]) / s1, -.3, .3))
        pol = initial_pol
        p00, p01, p11 = .0025, 0., .0001
        measurement_var = sigma ** 2
        result = np.empty(len(v))
        previous_i = float(i[0])
        for j, (voltage, current, step, a) in enumerate(zip(v.tolist(), i.tolist(), dt.tolist(), decay.tolist())):
            z = min(1.3, max(-.4, z + step * (previous_i + current) / (7200 * capacity)))
            pol = a * pol + rp * (1 - a) * current
            p00 += 1e-8 * (1 + step)
            p01 *= a
            p11 = a * a * p11 + 2e-8 * (1 + step)
            h = s1 + 2 * s2 * z
            residual = voltage - (intercept + z * (s1 + s2 * z) + r0 * current + pol)
            c0, c1 = h * p00 + p01, h * p01 + p11
            variance = h * c0 + c1 + measurement_var
            z += c0 / variance * residual
            pol += c1 / variance * residual
            p00 -= c0 * c0 / variance
            p01 -= c0 * c1 / variance
            p11 -= c1 * c1 / variance
            result[j] = residual / math.sqrt(variance)
            previous_i = current
        return result

    def __call__(self, segment, context):
        return cusum(self.innovations(segment, context), self.params["drift"], legacy=True)


def cusum(innovations, drift, *, legacy=False):
    def one_sided(x):
        total = np.cumsum(x - drift)
        floor = np.minimum.accumulate(np.r_[0., total])[:-1]
        return np.maximum(0., total - floor)

    # Each sample score uses only the observed prefix. The scalar retains the peak.
    trace = np.maximum(one_sided(innovations), one_sided(-innovations))
    if legacy:
        trace /= np.sqrt(np.arange(1, len(innovations) + 1))
    return float(trace.max()), trace


def causal_history(context):
    return tuple(m for m in context.history if m.cell == context.cell and m.index < context.mission_index)


def forest_features(features, flight):
    return np.r_[features.summary, np.asarray(flight or (None,) * 6, dtype=float)]


def forest_standardizer(history):
    values = np.asarray(history[-HISTORY_WINDOW:])
    present = np.isfinite(values)
    count = np.maximum(present.sum(axis=0), 1)
    center = np.where(present, values, 0.).sum(axis=0) / count
    spread = np.sqrt(np.where(present, (values - center) ** 2, 0.).sum(axis=0) / count)
    return center, np.maximum(spread, 1e-6)


def forest_standardize(values, center, spread):
    return np.where(np.isfinite(values), (values - center) / spread, 0.)


class CausalForest:
    def __init__(self, forest):
        self.forest = forest
        self.history = History()
        self.context = None

    def __call__(self, segment, context):
        if self.context is not context.history:
            self.history.update(causal_history(context), lambda m: extract(m.segment))
            self.context = context.history
            earlier = [forest_features(f, m.flight_conditions) for f, m in
                       zip(self.history.features[-HISTORY_WINDOW:], self.history.missions[-HISTORY_WINDOW:])]
            self.standardizer = forest_standardizer(earlier) if earlier else None
        if self.standardizer is None:
            return 0.
        values = forest_standardize(forest_features(extract(segment), context.flight_conditions), *self.standardizer)
        return float(self.forest.score_batch(values[None])[0])


class ThermalEKF(ECM):
    """Causal one-RC voltage EKF and a lumped heating/cooling residual."""

    def __init__(self, params):
        super().__init__(params)
        self.history = History()
        self.rank_history = None
        self.bases = {}
        self.thermal = {}

    def basis_for(self, mission):
        key = id(mission)
        if key not in self.bases:
            self.bases[key] = mission, super().basis_for(mission)
        return self.bases[key][1]

    @staticmethod
    def thermal_stats(mission):
        segment = mission.segment
        t, temp, current = (segment[key] for key in ("t", "T", "I"))
        dt = np.diff(t)
        keep = (dt > 0) & (dt <= 120.)
        ambient = mission.chamber_setpoint_c
        x = np.column_stack((current[:-1] ** 2, -temp[:-1], np.ones(len(dt))))[keep]
        y = np.diff(temp)[keep] / dt[keep]
        return x.T @ x, x.T @ y, y @ y, len(y), ambient, float(temp[-1])

    def fit(self, history):
        model = super().fit(history)
        stats = []
        for mission in history[-self.params["window"]:]:
            key = id(mission)
            if key not in self.thermal:
                self.thermal[key] = mission, self.thermal_stats(mission)
            stats.append(self.thermal[key][1])
        xx, xy, yy, n, ambient, terminal = zip(*stats)
        known = [value for value in ambient if value is not None]
        air = float(np.median(known or terminal))
        x = np.sum(xx, axis=0)
        y = np.sum(xy, axis=0)
        resistance = model[2][2]
        transform = np.array([[resistance, 0.], [0., 1.], [0., air]])
        gram = transform.T @ x @ transform
        rhs = transform.T @ y
        beta = np.linalg.solve(gram + np.diag([.1, 1.]), rhs)
        beta = np.maximum(beta, 0.)
        if beta[0] == 0.:
            beta[1] = max(0., rhs[1] / (gram[1, 1] + 1.))
        elif beta[1] == 0.:
            beta[0] = max(0., rhs[0] / (gram[0, 0] + .1))
        error = sum(yy) - 2 * beta @ rhs + beta @ gram @ beta
        self.thermal_model = resistance, beta, air, max(.002, math.sqrt(max(error, 0.) / max(sum(n), 1)))
        return model

    def traces(self, segment, context):
        voltage = self.innovations(segment, context)
        if self.model is None:
            return voltage, voltage
        r, (heat, cooling), ambient, sigma = self.thermal_model
        if context.chamber_setpoint_c is not None:
            ambient = context.chamber_setpoint_c
        step = np.diff(segment["t"])
        delta = np.diff(segment["T"])
        change = np.divide(delta, step, out=np.zeros_like(delta), where=(step > 0) & (step <= 120.))
        expected = heat * r * segment["I"][:-1] ** 2 - cooling * (segment["T"][:-1] - ambient)
        thermal = np.where((step > 0) & (step <= 120.), (change - expected) / sigma, 0.)
        return voltage, np.r_[0., thermal]

    def raw(self, segment, context):
        voltage, thermal = self.traces(segment, context)
        _, electrical = cusum(voltage, self.params["drift"])
        _, temperature = cusum(thermal, self.params["drift"])
        trace = np.maximum(electrical, temperature)
        return float(trace.max()), trace

    def __call__(self, segment, context):
        if self.rank_history is not context.history:
            history = causal_history(context)
            self.history.update(history)
            for j in range(max(0, len(history) - HISTORY_WINDOW), len(history)):
                if j not in self.history.scores:
                    m = history[j]
                    earlier = type(context)(m.cell, m.index, m.chamber_setpoint_c, history[:j], {}, m.flight_conditions)
                    self.history.scores[j] = self.raw(m.segment, earlier)[0]
            self.ranks = np.asarray([self.history.scores[j]
                                     for j in range(max(0, len(history) - HISTORY_WINDOW), len(history))])
            self.rank_history = context.history
        _, trace = self.raw(segment, context)
        if len(self.ranks):
            trace = fixed_rank(trace, self.ranks[:, None])
        return float(trace.max()), trace


def build_detector(params, artifacts):
    method = params["method"]
    if method == "B5":
        model = IsolationForest.__new__(IsolationForest)
        artifact = json.loads(artifacts[params.get("forest_artifact", FOREST_DATA)])
        model.normalizer, model.trees = artifact["normalizer"], artifact["trees"]
        return CausalForest(model) if params.get("fixed_rank") else model
    if method == "B4":
        return ThermalEKF(params) if params.get("fixed_rank") else ECM(params)
    if method == "B1":
        return lambda _segment, _context: 0.
    if method in {"D1", "B2", "B3", "B3c"}:
        return Retrieval(params)
    raise ValueError(f"Unknown H1 method {method}")
