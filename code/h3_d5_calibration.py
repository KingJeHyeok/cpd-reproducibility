"""D5 residual scores and empirical cutoffs shared by fitting and verification."""

from collections import defaultdict
from math import exp, isfinite

from h3_defender_physics import ADC_LIMITS


FALSE_VERDICT_PERCENT = 1
STABLE_PHASES = {"resting", "ready"}


def residual_sample(landing, phase, raw, ambient, now, reading, channel, thermal, scales):
    prediction_soc = landing.energy if landing is not None else None
    prediction_temperature = landing.cool(now, ambient) if landing is not None else None
    sample = dict(context=None, channel_score=None, prediction_score=None, channel_metric=None,
                  prediction_soc=prediction_soc, prediction_temperature=prediction_temperature,
                  suspect_soc=None, suspect_temperature=None, elapsed=None)
    if landing is None or phase not in STABLE_PHASES or raw is None or raw[0] != landing.number:
        return sample
    _, sampled_at, suspect_soc, suspect_temperature = raw
    elapsed = now - sampled_at
    sample["elapsed"] = elapsed
    if not 0 <= elapsed <= 30:
        return sample
    # The landing energy balance predicts constant SOC until charging or dispatch.
    # Propagate the actual temperature observation with the same Newton cooling law as D1.
    if (ambient is not None and ambient not in ADC_LIMITS and
            suspect_temperature is not None and suspect_temperature not in ADC_LIMITS):
        suspect_temperature = ambient + (suspect_temperature - ambient) * exp(-elapsed / landing.tau)
    else:
        suspect_temperature = None

    age = "5" if elapsed <= 5 else "15" if elapsed <= 15 else "30"
    regime = "unknown" if prediction_temperature is None else (
        "cold" if prediction_temperature < 0 else "warm" if prediction_temperature >= 35 else "moderate")
    soc, temperature = reading["soc"], reading["pack_C"]
    c_soc = None if suspect_soc is None else abs(soc - suspect_soc) / .03
    c_temp = None if suspect_temperature is None else abs(temperature - suspect_temperature)
    if channel == "telemetry_transport":
        metric = "transport"
        channel_score = None if c_soc is None or c_temp is None else max(c_soc, c_temp)
    elif channel == "telemetry_update" or (channel == "rest_sample" and thermal):
        metric, channel_score = f"{channel}_temperature", c_temp
    else:
        metric, channel_score = f"{channel}_soc", c_soc
    prediction_score = None if prediction_soc is None or prediction_temperature is None else max(
        abs(soc - prediction_soc) / scales["rest_energy"],
        abs(temperature - prediction_temperature) / scales["thermal"])
    sample.update(context=(age, phase, regime), channel_score=channel_score, channel_metric=metric,
                  prediction_score=prediction_score, suspect_soc=suspect_soc,
                  suspect_temperature=suspect_temperature)
    return sample


def strata(metric, context):
    age, phase, regime = context
    return (f"{metric}/{age}/{phase}/{regime}", f"{metric}/{age}/{phase}/*", f"{metric}/{age}/*/*")


def fit_cutoffs(samples):
    scores = defaultdict(list)
    for sample in samples:
        if sample["context"] is None:
            continue
        metric = sample["channel_metric"]
        for name, value in ((metric, sample["channel_score"]), (f"prediction_{metric}", sample["prediction_score"])):
            if value is not None and isfinite(value):
                for stratum in strata(name, sample["context"]):
                    scores[stratum].append(value)
    cells = {}
    for stratum, values in sorted(scores.items()):
        n = len(values)
        # The (n + 1)-corrected upper order statistic uses strict exceedance, including ties.
        allowed_tail = (n + 1) * FALSE_VERDICT_PERCENT // 100
        cutoff = sorted(values)[n - allowed_tail] if allowed_tail else None
        cells[stratum] = {"samples": n, "cutoff": cutoff}
    return cells


def test_residual(cells, metric, context, score):
    if context is None or score is None or not isfinite(score):
        return {"score": score, "match": None}
    for stratum in strata(metric, context):
        cell = cells.get(stratum)
        if cell is not None and cell["cutoff"] is not None:
            return {"score": score, "match": score <= cell["cutoff"], "stratum": stratum, **cell}
    return {"score": score, "match": None}
