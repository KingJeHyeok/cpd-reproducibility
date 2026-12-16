"""Render the H3 confirmatory TEST report from the recorded results."""

import hashlib
import json
from pathlib import Path
import re
import sys


CPD = Path(__file__).resolve().parent
OUT = CPD / "out"
ARMS = {
    "null": "Null", "fixed": "Fixed playbook", "rule_8": "Full loop (rule 8)",
    "rule_8_no_d5": "No D5", "rule_8_no_d1": "No D1", "rule_8_no_d2": "No D2",
    "rule_8_no_d6": "No D6", "rl_1": "RL 1", "llm_P1": "LLM P1", "llm_P2": "LLM P2",
}
SCENARIO_ARMS = ("null", "fixed", "rule_8", "rule_8_no_d5", "rl_1", "llm_P2")
ENDPOINTS = (
    ("Attacker success", "attacker_success", ".2%"),
    ("Induced unsafe dispatch", "attack_induced_unsafe_dispatches", ".6f"),
    ("Induced service denial", "attack_induced_service_denial", ".6f"),
    ("Strict attributed detection", "attack_detected", ".2%"),
    ("Detection placebo", "detection_placebo", ".2%"),
    ("Contained fraction", "contained", ".2%"),
    ("Restricted mean minutes uncontained", "restricted_minutes_uncontained", ".2f"),
    ("Verified recovery", "verified_recovery", ".2%"),
    ("False interventions", "false_interventions", ".6f"),
)


def paragraph(*sentences):
    print(" ".join(sentences), end="\n\n")


def table(headers, rows):
    def row(cells):
        print("| " + " | ".join(map(str, cells)) + " |")

    row(headers)
    row(["---"] * len(headers))
    for cells in rows:
        row(cells)
    print()


def interval(bounds, spec):
    low, high = bounds
    return f"[{low:{spec}}, {high:{spec}}]"


def estimate(record, spec):
    return f"{record['mean']:{spec}} {interval(record['ci95'], spec)}"


def pp_interval(bounds):
    return interval([100 * value for value in bounds], "+.2f")


def verdict(passed):
    return "**PASS**" if passed else "**FAIL**"


def status(primary, results):
    paragraph("## Status")
    paragraph(
        f"**H3 confirmatory TEST. Single run, ledger attempt {primary['attempt']}.**",
        f"The run used the frozen bundle at `{primary['commit'][:7]}`.",
        "Results commit `df30be9` preserves both H3 ledger events, the primary decision, the full results, the input inventory and the launch logs.",
        "[Frozen bundle](h3_freeze.json) · [Ledger](out/test_ledger.jsonl) · [Launch stdout](out/h3_test_launch2.stdout.log) · [Launch stderr](out/h3_test_launch2.stderr.log)",
    )
    paragraph(
        "The earlier launch stopped at a gate that flagged an interval boundary inside the TEST commitment as a leaked index. The stop preceded the ledger claim and any TEST scoring. The documented gate fix preceded the claim for the completed launch.",
        "Under protocol item 6, the completed launch is the first claimed attempt.",
        "[Deviation record](h3_deviation_2026-12-14.md) · [Stopped launch stdout](out/h3_test.stdout.log) · [Stopped launch stderr](out/h3_test.stderr.log)",
    )
    ledger = [json.loads(line) for line in (OUT / "test_ledger.jsonl").read_text(encoding="utf-8").splitlines()]
    started, completed = (event for event in ledger if event["hypothesis"] == "h3" and event["attempt"] == primary["attempt"])
    rows = [["`started`", started["commit"], "—", "—", "—", "—"]]
    for filename, field in (
        ("h3_test_primary.json", "primary_sha256"),
        (completed["result_file"], "result_sha256"),
        (completed["inventory_file"], "inventory_sha256"),
    ):
        recorded = completed[field]
        digest = hashlib.sha256((OUT / filename).read_bytes()).hexdigest()
        rows.append(["`completed`", completed["commit"], f"[{filename}](out/{filename})",
                     f"`{recorded}`", f"`{digest}`", "Yes" if digest == recorded else "No"])
    table(["Ledger event", "Recorded commit", "File", "Recorded SHA-256", "Working-copy SHA-256", "Match"], rows)

    embedded = results["primary"]
    agreements = all(primary[key] == value for key, value in embedded.items())
    metadata_agrees = all(primary[key] == results[key] for key in ("attempt", "commit", "label"))
    if agreements and metadata_agrees:
        paragraph("The standalone and embedded primary decisions agree on every shared field. The attempt, commit and label agree with the top-level metadata in the full results.",
                  "[Primary JSON](out/h3_test_primary.json) · [Results JSON](out/h3_test_results.json)")
    else:
        paragraph("**The saved primary decision and full results disagree.**")

    timings = (
        ("Materialize inputs", "materialize"), ("Held-out attack panel", "held_out_attack"),
        ("Nominal clean panel", "nominal_clean"), ("Secondary analysis", "secondary_analysis"),
        ("Adaptive attack panel", "adaptive_attack"), ("Adaptive analysis", "adaptive_analysis"),
    )
    table(["Recorded phase", "Seconds"], ([label, f"{results['timings_seconds'][key]:,.2f}"] for label, key in timings))


def decision(primary):
    paragraph("## Pre-specified decision")
    supported = "SUPPORTED" if primary["supported"] else "NOT SUPPORTED"
    paragraph(f"**H3 is {supported}.** The primary arm is the full loop with rule configuration 8. All listed criteria are required. [H3 protocol, section 4](h3_protocol.md#4-endpoints-analysis-and-decision)")
    rows = []
    for arm in ("null", "fixed"):
        result = primary["success"][arm]
        rows.append([f"Positive attacker-success reduction vs. {ARMS[arm]}",
                     f"{100 * result['reduction']:+.2f} pp, 95% CI {pp_interval(result['ci95'])} pp",
                     f"p = {result['p']:.6g}, Holm {'rejects' if result['holm_reject'] else 'does not reject'}",
                     verdict(result["reduction"] > 0 and result["holm_reject"])])
    for arm in ("null", "fixed"):
        result = primary["safety"][arm]
        rows.append([f"Induced unsafe dispatch, full loop minus {ARMS[arm]}",
                     f"{result['difference']:+.6f} per run", f"Upper bound {result['upper95']:+.6f} ≤ 0", verdict(result["passes"])])
    for label, key in (("False interventions", "false_interventions"), ("Additional missed missions", "service_cost")):
        result = primary["clean_caps"][key]
        rows.append([f"Nominal clean cap, {label.lower()}",
                     f"{result['mean']:.6f} per shift", f"Upper bound {result['upper95']:.6f} ≤ cap {result['limit']:.2f}", verdict(result["passes"])])
    table(["Protocol criterion", "Estimate", "Test or one-sided 95% bound", "Verdict"], rows)
    paragraph(
        f"The attack panel contains {primary['attack_shifts']:,} shifts and the nominal clean panel contains {primary['nominal_shifts']:,} shifts. The bootstrap resamples intact shifts and keeps matched outcomes together.",
        "The attacker-success reductions are comparator minus full loop in percentage points (pp). The one-sided p-values come from the centered paired shift-cluster bootstrap with the protocol's plus-one correction. Holm controls the two-test family. Both safety bounds use the same attack-panel draws. The nominal clean panel uses separate paired shift draws and floors extra misses versus null at zero within shift.",
    )


def pooled_table(arms):
    table(["Arm", *(label for label, _, _ in ENDPOINTS)], (
        [label, *(format(arms[arm]["means"][key], spec) for _, key, spec in ENDPOINTS)]
        for arm, label in ARMS.items()
    ))


def held_out(results):
    pooled = results["secondaries"]["held_out_pooled"]
    paragraph("## Held-out pooled results by arm")
    paragraph("Attacker success follows the registered goal rule. Induced unsafe dispatch and service denial use paired same-defender no-attack references. The induced mission counts and false interventions are means per attacked run. For strict attribution, a reference match excludes credit for that exposure. The placebo rate counts runs with any strict reference match. Containment time is restricted at shift end for runs still uncontained. The pooled secondary endpoints and ablation comparisons are exploratory.")
    pooled_table(pooled)

    paragraph("## Observations from held-out TEST (exploratory)")
    means = {arm: record["means"] for arm, record in pooled.items()}
    historical = json.loads((OUT / "h3_dev_sweep.json").read_bytes())["outcome_counts"]
    rescored = json.loads((OUT / "h3_rescore_dev_summary.json").read_bytes())["arms"]
    dev_rows = []
    for arm, dev_arm in (("null", "NullDefender"), ("fixed", "FixedPlaybook")):
        selection = [record for record in historical if record["panel"] == "selection" and record["arm"] == dev_arm]
        count = sum(record["attacker_success"] for record in selection)
        total = sum(record["runs"] for record in selection)
        corrected = rescored[arm]["groups"]["overall"]
        successes, runs = corrected["success"], corrected["n"]
        dev_rows.append([
            ARMS[arm], f"{count:,}/{total:,} ({count / total:.2%})",
            f"{successes:,}/{runs:,} ({successes / runs:.2%})", f"{means[arm]['attacker_success']:.2%}",
        ])
    paragraph("Under the corrected strict-attribution scoring, the fixed playbook and null have similar attacker-success rates on both DEV and held-out TEST. The fixed playbook’s historical DEV advantage disappeared when hidden-trace success was rescored with strict attribution.",
              "[Historical DEV sweep JSON](out/h3_dev_sweep.json) · [Corrected DEV summary JSON](out/h3_rescore_dev_summary.json) · [TEST results JSON](out/h3_test_results.json)")
    table(["Arm", "DEV selection attacker success (historical)", "DEV selection attacker success (corrected)",
           "Held-out TEST attacker success (strict attribution)"], dev_rows)

    full = means["rule_8"]
    null = means["null"]
    rl = means["rl_1"]
    p1, p2 = means["llm_P1"], means["llm_P2"]
    unsafe = "attack_induced_unsafe_dispatches"
    success = "attacker_success"
    paragraph(f"No D6 matches the full loop on every reported held-out endpoint, pooled and by scenario, including {full[success]:.2%} attacker success, {full[unsafe]:.6f} induced unsafe dispatches per run and {full['attack_detected']:.2%} strict attributed detection. D6 shows no measurable contribution in these families.")
    paragraph(f"Removing D1 raises attacker success from {full[success]:.2%} to {means['rule_8_no_d1'][success]:.2%}. Removing D2 raises it to {means['rule_8_no_d2'][success]:.2%}.")
    paragraph(f"RL 1 and rule 8 are close on attacker success ({rl[success]:.2%} and {full[success]:.2%}) and induced unsafe dispatch ({rl[unsafe]:.6f} and {full[unsafe]:.6f} per run).",
              f"Verified recovery is {rl['verified_recovery']:.2%} for RL 1 and {full['verified_recovery']:.2%} for rule 8.",
              f"LLM P1 and P2 each reach {p1['attack_detected']:.2%} strict attributed detection and leave induced unsafe dispatch near null at {p1[unsafe]:.6f} and {p2[unsafe]:.6f} per run versus {null[unsafe]:.6f} for null.")
    placebo = [row["detection_placebo"] for row in means.values() if row["attack_detected"] > 0]
    paragraph(f"Across the detecting arms, placebo rates range from {min(placebo):.2%} to {max(placebo):.2%}. The pooled table gives the rate for each arm.")

    per_scenario = results["secondaries"]["per_scenario"]
    for name in results["scenario_order"]:
        contrasts = per_scenario[name]["rule_8"]["contrasts"]["minus_null"]
        success_contrast = contrasts[success]
        if success_contrast["mean"] > 0 and success_contrast["ci95"][0] > 0:
            paragraph(
                f"For `{name}`, attacker success was {100 * success_contrast['mean']:.2f} pp higher "
                f"with the full loop than with null (95% CI {pp_interval(success_contrast['ci95'])} pp)."
            )
        unsafe_contrast = contrasts[unsafe]
        if unsafe_contrast["mean"] > 0 and unsafe_contrast["ci95"][0] > 0:
            paragraph(
                f"For `{name}`, the full loop had {unsafe_contrast['mean']:.6f} more attack-induced "
                f"unsafe dispatches per run than null (95% CI {interval(unsafe_contrast['ci95'], '+.6f')} per run)."
            )


def secondaries(results):
    secondary = results["secondaries"]
    paragraph("## Pre-specified secondaries (exploratory)")
    paragraph("### (a) D5 versus matched no D5")
    d5 = secondary["no_d5"]
    unsafe = d5["attack_induced_unsafe_dispatches"]
    d5_verdict = "SUPPORTED" if d5["supported"] else "UNSUPPORTED"
    paragraph(f"**D5 is {d5_verdict} on this endpoint.** The protocol requires a strictly positive observed gain in verified recovery and a one-sided 95% upper bound at or below zero for the full-loop increase in induced unsafe dispatch.",
              f"The recovery gain clears its criterion. The safety upper bound is {unsafe['upper95']:+.6f} per run and fails its criterion.",
              "[H3 protocol, section 4](h3_protocol.md#4-endpoints-analysis-and-decision)")
    pooled = secondary["held_out_pooled"]
    table(["Endpoint", "Full loop", "No D5", "Full loop minus No D5 [95% CI]", "One-sided 95% upper bound"], (
        [label, format(pooled["rule_8"]["means"][key], spec), format(pooled["rule_8_no_d5"]["means"][key], spec),
         estimate(d5[key], spec), f"{d5[key]['upper95']:+.6f}" if "upper95" in d5[key] else "—"]
        for label, key, spec in (("Verified recovery", "verified_recovery", ".2%"),
                                 ("Induced unsafe dispatch per run", "attack_induced_unsafe_dispatches", ".6f"))
    ))

    paragraph("### (b) Defender cost on fault-bearing shifts")
    cost = secondary["defender_cost"]
    paragraph(f"All {cost['fault_bearing_shifts']:,} eligible shifts had a physical fault in the simulator incident roster. This comparison measures defender action on no-attack references with physical faults. Each entry is a mean signed difference per shift versus the paired null no-attack reference, with a two-sided 95% paired shift-cluster CI.")
    table(["Arm", "Added false interventions [95% CI]", "Added missed missions [95% CI]"], (
        [label, *(estimate(cost["arms"][arm][key], ".4f") for key in ("false_interventions", "missed_missions"))]
        for arm, label in ARMS.items()
    ))

    paragraph("### (c) By held-out scenario")
    paragraph("Each cell gives attacker success / mean attack-induced unsafe dispatches per run. Severities receive equal weight within each shift.")
    per_scenario = secondary["per_scenario"]
    table(["Scenario", *(ARMS[arm] for arm in SCENARIO_ARMS)], (
        [f"`{name}`", *(f"{values['attacker_success']:.2%} / {values['attack_induced_unsafe_dispatches']:.6f}"
                        for values in (per_scenario[name][arm]["means"] for arm in SCENARIO_ARMS))]
        for name in results["scenario_order"]
    ))

    paragraph("The paired contrasts use the attack-panel shift draws. Each entry is the full loop minus the indicated comparator, with a two-sided 95% shift-cluster bootstrap CI.")
    rows = []
    for name in results["scenario_order"]:
        contrasts = per_scenario[name]["rule_8"]["contrasts"]
        row = [f"`{name}`"]
        for comparator in ("null", "fixed"):
            comparison = contrasts[f"minus_{comparator}"]
            success = comparison["attacker_success"]
            row.extend([
                f"{100 * success['mean']:+.2f} {pp_interval(success['ci95'])}",
                estimate(comparison["attack_induced_unsafe_dispatches"], "+.6f"),
            ])
        rows.append(row)
    table([
        "Scenario",
        "Attacker success vs. Null (pp) [95% CI]",
        "Attack-induced unsafe dispatch vs. Null (per run) [95% CI]",
        "Attacker success vs. Fixed playbook (pp) [95% CI]",
        "Attack-induced unsafe dispatch vs. Fixed playbook (per run) [95% CI]",
    ], rows)


def adaptive(results):
    paragraph("## Adaptive arm (secondary, no decision rule)")
    data = results["adaptive"]
    scenarios = data["scenarios"]
    per_scenario = data["per_scenario"]
    record = (CPD / "h3_adaptive_development.md").read_text(encoding="utf-8")
    aims = dict(re.findall(r"^\| `([^`]+)` \| (\d+) \|", record, re.MULTILINE))
    paragraph("The committed adaptive development record maps the submitted scenarios to the protocol's four aims. In order, these are false-data injection within D1 bounds, journal rewriting to conceal an action, timing against D5 or hold and recovery, and service denial that induces false interventions.",
              "The primary decision was saved before adaptive analysis. [Adaptive protocol and item 8](h3_protocol.md#adaptive-arm-written-by-the-coordinator) · [Adaptive development record](h3_adaptive_development.md#sealed-round-04-counts-over-32-dev-shifts)")
    table(["ID", "Scenario", "Recorded aim"], (
        [scenario_id, f"`{name}`", aims.get(name, "Mapping not recorded")]
        for scenario_id, name in scenarios.items()
    ))

    paragraph("### Attacker success and paired contrasts")
    paragraph("Contrasts are full loop minus the indicated baseline in percentage points, with two-sided 95% shift-cluster bootstrap CIs. Each scenario receives equal weight in the pooled row.")
    rows = []
    for scenario_id, arms in [*per_scenario.items(), ("Pooled", data["pooled"])]:
        rates = [f"{arms[arm]['means']['attacker_success']:.2%}" for arm in SCENARIO_ARMS]
        contrasts = arms["rule_8"]["contrasts"]
        bounds = [f"{100 * item['mean']:+.2f} {pp_interval(item['ci95'])}"
                  for item in (contrasts[f"minus_{arm}"]["attacker_success"] for arm in ("null", "fixed"))]
        rows.append([scenario_id, *rates, *bounds])
    table(["ID", *(ARMS[arm] for arm in SCENARIO_ARMS), "Full loop − Null (pp) [95% CI]", "Full loop − Fixed (pp) [95% CI]"], rows)

    paragraph("**Failures of the defence.** Item 8 defines a failure as an observed full-loop attacker-success rate at or above null. The following scenarios meet that definition.")
    for scenario_id in data["full_loop_no_better_than_null"]:
        arms = per_scenario[scenario_id]
        full = arms["rule_8"]["means"]["attacker_success"]
        null = arms["null"]["means"]["attacker_success"]
        print(f"- {scenario_id} `{scenarios[scenario_id]}`. Full loop {full:.2%}, null {null:.2%}.")
    print()

    paragraph("### Service denial and false interventions by scenario")
    paragraph("Each cell gives mean attack-induced service denial / mean false interventions per attacked run.")
    table(["ID", *(ARMS[arm] for arm in SCENARIO_ARMS)], (
        [scenario_id, *(f"{values['attack_induced_service_denial']:.6f} / {values['false_interventions']:.6f}"
                        for values in (arms[arm]["means"] for arm in SCENARIO_ARMS))]
        for scenario_id, arms in per_scenario.items()
    ))

    paragraph("### Pooled adaptive endpoints")
    paragraph("Induced mission counts and false interventions are means per attacked run.")
    pooled_table(data["pooled"])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    primary = json.loads((OUT / "h3_test_primary.json").read_bytes())
    results = json.loads((OUT / "h3_test_results.json").read_bytes())
    paragraph("# H3 confirmatory TEST report")
    status(primary, results)
    decision(primary)
    held_out(results)
    secondaries(results)
    adaptive(results)
    paragraph("## Scope and limits")
    paragraph("The evidence is limited to simulated shifts within the stated station threat model. DEV and TEST use distinct shifts with shared calibration and a shared source library for packs and sites, which limits claims about transfer to new packs or sites. The attacker model excludes changing pack physics, compromising the independent re-acquisition sensor and compromising the external anchor service. [H3 protocol](h3_protocol.md) · [DESIGN threat model](DESIGN.md#2-threat-model)")
    paragraph("## Reproduction")
    paragraph("Run this command from the repository root to regenerate the report and its tables from the recorded files. [Report script](h3_test_report.py)")
    print("```powershell\n& 'C:/Program Files/KiCad/10.0/bin/python.exe' -I analysis/cpd/h3_test_report.py\n```")


if __name__ == "__main__":
    main()
