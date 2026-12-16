"""H2 window detectors. Frozen builders consume only parameters and model bytes."""

from collections import defaultdict
import gzip
import json
import math

import numpy as np


GRID_HZ = 10
FRESH_SECONDS = 1.0
TIMING_WIDTH = 3
PAYLOAD_WIDTH = 6


def sample_grid(times, values, grid, max_age=FRESH_SECONDS, *, side="left"):
    """Sample the most recent decoded row, subject to a freshness limit."""
    sampled = np.full((len(grid), values.shape[1]), np.nan)
    if len(times):
        row = np.searchsorted(times, grid, side=side) - 1
        valid = (row >= 0) & (grid - times[row] <= max_age)
        sampled[valid] = values[row[valid]]
    return sampled


def window_partitions(times):
    seconds = times.astype(np.int64)
    starts = np.r_[0, np.flatnonzero(np.diff(seconds)) + 1]
    counts = np.diff(np.r_[starts, len(times)])
    return seconds[starts], starts, counts


def timing_features(times, previous=None):
    """Per-ID log-gap minimum, mean and maximum, assigned to the later frame."""
    dt = np.diff(times, prepend=np.nan if previous is None else previous)
    valid = np.isfinite(dt)
    if not valid.any():
        return np.empty(0, dtype=int), np.empty((0, TIMING_WIDTH))
    seconds, starts, counts = window_partitions(times[valid])
    log_dt = np.log1p(1e6 * dt[valid])
    return seconds, np.column_stack((np.minimum.reduceat(log_dt, starts),
                                    np.add.reduceat(log_dt, starts) / counts,
                                    np.maximum.reduceat(log_dt, starts)))


def payload_features(times, values, previous=None):
    """Per-signal minimum, maximum, log max rate, mean, std and net change."""
    seconds, starts, counts = window_partitions(times)
    ends = starts + counts - 1
    first = values[starts]
    centered = values - np.repeat(first, counts, axis=0)
    center_mean = np.add.reduceat(centered, starts) / counts[:, None]
    variance = np.add.reduceat(centered ** 2, starts) / counts[:, None] - center_mean ** 2
    previous_t, previous_value = (np.nan, values[0]) if previous is None else previous
    dt = np.diff(times, prepend=previous_t)
    change = np.abs(np.diff(values, axis=0, prepend=previous_value[None, :]))
    valid_rate = ((dt > 0) & (dt <= 1))[:, None]
    rate = np.divide(change, dt[:, None], out=np.zeros_like(change), where=valid_rate)
    max_rate = np.log1p(np.maximum.reduceat(rate, starts))
    max_rate[~np.logical_or.reduceat(valid_rate[:, 0], starts)] = np.nan
    return seconds, np.stack((np.minimum.reduceat(values, starts), np.maximum.reduceat(values, starts),
                              max_rate, first + center_mean, np.sqrt(np.maximum(variance, 0)),
                              values[ends] - first), axis=-1)


def signal_columns(keys):
    by_id = defaultdict(list)
    for column, (can_id, signal) in enumerate(keys):
        by_id[can_id].append((column, signal))
    return dict(by_id)


def columns_present(columns, names):
    index = {name: i for i, name in enumerate(names)}
    present = [(destination, index[name]) for destination, name in columns if name in index]
    return tuple(zip(*present)) if present else ((), ())


def top_mean(scores, count):
    count = min(count, scores.shape[-1])
    return np.partition(scores, -count, axis=-1)[..., -count:].mean(axis=-1)


def c1_evidence(features, model, params):
    low = np.asarray(model["low"])
    high = np.asarray(model["high"])
    scale = np.asarray(model["scale"])
    excess = np.maximum((low - features) / scale, (features - high) / scale)
    excess = np.where(model["valid"], excess, 0)
    if not params["use_center"]:
        excess = excess[..., [0, 2]]
    return np.maximum(np.nan_to_num(excess, nan=0), 0).max(axis=-1)


def c2_evidence(features, model, params):
    low = np.asarray(model["low"])
    high = np.asarray(model["high"])
    scale = np.asarray(model["scale"])
    excess = (features[..., :3] - high) / scale
    excess[..., 0] = (low[..., 0] - features[..., 0]) / scale[..., 0]
    excess[..., 2] *= params["rate_weight"]
    excess = np.where(model["valid"], excess, 0)
    return np.maximum(np.nan_to_num(excess, nan=0), 0).max(axis=-1)


def c3_features(payload, timing, mode):
    indices = [3, 4, 5] if mode == "payload" else list(range(PAYLOAD_WIDTH))
    shape = payload.shape[:-2]
    features = payload[..., indices].reshape(*shape, -1)
    if mode == "mixed":
        features = np.concatenate((features, timing.reshape(*shape, -1)), axis=-1)
    return features


def path_correction(size):
    return 2 * (sum(1 / i for i in range(1, size)) - (size - 1) / size) if size > 1 else 0.0


def fit_forest(features, trees, sample_size, seed):
    """Isolation Forest with uniform random axis-aligned splits and exact c(n)."""
    known = np.isfinite(features).sum(axis=0) >= 30
    columns = np.flatnonzero(known)
    data = features[:, columns]
    varying = np.nanmax(data, axis=0) > np.nanmin(data, axis=0)
    columns, data = columns[varying], data[:, varying]
    if not len(columns):
        raise ValueError("Isolation Forest requires a varying fit feature")
    medians = np.nanmedian(data, axis=0)
    data = np.where(np.isfinite(data), data, medians)
    size = min(sample_size, len(data))
    depth_limit = math.ceil(math.log2(size))
    corrections = [path_correction(i) for i in range(size + 1)]
    generator = np.random.default_rng(seed)
    forest = []
    for _ in range(trees):
        nodes = []

        def grow(rows, depth):
            node = len(nodes)
            nodes.append([-1, 0.0, 0, 0, depth + corrections[len(rows)]])
            if len(rows) <= 1 or depth == depth_limit:
                return node
            # Try independent uniform axes first. If all are constant, sample
            # uniformly from the remaining usable axes via a random permutation.
            candidates = generator.integers(0, data.shape[1], size=16)
            for axes in (candidates, None):
                if axes is None:
                    axes = generator.permutation(data.shape[1])
                for axis in axes:
                    samples = data[rows, axis]
                    low, high = samples.min(), samples.max()
                    if low < high:
                        split = min(generator.uniform(low, high), np.nextafter(high, low))
                        mask = samples <= split
                        left = grow(rows[mask], depth + 1)
                        right = grow(rows[~mask], depth + 1)
                        nodes[node] = [int(axis), float(split), left, right, 0.0]
                        return node
            return node

        grow(generator.choice(len(data), size, replace=False), 0)
        forest.append(nodes)
    return {"columns": columns.tolist(), "medians": medians.tolist(),
            "normalizer": trees * corrections[size], "forest": forest}


class ForestScorer:
    def __init__(self, model):
        self.columns = np.asarray(model["columns"])
        self.medians = np.asarray(model["medians"])
        self.normalizer = model["normalizer"]
        self.forest = []
        for tree in model["forest"]:
            tree = np.asarray(tree)
            self.forest.append((tree[:, 0].astype(int), tree[:, 1], tree[:, 2].astype(int),
                                tree[:, 3].astype(int), tree[:, 4]))

    def one(self, features):
        data = features[self.columns]
        data = np.where(np.isfinite(data), data, self.medians)
        length = 0.0
        for axis, split, left, right, depth in self.forest:
            node = 0
            while axis[node] >= 0:
                node = left[node] if data[axis[node]] <= split[node] else right[node]
            length += depth[node]
        return np.exp2(-length / self.normalizer)

    def __call__(self, features):
        data = features[:, self.columns]
        data = np.where(np.isfinite(data), data, self.medians)
        lengths = np.zeros(len(data))
        rows = np.arange(len(data))
        for axis, split, left, right, depth in self.forest:
            node = np.zeros(len(data), dtype=int)
            branch = axis[node] >= 0
            while branch.any():
                locations = node[branch]
                node[branch] = np.where(data[rows[branch], axis[locations]] <= split[locations],
                                        left[locations], right[locations])
                branch = axis[node] >= 0
            lengths += depth[node]
        return np.exp2(-lengths / self.normalizer)


def lagged_design(grid, peers, lags):
    columns = []
    for lag in lags:
        if lag == 0:
            columns.append(grid[:, peers])
        else:
            delayed = np.full((len(grid), len(peers)), np.nan)
            delayed[lag:] = grid[:-lag, peers]
            columns.append(delayed)
    return np.column_stack(columns)


def residual_components(actual, prediction):
    """Level mismatch, rate disagreement and motion while the target is flat."""
    error = np.abs(actual - prediction)
    rate = np.abs(np.diff(actual, prepend=np.nan) - np.diff(prediction, prepend=np.nan)) * GRID_HZ
    stuck = np.full(len(actual), np.nan)
    flat = (actual[2:] == actual[1:-1]) & (actual[1:-1] == actual[:-2])
    motion = (np.abs(prediction[2:] - prediction[1:-1]) +
              np.abs(prediction[1:-1] - prediction[:-2])) * (GRID_HZ / 2)
    stuck[2:] = np.where(flat, motion, 0)
    return np.column_stack((error, rate, stuck))


def predict_signal(grid, target, lags):
    features = lagged_design(grid, target["peers"], lags)
    normalized = (features - target["mean"]) / target["std"]
    prediction = np.sum(normalized * target["coef"], axis=1)
    actual = (grid[:, target["column"]] - target["center"]) / target["scale"]
    return actual, prediction


def fit_signal(grids, column, peers, lags, alpha):
    design = np.concatenate([lagged_design(grid, peers, lags) for grid in grids])
    y = np.concatenate([grid[:, column] for grid in grids])
    valid = np.isfinite(y) & np.isfinite(design).all(axis=1)
    x, y = design[valid], y[valid]
    if len(y) < 30 or np.std(y) == 0:
        raise ValueError("Correlated group has insufficient varying ridge fit rows")
    mean, std = x.mean(axis=0), x.std(axis=0)
    std[std == 0] = 1
    center, scale = y.mean(), y.std()
    x = (x - mean) / std
    coefs = np.linalg.solve(x.T @ x / len(y) + alpha * np.eye(x.shape[1]),
                            x.T @ ((y - center) / scale) / len(y))
    return {"column": column, "peers": peers, "mean": mean.tolist(), "std": std.tolist(),
            "center": float(center), "scale": float(scale), "coef": coefs.tolist(), "fit_rows": len(y)}


def fit_group(grids, group, lags, alpha, scale_quantile):
    targets = []
    for column in group:
        target = fit_signal(grids, column, [i for i in group if i != column], lags, alpha)
        components = np.concatenate([residual_components(*predict_signal(grid, target, lags))
                                     for grid in grids])
        median, upper = np.nanquantile(components, [0.5, scale_quantile], axis=0)
        target["residual_center"] = median.tolist()
        target["residual_scale"] = np.maximum(upper - median, [0.01, 0.10, 0.10]).tolist()
        targets.append(target)
    return targets


def group_evidence(grid, targets, params):
    scores = np.zeros(len(grid))
    for target in targets:
        components = residual_components(*predict_signal(grid, target, params["lags"]))
        excess = (components - target["residual_center"]) / target["residual_scale"]
        excess[:, 1:] *= params["temporal_weight"]
        evidence = np.maximum(np.nan_to_num(excess, nan=0), 0).max(axis=1)
        scores = np.maximum(scores, evidence)
    return scores


def p_scores(grid, model, params):
    evidence = np.column_stack([group_evidence(grid, group, params) for group in model["groups"]])
    per_group = evidence.reshape(-1, GRID_HZ, evidence.shape[1]).max(axis=1)
    return top_mean(per_group, params["top"])


class PayloadWindow:
    def __init__(self, keys):
        self.keys = keys
        self.columns = signal_columns(keys)
        self.previous = {}

    def features(self, signals):
        features = np.full((len(self.keys), PAYLOAD_WIDTH), np.nan)
        for can_id, (times, names, values) in signals.items():
            if can_id not in self.columns:
                continue
            destinations, sources = columns_present(self.columns[can_id], names)
            if destinations:
                values = values[:, sources].astype(float)
                previous = self.previous.get(can_id)
                _, result = payload_features(times, values, previous)
                features[list(destinations)] = result[0]
                self.previous[can_id] = (times[-1], values[-1])
        return features


class TimingWindow:
    def __init__(self, ids):
        self.ids = {can_id: index for index, can_id in enumerate(ids)}
        self.previous = {}

    def features(self, frame_t, frame_id):
        features = np.full((len(self.ids), TIMING_WIDTH), np.nan)
        for can_id, order in id_partitions(frame_id):
            if can_id in self.ids:
                times = frame_t[order]
                _, result = timing_features(times, self.previous.get(can_id))
                if len(result):
                    features[self.ids[can_id]] = result[0]
                self.previous[can_id] = times[-1]
        return features


def id_partitions(frame_id):
    if len(frame_id):
        order = np.argsort(frame_id, kind="stable")
        ids = frame_id[order]
        cuts = np.r_[0, np.flatnonzero(np.diff(ids)) + 1, len(ids)]
        for start, end in zip(cuts, cuts[1:]):
            yield int(ids[start]), order[start:end]


class PhysicalWindow:
    def __init__(self, model, params):
        self.model = model
        self.params = params
        self.columns = signal_columns(model["keys"])
        self.previous = {}
        keep = math.ceil((max(params["lags"]) + 2) / GRID_HZ) * GRID_HZ
        self.history = np.full((keep, len(model["keys"])), np.nan)

    def __call__(self, window):
        first = window.second * GRID_HZ + 1
        grid = np.arange(first, first + GRID_HZ) / GRID_HZ
        current = np.full((GRID_HZ, len(self.model["keys"])), np.nan)
        for can_id, columns in self.columns.items():
            if can_id in window.signals:
                times, names, values = window.signals[can_id]
                previous = self.previous.get(can_id)
                if previous is not None and previous[1] == names:
                    times = np.r_[previous[0], times]
                    values = np.vstack((previous[2], values))
                self.previous[can_id] = (times[-1], names, values[-1:].copy())
            elif can_id in self.previous:
                latest, names, values = self.previous[can_id]
                times = np.array([latest])
            else:
                continue
            destinations, sources = columns_present(columns, names)
            current[:, destinations] = sample_grid(times, values[:, sources], grid)
        combined = np.concatenate((self.history, current))
        self.history = combined[GRID_HZ:]
        return float(p_scores(combined, self.model, self.params)[-1])


def build_detector(params, artifacts):
    model = json.loads(gzip.decompress(artifacts[params["model_path"]]))
    method = params["method"]
    if method == "P":
        return PhysicalWindow(model, params)
    timing = TimingWindow(model.get("ids", ()))
    payload = PayloadWindow(model.get("keys", ()))
    if method == "C1":
        return lambda window: float(top_mean(c1_evidence(
            timing.features(window.frame_t, window.frame_id), model, params), params["top"]))
    if method == "C2":
        return lambda window: float(top_mean(c2_evidence(
            payload.features(window.signals), model, params), params["top"]))
    if method == "C3":
        forest = ForestScorer(model)

        def score(window):
            gaps = (timing.features(window.frame_t, window.frame_id) if params["features"] == "mixed"
                    else np.empty((0, TIMING_WIDTH)))
            row = c3_features(payload.features(window.signals), gaps, params["features"])
            return float(forest.one(row))

        return score
    raise ValueError(f"Unknown H2 method {method}")
