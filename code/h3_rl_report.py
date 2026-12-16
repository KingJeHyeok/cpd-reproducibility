"""Render the H3 RL and rule comparison from the DEV result ledger."""

import json
from pathlib import Path


def value(number):
    if number is None:
        return "—"
    if isinstance(number, int):
        return f"{number:,}"
    return f"{number:,.4f}"


def pair(rule, rl, field):
    return f"{value(rule[field])} / {value(rl[field])}"


def render(result):
    rule, rl = (result["summary"][key] for key in ("rule", "rl"))
    record = result["selection"]
    runtime = result["runtime"]
    text = [
        "# H3 D3 contextual bandit against rule",
        "", f"**{result['label']}**", "",
        "Both arms use the configuration 8 screen, station state, action verifier, D5 recovery and substitution limits. "
        "The bandit groups findings by channel, evidence cue, residual magnitude and observed pack readiness. "
        "It chooses the rule playbook, an incident alone, or an incident with the configured hold where applicable. "
        "The inherited rule response handles repeated findings, and D5 handles independent readings and refreshes. "
        "A context without a positive supported training advantage uses the rule playbook.", "",
        "The process pool used Python " + runtime["python"] + ", NumPy " + runtime["numpy"] +
        ", and scikit-learn " + runtime["scikit_learn"] + ". The training unit is an attacked shift and its matched "
        "uncompromised replay. Two scenarios per shift were sampled with a fixed PCG64 seed. A sampled context was "
        "tested through all its allowed response bundles. Each reward subtracts 30 per attacker success, 10 per "
        "induced unsafe dispatch, 4 per induced missed or late mission and 0.02 per false intervention. The clean "
        "member contributes its false interventions. Outcome scoring happens after each replay.", "",
        "## Training curve", "",
        "Each row covers the next 32 shifts. The previous checkpoint is scored only on the context tried in each "
        "new pair, with the playbook active in all other contexts. The curve measures these single-context trials.", "",
        "| Shifts seen | Pairs seen | Rule mean reward | Previous checkpoint mean reward | Learned contexts |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result["training_curves"]:
        text.append(f"| {row['shifts']} | {row['episodes']} | {row['rule_mean_reward']:.4f} | "
                    f"{row['previous_policy_mean_reward']:.4f} | {row['learned_contexts']} |")
    text += ["", "## DEV selection", "",
             "| Configuration | Contexts with learned responses | Attacker successes | Induced unsafe | Clean false / misses | Eligible |",
             "| ---: | ---: | ---: | ---: | ---: | --- |"]
    for number, row in record["candidates"].items():
        if row["status"] == "duplicate":
            text.append(f"| {number} | {len(row['policy'])} | Same policy as {row['same_policy_as']} | — | — | — |")
            continue
        text.append(f"| {number} | {len(row['policy'])} | {row['successes']} | "
                    f"{row['attack_induced_unsafe_dispatches']} | {row['false_interventions_per_clean_shift']:.4f} / "
                    f"{row['additional_misses_per_clean_shift']:.4f} | {'yes' if row['eligible'] else 'no'} |")
    text += ["", f"Selected RL configuration {record['selected']} from {record['evaluations_used']} distinct "
             f"policies. The safety cap was {record['safety_gate']} induced unsafe dispatches. "
             f"SHA-256 `{record['frozen_sha256']}`. [Frozen policy](frozen/h3_full_rl.json)", "",
             "## Overall selection-panel results", "",
             "| Metric | Rule | RL |",
             "| --- | ---: | ---: |"]
    for metric in rule["overall"]:
        label = {"realised": "Realized attacks", "mean_screened_decision_us": "Mean screened decision (µs)",
                 "d3_elapsed_ns": "Screened decision time (ns)"}.get(metric, metric.replace("_", " "))
        text.append(f"| {label} | {value(rule['overall'][metric])} | {value(rl['overall'][metric])} |")
    for endpoint in ("attacker_success", "detected", "contained", "verified_recoveries"):
        rates = [f"{summary['overall'][endpoint] / summary['overall']['runs']:.2%}" for summary in (rule, rl)]
        text.append(f"| {endpoint.replace('_', ' ')} per attacked run | {rates[0]} | {rates[1]} |")
    text += ["", "Screened decision timing is wall clock from the common D3 entry through the action tuple, "
             "including any D5 handling on that delivery. The mean divides total elapsed time by the number of "
             "screened calls. Both arms ran in the process pool, so timing includes load variation. Independent "
             "acquisition and containment use the modeled station clock.", "", "## Nominal clean caps", "",
             "| Metric | Rule total / mean / upper 95% | RL total / mean / upper 95% |",
             "| --- | ---: | ---: |"]
    for metric in rule["clean_cap"]:
        measures = [" / ".join(value(summary["clean_cap"][metric][key]) for key in ("total", "mean", "upper_95"))
                    for summary in (rule, rl)]
        text.append(f"| {metric.replace('_', ' ')} | {measures[0]} | {measures[1]} |")
    text += ["", "## Selection results by scenario", "", "Each cell gives rule / RL across 640 attacked runs.", "",
             "| Scenario | Successes | Unsafe total | Induced unsafe | Induced denial | Hazard releases | "
             "Contained | Verified recoveries | Mean screened decision (µs) |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    fields = ("attacker_success", "unsafe_dispatches", "attack_induced_unsafe_dispatches", "attack_induced_service_denial",
              "hazard_releases", "contained", "verified_recoveries", "mean_screened_decision_us")
    for scenario, rule_metrics in rule["by_scenario"].items():
        cells = [pair(rule_metrics, rl["by_scenario"][scenario], field) for field in fields]
        text.append(f"| `{scenario}` | " + " | ".join(cells) + " |")
    text += ["", "The machine-readable report includes every endpoint for each scenario and each of the four "
             "severity levels, timing counts, attack-matching evidence, sequence-gap-only detections, and D5 "
             "verdict breakdowns. [DEV results](out/h3_rl_dev.json) · [Training trials and tables](out/h3_rl_training.json)", "",
             "The learned advantages are estimates for one changed context at a time. The selection replay tests "
             "their combined effect. Sparse contexts use the default playbook. The selection metrics are descriptive.", ""]
    path = Path(__file__).resolve().with_name("h3_rl_dev.md")
    path.write_text("\n".join(text), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    result_path = Path(__file__).resolve().parent / "out" / "h3_rl_dev.json"
    render(json.loads(result_path.read_bytes()))
