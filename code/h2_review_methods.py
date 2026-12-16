"""[amendment, pre-freeze review, DEV only, TEST unopened] Calibrate per-signal and own-lag controls."""

import gzip
import json

import numpy as np


def c2_scores(evidence, reference):
    """Use the most extreme conservative empirical upper-tail probability."""
    row = np.asarray(evidence)
    smallest = np.ones(row.shape[:-1])
    for column, clean in enumerate(reference):
        tail = len(clean) - np.searchsorted(clean, row[..., column], side="left")
        smallest = np.minimum(smallest, (tail + 1) / (len(clean) + 1))
    return 1 - smallest


class PayloadContext:
    """[amendment, pre-freeze review, DEV only, TEST unopened] Control persistent level shifts."""

    def __init__(self, mode, signals):
        self.mode = mode
        self.level = np.full(signals, np.nan)

    def features(self, row):
        if self.mode == "absolute":
            return row
        mean = row[:, 3]
        if self.mode == "window":
            baseline = mean
        else:
            baseline = np.where(np.isfinite(self.level), self.level, mean)
            self.level = (baseline if self.mode == "first"
                          else np.where(np.isfinite(mean), mean, self.level))
        adjusted = row.copy()
        adjusted[:, :2] -= baseline[:, None]
        return adjusted


def c2_context(payload, mode):
    context = PayloadContext(mode, payload.shape[1])
    return np.stack([context.features(row) for row in payload]) if mode != "absolute" else payload


def build_detector(params, artifacts):
    model = json.loads(gzip.decompress(artifacts[params["model_path"]]))
    # Reuse the exact window features and residual pipeline pinned by the study.
    base = {}
    exec(compile(artifacts["analysis/cpd/h2_methods.py"], "h2_methods.py", "exec"), base)
    if params["method"] == "C4":
        return base["PhysicalWindow"](model, params)
    if params["method"] != "C2":
        raise ValueError(f"Unknown H2 review method {params['method']}")

    payload = base["PayloadWindow"](model["keys"])
    context = PayloadContext(params.get("context", "absolute"), len(model["keys"]))
    reference = np.asarray(model["reference"])
    for name in ("low", "high", "scale", "valid"):
        model[name] = np.asarray(model[name])

    def score(window):
        evidence = base["c2_evidence"](context.features(payload.features(window.signals)), model, params)
        return float(c2_scores(evidence, reference))

    return score
