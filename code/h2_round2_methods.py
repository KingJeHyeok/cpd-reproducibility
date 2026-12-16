"""Frozen window scorer for H2's discrete and continuous consistency model."""

import gzip
import json

import numpy as np


def state_codes(values, states):
    states = np.asarray(states)
    index = np.searchsorted(states, values).clip(0, len(states) - 1)
    return np.where(values == states[index], index, len(states))


def discrete_evidence(grid, rules, grid_hz, persistence):
    """Use the kth largest surprise in each window to discount brief transitions."""
    evidence = np.zeros((len(grid) // grid_hz, len(rules)))
    for column, rule in enumerate(rules):
        target = grid[:, rule["target"]]
        context = grid[:, rule["predictor"]]
        observed = state_codes(target, rule["target_states"])
        predictor = state_codes(context, rule["predictor_states"])
        table = np.asarray(rule["surprise"])
        surprise = np.where(np.isfinite(target), table[predictor, observed], 0)
        windows = surprise.reshape(-1, grid_hz)
        evidence[:, column] = np.partition(windows, -persistence, axis=1)[:, -persistence]
    return evidence


def discrete_scores(grid, model, grid_hz, persistence):
    evidence = discrete_evidence(grid, model["rules"], grid_hz, persistence)
    return (evidence / model["scale"]).max(axis=1)


def combine(continuous, discrete, model, params):
    mode = params["component"]
    if mode == "continuous":
        return continuous
    if mode == "discrete":
        return discrete
    continuous = continuous / model["continuous_unit"]
    discrete = params["discrete_weight"] * discrete / model["discrete_unit"]
    if params["fusion"] == "sum":
        return continuous + discrete
    return np.maximum(continuous, discrete)


class DiscreteWindow:
    def __init__(self, model, persistence, base):
        self.model = model
        self.persistence = persistence
        self.base = base
        self.columns = base["signal_columns"](model["keys"])
        self.previous = {}

    def __call__(self, window):
        hz = self.base["GRID_HZ"]
        first = window.second * hz + 1
        ticks = np.arange(first, first + hz) / hz
        grid = np.full((hz, len(self.model["keys"])), np.nan)
        for can_id, columns in self.columns.items():
            previous = self.previous.get(can_id)
            if can_id in window.signals:
                times, names, values = window.signals[can_id]
                if previous is not None and previous[1] == names:
                    times = np.r_[previous[0], times]
                    values = np.vstack((previous[2], values))
                self.previous[can_id] = (times[-1], names, values[-1:].copy())
            elif previous is not None:
                latest, names, values = previous
                times = np.array([latest])
            else:
                continue
            destinations, sources = self.base["columns_present"](columns, names)
            grid[:, destinations] = self.base["sample_grid"](times, values[:, sources], ticks)
        return float(discrete_scores(grid, self.model, hz, self.persistence)[0])


def build_detector(params, artifacts):
    model = json.loads(gzip.decompress(artifacts[params["model_path"]]))
    # The model artifact pins the normalized source of the original continuous scorer.
    base = {}
    exec(compile(model["continuous_source"], "h2_methods.py", "exec"), base)
    physical = base["PhysicalWindow"](model["continuous"], params["continuous"])
    discrete = DiscreteWindow(model["discrete"], params["persistence"], base)

    def score(window):
        mode = params["component"]
        continuous = physical(window) if mode != "discrete" else 0.0
        surprise = discrete(window) if mode != "continuous" else 0.0
        return float(combine(continuous, surprise, model, params))

    return score
