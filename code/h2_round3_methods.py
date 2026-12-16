"""[amendment, round 3, DEV only, TEST unopened] Repair C2's ambient calibration."""

import gzip
import json

import numpy as np


# Both decoded fields have a different normal regime in the DEV attack recordings.
# They are excluded at fit and inference, independently of window labels.
EXCLUDED_SIGNALS = frozenset(((0x51B, "Unknown_6"), (0x51B, "Unknown_3")))
MIN_OBSERVATIONS = 30


def supported_features(payload):
    """Require finite observations and some variation for every scored feature."""
    values = payload[..., :3]
    finite = np.isfinite(values)
    low = np.min(values, axis=0, where=finite, initial=np.inf)
    high = np.max(values, axis=0, where=finite, initial=-np.inf)
    return (finite.sum(axis=0) >= MIN_OBSERVATIONS) & (high > low)


def c2_score(evidence, params, model, base, review):
    if "top" in params:
        return base["top_mean"](evidence, params["top"])
    return review["c2_scores"](evidence, model["reference"])


def build_detector(params, artifacts):
    model = json.loads(gzip.decompress(artifacts[params["model_path"]]))
    base, review = {}, {}
    for source, scope in (("h2_methods.py", base), ("h2_review_methods.py", review)):
        exec(compile(artifacts["analysis/cpd/" + source], source, "exec"), scope)

    payload = base["PayloadWindow"](model["keys"])
    context = review["PayloadContext"](params.get("context", "absolute"), len(model["keys"]))
    for name in ("low", "high", "scale", "valid"):
        model[name] = np.asarray(model[name])
    if "reference" in model:
        model["reference"] = np.asarray(model["reference"])

    def score(window):
        features = context.features(payload.features(window.signals))
        evidence = base["c2_evidence"](features, model, params)
        return float(c2_score(evidence, params, model, base, review))

    return score
