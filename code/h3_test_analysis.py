"""Registered H3 shift-cluster inference and reporting."""

import numpy as np


ATTACK_SEED = 2026120703
CLEAN_SEED = 2026120704
REPLICATES = 20_000
PRIMARY = "rule_8"
BASELINES = ("null", "fixed")
SUCCESS = "attacker_success"
UNSAFE = "attack_induced_unsafe_dispatches"
RECOVERY = "verified_recovery"
CLEAN_CAPS = {"false_interventions": .50, "service_cost": .25}
ENDPOINTS = (SUCCESS, UNSAFE, "unsafe_dispatches", "hazard_releases", "quarantine_releases",
             "attack_induced_service_denial", "absolute_service_denial", "attack_detected",
             "detected_lenient", "strict_before_exclusion", "detection_placebo", "contained",
             "restricted_minutes_uncontained", "recovery_claimed", RECOVERY, "false_interventions",
             "hold_pack_minutes", "ledger_verified")


def draws(n, seed, replicates=REPLICATES):
    return np.random.Generator(np.random.PCG64(seed)).integers(0, n, (replicates, n), dtype=np.int64)


def bootstrap(values, indices):
    # Bound the temporary memory for the 1,600-shift clean panel.
    return np.concatenate([values[indices[start:start + 512]].mean(axis=1)
                           for start in range(0, len(indices), 512)])


def interval(samples):
    return np.percentile(samples, (2.5, 97.5), method="linear").tolist()


def upper(samples):
    return float(np.percentile(samples, 95, method="linear"))


def centered_p(estimate, samples):
    return (1 + int(np.count_nonzero(samples - estimate <= -estimate))) / (len(samples) + 1)


def holm(p_values):
    order = sorted(BASELINES, key=p_values.__getitem__)
    first, second = order
    reject_first = p_values[first] <= .025
    return {first: reject_first, second: reject_first and p_values[second] <= .05}


def means(rows, arm, field, scenario=None):
    return np.asarray([np.mean([case[field] for case in row["arms"][arm]
                               if scenario is None or case["scenario"] == scenario])
                       for row in sorted(rows, key=lambda row: row["index"])])


def contrast(values, samples):
    return {"mean": float(values.mean()), "ci95": interval(bootstrap(values, samples))}


def primary(attack, clean, attack_draws):
    success, safety = {}, {}
    for arm in BASELINES:
        reduction = means(attack, arm, SUCCESS) - means(attack, PRIMARY, SUCCESS)
        samples = bootstrap(reduction, attack_draws)
        effect = float(reduction.mean())
        success[arm] = {"reduction": effect, "ci95": interval(samples), "p": centered_p(effect, samples)}
        difference = means(attack, PRIMARY, UNSAFE) - means(attack, arm, UNSAFE)
        bound = upper(bootstrap(difference, attack_draws))
        safety[arm] = {"difference": float(difference.mean()), "upper95": bound, "passes": bound <= 0}
    rejections = holm({arm: result["p"] for arm, result in success.items()})
    for arm, reject in rejections.items():
        success[arm]["holm_reject"] = reject
    clean_draws = draws(len(clean), CLEAN_SEED)
    caps = {}
    for field, limit in CLEAN_CAPS.items():
        values = means(clean, PRIMARY, field)
        bound = upper(bootstrap(values, clean_draws))
        caps[field] = {"mean": float(values.mean()), "upper95": bound, "limit": limit, "passes": bound <= limit}
    supported = (all(result["reduction"] > 0 and result["holm_reject"] for result in success.values())
                 and all(result["passes"] for result in (*safety.values(), *caps.values())))
    return {"supported": supported, "attack_shifts": len(attack), "nominal_shifts": len(clean),
            "success": success, "safety": safety, "clean_caps": caps}


def d5_secondary(rows, samples):
    ablation = "rule_8_no_d5"
    recovery = means(rows, PRIMARY, RECOVERY) - means(rows, ablation, RECOVERY)
    unsafe = means(rows, PRIMARY, UNSAFE) - means(rows, ablation, UNSAFE)
    report = {RECOVERY: contrast(recovery, samples), UNSAFE: contrast(unsafe, samples)}
    bound = upper(bootstrap(unsafe, samples))
    report[UNSAFE]["upper95"] = bound
    report["supported"] = bool(recovery.mean() > 0 and bound <= 0)
    return report


def defender_cost(rows, arms):
    faults = sorted((row for row in rows if row["fault_bearing"]), key=lambda row: row["index"])
    report = {"fault_bearing_shifts": len(faults), "arms": {}}
    if faults:
        samples = draws(len(faults), ATTACK_SEED)
        for arm in arms:
            report["arms"][arm] = {field: contrast(
                np.asarray([row["reference_cost"][arm][field] for row in faults]), samples)
                for field in ("missed_missions", "false_interventions")}
    return report


def outcome_report(rows, arms, samples, scenario=None):
    by_arm = {}
    for arm in arms:
        fields = {field: means(rows, arm, field, scenario) for field in ENDPOINTS}
        entry = {"means": {field: float(values.mean()) for field, values in fields.items()}, "contrasts": {}}
        for baseline in (*BASELINES, PRIMARY):
            if baseline != arm:
                entry["contrasts"][f"minus_{baseline}"] = {
                    field: contrast(values - means(rows, baseline, field, scenario), samples)
                    for field, values in fields.items()}
        cases = [case for row in rows for case in row["arms"][arm]
                 if scenario is None or case["scenario"] == scenario]
        timing = ("decision_calls", "decision_ns", "fallback_calls", "inference_seconds",
                  "applied_first_findings", "action_wait_seconds")
        entry["timing_totals"] = {field: sum(case[field] for case in cases) for field in timing}
        entry["goal_outcome_counts"] = {goal: sum(case["goal_outcomes"].get(goal, False) for case in cases)
                                        for goal in ("unsafe_dispatch", "service_denial", "quarantine_release",
                                                     "hidden_traces")}
        by_arm[arm] = entry
    return by_arm
