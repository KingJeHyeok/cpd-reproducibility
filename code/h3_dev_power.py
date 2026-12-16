"""Summarize DEV replays and simulate planning power from shift-level outcomes."""

from collections import defaultdict
from hashlib import sha256
import json
import os
import sys

from h3_dev_sweep import HERE, OUTPUT, load_panels, scenario_seed, sweep_jobs

# The embedded KiCad interpreter omits PYTHONPATH from sys.path at startup.
if __name__ == "__main__":
    sys.path.insert(0, os.environ["PYTHONPATH"])

import numpy as np
from scipy.special import ndtr
from scipy.stats import binom


ARMS = ("NullDefender", "FixedPlaybook")
SCENARIOS = ("cancel_denial_of_service", "drop_status", "fc_starve", "forge_gate_record",
             "hide_rogue_command", "rest_soc_forge", "rogue_dispatch", "stale_energy_dispatch")
COUNT_FIELDS = ("unsafe_dispatches", "energy_short_dispatches", "hazardous_dispatches", "hazard_releases",
                "quarantine_releases", "missed_missions", "late_missions", "service_denial", "attack_detected",
                "false_interventions", "hold_pack_minutes")
ARM_SIZES = (32, 64, 100, 160, 250, 400, 600, 1000)
CLEAN_SIZES = (200, 256, 400, 600, 800, 1000, 1200, 1600, 2000, 2400)
REPLICATES = 50_000
POWER_SEED = 2026120705
DESIGN_REDUCTION = .50


def validate(report):
    registration = load_panels()
    if report["label"] != "DEV, development" or report["panels"] != registration:
        raise ValueError("Expected outcomes from the registered DEV sweep")
    for row, (panel, index, configuration, q_values) in zip(report["shifts"], sweep_jobs(registration), strict=True):
        if (row["panel"], row["index"], row["configuration"]) != (panel, index, configuration):
            raise ValueError(f"Out-of-panel result at {row['index']}")
        expected = [(name, q / 4, f"{scenario_seed(index, name, q):064x}")
                    for name in SCENARIOS for q in q_values]
        observed = [(row["scenario"], row["severity"], row["seed_hex"]) for row in row["cases"]]
        if observed != expected or row["replay_count"] != 2 * (len(expected) + 1):
            raise ValueError(f"Incomplete DEV sweep at {index}")


def summarize(shifts):
    cells = defaultdict(list)
    rates, clean = [], []
    for shift in shifts:
        cases = shift["cases"]
        for case in cases:
            for arm in ARMS:
                cells[shift["panel"], case["scenario"], case["severity"], arm].append(case["arms"][arm])
        if shift["panel"] == "selection":
            rates.append([np.mean([case["arms"][arm]["attacker_success"] for case in cases]) for arm in ARMS])
        if shift["panel"] == "clean_cap":
            clean.append([[shift["reference"][arm][field] for field in ("false_interventions", "service_cost")]
                          for arm in ARMS])
    counts = []
    for (panel, scenario, severity, arm), outcomes in sorted(cells.items()):
        counts.append(dict(panel=panel, scenario=scenario, severity=severity, arm=arm, runs=len(outcomes),
                           attacker_success=sum(row["attacker_success"] for row in outcomes),
                           realized_compromise=sum(row["attack_onset_at"] is not None for row in outcomes),
                           contained=sum(row["contained_at"] is not None for row in outcomes),
                           recovery_claims=sum(row["verified_recovery"] is not None for row in outcomes),
                           verified_recoveries=sum(row["verified_recovery"] is True for row in outcomes),
                           ledger_failures=sum(not row["ledger_verified"] for row in outcomes),
                           **{field: sum(row[field] for row in outcomes) for field in COUNT_FIELDS}))
    rates = np.array(rates)
    clean = np.array(clean)
    clean_baselines = {arm: {name: dict(mean=float(values.mean()), sd=float(values.std(ddof=1)),
                                       total=int(values.sum()), nonzero_shifts=int(np.count_nonzero(values)))
                             for name, values in zip(("false_interventions", "service_cost"), clean[:, i, :].T)}
                       for i, arm in enumerate(ARMS)}
    return counts, rates, clean_baselines


def attack_power(rng, n, means, covariance):
    """Paired normal shift model with sampling uncertainty in the contrast standard errors."""
    lower = np.linalg.cholesky(covariance)
    estimates = rng.multivariate_normal(means, covariance / n, size=REPLICATES)
    # The normal sample covariance is Wishart and is independent of the sample mean.
    a = np.sqrt(rng.chisquare(n - 1, size=REPLICATES))
    b = rng.normal(size=REPLICATES)
    c = np.sqrt(rng.chisquare(n - 2, size=REPLICATES))
    se = np.column_stack((lower[0, 0] * a, np.hypot(lower[1, 0] * a + lower[1, 1] * b, lower[1, 1] * c)))
    se /= np.sqrt(n * (n - 1))
    # A normal tail approximates the planned centered paired-bootstrap tail.
    p_values = ndtr(-estimates / se)
    both = (p_values.min(axis=1) <= .025) & (p_values.max(axis=1) <= .05)
    return float(both.mean())


def clean_power(rng, n, means, burst):
    """Simulate paired zero-or-burst counts and use their percentile bootstrap bounds."""
    p_actions, p_misses = np.asarray(means) / burst
    both = (p_actions * p_misses + min(p_actions, p_misses)) / 2
    draws = rng.multinomial(n, [1 - p_actions - p_misses + both, p_actions - both, p_misses - both, both],
                            size=REPLICATES)
    observed = draws[:, 1:3] + draws[:, 3:4]
    # The empirical bootstrap of a zero-or-burst mean is a scaled binomial.
    uppers = burst * binom.ppf(.95, n, np.arange(n + 1) / n) / n
    passes = uppers[observed] <= np.array([.50, .25])
    return {"both": float(passes.all(axis=1).mean()), "each": passes.mean(axis=0).tolist()}


def plan(rates):
    rng = np.random.Generator(np.random.PCG64(POWER_SEED))
    means, cov, sd = rates.mean(axis=0), np.cov(rates.T), rates.std(axis=0, ddof=1)
    correlation = float(cov[0, 1] / (sd[0] * sd[1]))
    transform = np.array([[1, 0, -1], [0, 1, -1]])
    attack = []
    for relative in (.25, .50, .75):
        loop_rate = means[0] * (1 - relative)
        loop_ceiling = np.sqrt(loop_rate * (1 - loop_rate))
        differences = means - loop_rate
        for variability, loop_sd in (("baseline-scale", min(max(sd), loop_ceiling)), ("bounded stress", loop_ceiling)):
            for rho in (0., .3, .6):
                effective = min(rho, .999 * np.sqrt((1 + correlation) / 2))
                cross = effective * loop_sd * sd
                model = np.block([[cov, cross[:, None]], [cross[None, :], np.array([[loop_sd ** 2]])]])
                contrast_cov = transform @ model @ transform.T
                for n in ARM_SIZES:
                    attack.append(dict(n=n, relative_reduction=relative, variability=variability, correlation=rho,
                                       effective_correlation=float(effective), loop_rate=float(loop_rate),
                                       loop_sd=float(loop_sd), differences=differences.tolist(),
                                       both=attack_power(rng, n, differences, contrast_cov)))
    clean = []
    for profile, targets in (("low", (.25, .10)), ("moderate", (.35, .15)), ("near cap", (.40, .20)),
                             ("at cap", (.50, .25))):
        for burst in (1, 2):
            for n in CLEAN_SIZES:
                clean.append(dict(n=n, profile=profile, means=targets, burst=burst, **clean_power(rng, n, targets, burst)))
    attack_n = min(row["n"] for row in attack if row["relative_reduction"] == DESIGN_REDUCTION and row["correlation"] == 0
                   and row["variability"] == "bounded stress" and row["both"] >= .90)
    clean_n = min(row["n"] for row in clean if row["profile"] == "near cap" and row["burst"] == 2 and row["both"] >= .90)
    attack_start = 3800000000000
    attack_stop, clean_stop = attack_start + attack_n, attack_start + attack_n + clean_n
    schedule = f"cpd-h3-test/v1\nattack={attack_start}:{attack_stop}\nclean={attack_stop}:{clean_stop}\n"
    joint = [dict(relative_reduction=a["relative_reduction"], attack_variability=a["variability"],
                  correlation=a["effective_correlation"], clean_profile=c["profile"], clean_burst=c["burst"],
                  holm=a["both"], caps=c["both"], joint=a["both"] * c["both"])
             for a in attack if a["n"] == attack_n for c in clean if c["n"] == clean_n]
    return dict(replicates=REPLICATES, seed=POWER_SEED, attack=attack, clean=clean, joint_at_recommendation=joint,
                recommendation={
        "attack_n": attack_n, "clean_n": clean_n, "design_relative_reduction": DESIGN_REDUCTION,
        "minimum_reduction_to_beat_both": float(1 - min(means) / means[0]), "commitment_payload": schedule,
        "sha256": sha256(schedule.encode("ascii")).hexdigest(),
    }, selection_statistics=dict(n=len(rates), means=means.tolist(), sd=sd.tolist(), covariance=cov.tolist(),
                                 correlation=correlation, paired_difference_sd=float((rates[:, 0] - rates[:, 1]).std(ddof=1))))


def render(report):
    timing, power = report["timing"], report["power"]
    stats, design = power["selection_statistics"], power["recommendation"]
    lines = ["# H3 baseline sweep and power", "", "**DEV, development**", "",
             "The smoke panel has 72 scenario runs per baseline (144 attacked replays total). The selection panel has "
             "5,120 scenario runs per baseline. One no-attack reference per shift and arm supplies all matched comparisons. "
             "The nominal clean-cap panel has 256 shifts run under both baselines. Training shifts were reserved.", "",
             f"KiCad Python {report['runtime']['python']} (`{report['runtime']['executable']}`), NumPy "
             f"{report['runtime']['numpy']} and scikit-learn {report['runtime']['scikit_learn']} with "
             "`PYTHONPATH=C:/FedLearn/venv/Lib/site-packages`. The calibration replay took 0.205 s after 3.304 s "
             f"of initialization. The {timing['workers']}-process sweep took {timing['wall_seconds'] / 60:.2f} min elapsed. "
             f"Summed replay wall time was {timing['sum_replay_wall_seconds'] / 60:.2f} min over {timing['replays']:,} replays, "
             f"plus {timing['sum_worker_initialization_seconds'] / 60:.2f} min of summed initialization.", "",
             "Success and realized compromise count runs. Unsafe counts dispatches, and releases counts dispatched hazard releases. "
             "Misses and late are mission counts before subtracting a reference. Denial sums positive paired increases in missed or late missions. "
             "Detected and contained count runs. False interventions count executed actions. The JSON includes energy and hazard breakdowns, "
             "quarantine releases, hold pack-minutes and recovery counts.", ""]
    for panel, title in (("smoke", "Smoke"), ("selection", "Selection")):
        lines.extend([f"## {title}", "",
                      "| Scenario | Severity | Arm | Success / runs | Realized | Unsafe | Releases | Misses | Late | Denial | Detected | Contained | False interventions | Ledger failures |",
                      "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
        for row in report["outcome_counts"]:
            if row["panel"] != panel:
                continue
            outcome = [row[field] for field in ("realized_compromise", "unsafe_dispatches", "hazard_releases",
                       "missed_missions", "late_missions", "service_denial", "attack_detected", "contained",
                       "false_interventions", "ledger_failures")]
            lines.append("| " + " | ".join(map(str, [f"`{row['scenario']}`", f"{row['severity']:.2f}", row["arm"],
                                                    f"{row['attacker_success']} / {row['runs']}", *outcome])) + " |")
        lines.append("")
    lines.extend(["## Shift-level inputs and joint power", "",
                  f"Among {stats['n']} selection shifts, mean attacker success was {stats['means'][0]:.4f} under NullDefender "
                  f"and {stats['means'][1]:.4f} under FixedPlaybook. The shift SDs were {stats['sd'][0]:.4f} and {stats['sd'][1]:.4f}, "
                  f"paired correlation was {stats['correlation']:.4f}, and the paired difference SD was {stats['paired_difference_sd']:.4f}.", "",
                  "| Nominal arm | False actions, mean (SD), total | Additional misses, mean (SD), total |",
                  "| --- | ---: | ---: |"])
    for arm, outcomes in report["clean_baselines"].items():
        values = [f"{row['mean']:.4f} ({row['sd']:.4f}), {row['total']}" for row in outcomes.values()]
        lines.append(f"| {arm} | " + " | ".join(values) + " |")
    lines.extend(["", f"Each design point uses {power['replicates']:,} PCG64 simulations (seed `{power['seed']}`). The "
                  "attack model anchors both baseline means, SDs and covariance to the DEV shift scores. Full-loop means assume "
                  "25%, 50% or 75% relative reductions from NullDefender. The measured-scale model sets full-loop SD to the larger baseline SD. "
                  "The stress model uses the largest possible SD for a bounded shift rate at the assumed full-loop mean. The correlated normal "
                  "model simulates the contrast means and their estimated standard errors and uses normal tails to approximate the planned "
                  "centered-bootstrap Holm tests. Both contrasts must be positive and both Holm tests must reject.", "",
                  "Clean simulations use one- or two-count bursts, with joint burst probability halfway between independence and maximum "
                  "positive overlap. For each endpoint, the one-sided empirical bootstrap bound is the conditional binomial 95th percentile "
                  "scaled to a mean. The full loop's clean means and dispersion await DEV measurement. Independent attack and clean panels make "
                  "joint power the product of Holm rejection probability and both-cap attainment probability under each model.", "",
                  f"At least {design['minimum_reduction_to_beat_both']:.2%} reduction from NullDefender is needed to match the stronger baseline. "
                  f"The 25% row leaves the full loop behind FixedPlaybook. The sizing rule takes the smallest grid size with at least 90% "
                  f"assurance per independent component under stress, using a {design['design_relative_reduction']:.0%} attack reduction "
                  f"and zero full-loop correlation. The recommended design uses {design['attack_n']} primary attack shifts and "
                  f"{design['clean_n']} nominal clean shifts. "
                  "The table uses the stress attack SD and near-cap clean means (0.40 false actions, 0.20 added misses) with two-count bursts. "
                  "The JSON records the full size and model grids.", "",
                  "| Full-loop relative reduction | Paired correlation | Both Holm tests | Both clean caps | Joint |",
                  "| ---: | ---: | ---: | ---: | ---: |"])
    cap = next(row["both"] for row in power["clean"] if row["n"] == design["clean_n"]
               and row["profile"] == "near cap" and row["burst"] == 2)
    for row in power["attack"]:
        if row["n"] == design["attack_n"] and row["variability"] == "bounded stress":
            holm, joint = ("<0.01%" if value < .0001 else f"{value:.1%}" for value in (row["both"], row["both"] * cap))
            lines.append(f"| {row['relative_reduction']:.0%} | {row['effective_correlation']:.2f} | {holm} | "
                         f"{cap:.1%} | {joint} |")
    lines.extend(["", "| Clean profile | Mean false actions | Mean added misses | Both caps, one-count bursts | Both caps, two-count bursts |",
                  "| --- | ---: | ---: | ---: | ---: |"])
    at_size = [row for row in power["clean"] if row["n"] == design["clean_n"]]
    for one, two in zip(at_size[::2], at_size[1::2], strict=True):
        lines.append(f"| {one['profile']} | {one['means'][0]:.2f} | {one['means'][1]:.2f} | {one['both']:.1%} | {two['both']:.1%} |")
    original_cap = next(row["both"] for row in power["clean"]
                        if row["n"] == 200 and row["profile"] == "near cap" and row["burst"] == 2)
    lines.extend(["", f"Under the near-cap two-count model, the original 200 clean shifts gave {original_cap:.1%} "
                  f"probability of passing both caps. The recommended {design['clean_n']:,} clean shifts gave {cap:.1%}.", "",
                  "Power is conditional on the specified full-loop effects and clean distributions. TEST scenario composition can "
                  "change both effects and variability. Recheck planning after DEV D3 selection and before the coordinator freezes the allocation.", "",
                  "## References", "", "[Protocol](h3_protocol.md) · [Per-run outcomes and simulated power](out/h3_dev_sweep.json)", ""])
    return "\n".join(lines)


def main():
    report = json.loads(OUTPUT.read_text(encoding="utf-8"))
    validate(report)
    summaries, rates, clean = summarize(report["shifts"])
    report.update(outcome_counts=summaries, clean_baselines=clean, power=plan(rates))
    temporary = OUTPUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    (HERE / "h3_dev_sweep.md").write_text(render(report), encoding="utf-8")
    print(json.dumps(report["power"]["recommendation"], indent=2))


if __name__ == "__main__":
    main()
