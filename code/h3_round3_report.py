"""Render the H3 round-3 DEV endpoints, audit and selection record."""

from hashlib import sha256
from statistics import mean

from h3_defender_dev_report import (
    D5_CASES, NAMES, VERIFICATION_FIELDS, comparisons, d5_cases, load, mark_sequence_gap, minutes, pct,
    secondary_comparisons, summarize, validate,
)
from h3_defender_dev_run import FROZEN, HERE, LABEL, OUT, write_json
from h3_round3_dev import DIAGNOSIS, LEDGER, attack_totals, baseline_path, candidate_path, select


STEM = "h3_defender_round3_dev"
PAIR_FIELDS = ("attacker_success", "unsafe_dispatches", "attack_induced_unsafe_dispatches",
               "absolute_service_denial", "attack_induced_service_denial", "verified_recoveries")


def cases(run):
    return (case for shift in run["selection"] for case in shift["cases"])


def reference_changes(registration):
    old = load(OUT / "h3_defender_dev.json")
    if old["round"] != 2:
        raise ValueError("Expected the historical round-2 report")
    result = {}
    for arm in (*NAMES, "candidate4"):
        run = load(baseline_path(arm))
        validate(arm, run, registration)
        original = (old["round2_candidate_outcomes"]["4"] if arm == "candidate4"
                    else old["summary"][arm]["overall"])
        paired = attack_totals(run)
        by_scenario = {}
        if arm in NAMES:
            for prior, new in zip(cases(old["arms"][arm]), cases(run), strict=True):
                if any(prior[key] != new[key] for key in ("scenario", "severity", "seed_hex")):
                    raise ValueError(f"Historical fixture identities differ for {arm}")
                scenario = by_scenario.setdefault(new["scenario"], dict.fromkeys(PAIR_FIELDS, 0))
                for key in PAIR_FIELDS:
                    if key == "verified_recoveries":
                        before = prior["verified_recovery"] is True
                        after = new["verified_recovery"] is True
                    else:
                        before, after = prior[key], new[key]
                    scenario[key] += int(after) - int(before)
        result[arm] = dict(before={key: original[key] for key in PAIR_FIELDS}, after=paired,
                           delta={key: paired[key] - original[key] for key in PAIR_FIELDS},
                           by_scenario_delta=by_scenario)
    return result


def prepare(run, registration, arm):
    validate(arm, run, registration)
    for row in (*cases(run), *(shift["clean"] for shift in run["clean_cap"])):
        row.pop("audit", None)
        row["d3_elapsed_ns"] = row.pop("d3_cpu_ns", 0)
        mark_sequence_gap(row["incidents"])
        if decisions := row.pop("verifications", ()):
            row["verification_checks"] = [[decision.get(key) for key in VERIFICATION_FIELDS]
                                          for decision in decisions]
    return run


def bootstrap_safety(arms, draws):
    import numpy as np

    def scores(arm):
        return np.array([mean(case["attack_induced_unsafe_dispatches"] for case in shift["cases"])
                         for shift in arms[arm]["selection"]])

    difference = scores("full") - scores("null")
    bound = float(np.quantile(difference[draws].mean(axis=1), .95))
    return dict(full_minus_null_per_run=float(difference.mean()), upper_95=bound, passes_bound=bound <= 0)


def hypothesis(summary, record):
    full, control = (summary[arm]["overall"] for arm in ("full", "no_d5"))
    delta = {key: full[key] - control[key] for key in PAIR_FIELDS}
    recovery = full["verified_recoveries"] / full["runs"]
    safe = delta["attack_induced_unsafe_dispatches"] <= 0
    return dict(delta=delta, unsafe_at_most_no_d5=safe, verified_recovery_rate=recovery,
                expected_result_met=safe and recovery > .25,
                any_eligible_beats_no_d5=any(row["eligible"] and row["beats_no_d5"]
                                            for row in record["configurations"].values()))


def report(registration):
    import numpy as np

    record = load(LEDGER)
    number = select(record)
    diagnosis = load(DIAGNOSIS)
    changes = reference_changes(registration)
    result = dict(label=LABEL, round=3, panels=registration, selection=record,
                  round2_reference_changes=changes, round2_mechanisms=diagnosis,
                  verification_check_fields=VERIFICATION_FIELDS)
    if number is not None:
        if number != record.get("selected"):
            raise ValueError("Complete the matched ablations and freeze the selected configuration first")
        for arm, digest in record["frozen_sha256"].items():
            stem = "h3_full_rule" if arm == "full" else f"h3_ablation_{arm}"
            path = FROZEN / f"{stem}.json"
            if (digest != sha256(path.read_bytes()).hexdigest()
                    or digest != path.with_suffix(".sha256").read_text(encoding="ascii").split()[0]):
                raise ValueError(f"Freeze checksum mismatch for {arm}")
            for source, source_digest in load(path)["source_sha256"].items():
                if source_digest != sha256((HERE / source).read_bytes()).hexdigest():
                    raise ValueError(f"Freeze source mismatch for {source}")
        reused = {"null", "fixed", "no_d5"}
        arms = {arm: prepare(load(baseline_path(arm) if arm in reused else candidate_path(number, arm)),
                             registration, arm) for arm in NAMES}
        arms["no_d5"]["config"] = arms["full"]["config"]
        arms["no_d5"]["reused_corrected_round2_replay"] = True

        def draws(panel, seed):
            size = registration[panel]["size"]
            return np.random.Generator(np.random.PCG64(seed)).integers(size, size=(20_000, size))

        attack = draws("selection", 2026120703)
        clean = draws("clean_cap", 2026120704)
        summary = {arm: summarize(run, clean) for arm, run in arms.items()}
        for arm, run in arms.items():
            groups = {name: [] for name in summary[arm]["by_scenario"]}
            for case in cases(run):
                groups[case["scenario"]].append(case)
            summary[arm]["d5_cases_by_scenario"] = {name: d5_cases(group) for name, group in groups.items()}
        result.update(arms=arms, summary=summary, runtime=arms["full"]["config"]["priors"]["runtime"],
                      hypothesis=hypothesis(summary, record),
                      paired_bootstrap=comparisons(arms, attack),
                      exploratory_secondary_bootstrap=secondary_comparisons(arms, attack),
                      exploratory_safety_bound=bootstrap_safety(arms, attack))
    write_json(OUT / f"{STEM}.json", result)
    (HERE / f"{STEM}.md").write_text(markdown(result), encoding="utf-8")


def markdown(report):
    lines = ["# H3 defender round 3", "", f"**{LABEL}**", "",
             "The registered DEV selection panel has 160 shifts and 32 scenario/severity pairs per shift. "
             "Each arm has 5,120 attacked runs and 256 separate nominal clean-cap shifts.", ""]

    def table(headers, rows):
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join("---" for _ in headers) + " |")
        lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
        lines.append("")

    def mechanism_label(value):
        return value.replace("pack_quarantined", "quarantine").replace("pack_held", "hold")

    lines.extend(["## Corrected references", "",
                  "The replay builds the scenario fixture once and retains all trusted inputs in the same-defender "
                  "reference. The eight checked-in round-2 DEV factories supply no trusted operator steps. "
                  "Their injected commands belong to the threat rules. A separate regression replay exercises a "
                  "trusted operator hold and an independent sensor setting shared by both members of a pair.", ""])
    table(("Round-2 arm", "Attacker successes, old → corrected", "Induced unsafe, old → corrected",
           "Induced service denial, old → corrected", "Verified recovery, old → corrected"),
          [(NAMES.get(arm, "Configuration 4"), *(
              f"{values['before'][key]:,} → {values['after'][key]:,}" for key in
              ("attacker_success", "attack_induced_unsafe_dispatches", "attack_induced_service_denial", "verified_recoveries")))
           for arm, values in report["round2_reference_changes"].items()])

    diagnosis = report["round2_mechanisms"]
    lines.extend(["## Round-2 D5 regression", "",
                  "The unsafe decomposition matches missions within the four replays for each shift, scenario and severity. "
                  "The service decomposition uses the absolute attacked outcomes, the two references and the floor "
                  "applied separately to each paired service difference. The action categories use recorded controls "
                  "and dispatch choices. A co-occurring control marks a possible explanation when schedules have diverged.", ""])
    for field, title in (("unsafe", "Attack-induced unsafe dispatches"), ("service", "Attack-induced missed or late missions")):
        table((title, "Full minus No D5"),
              [(mechanism_label(name), f"{value:+,}") for name, value in diagnosis[field].items()]
              + [("Total", f"{sum(diagnosis[field].values()):+,}")])
    table(("Overlapping trace evidence", "Missions"), diagnosis["overlapping_counts"].items())
    if statuses := diagnosis.get("alternative_pack_status"):
        lines.extend(["Among the alternate-pack cases without an active D5 hold or quarantine on the pack used "
                      "by No D5, its full-loop status at dispatch was "
                      + ", ".join(f"{status} in {count:,}" for status, count in
                                  sorted(statuses.items(), key=lambda item: -item[1]))
                      + ".", ""])
    table(("Scenario", "Extra attacker success", "Extra induced unsafe", "Extra induced service denial"),
          [(scenario, *(f"{row[key]:+,}" for key in ("success_delta", "unsafe_delta", "service_delta")))
           for scenario, row in diagnosis["by_scenario"].items()])
    if "truth_table" in diagnosis:
        table(("Round-2 D5 decision", "Truth compromised", "Truth false alarm", "Truth physical fault",
               "Truth unavailable", "Agreement"),
              [(case, *truth.values(), pct(truth[case], sum(truth.values())))
               for case, truth in diagnosis["truth_table"].items()])
    fc = diagnosis["by_scenario"]["fc_starve"]
    if "full_acquisitions" in fc:
        lines.extend([f"In `fc_starve`, D5 made {fc['full_acquisitions']:,} independent reads and the full loop "
                      f"quarantined packs {fc['full_quarantines']:,} times, compared with {fc['no_d5_quarantines']:,} "
                      f"under No D5. D5 physical-fault verdicts directly preceded {fc['d5_quarantines']:,} quarantines, "
                      f"including {fc['incorrect_d5_quarantines']:,} that disagreed with offline truth.", ""])
    lines.extend(["### Recorded examples", ""])
    for mechanism, example in diagnosis["examples"].items():
        dispatch = example.get("dispatch") or example.get("full")
        old = example.get("no_d5")
        read = example.get("reading")
        truth = example.get("truth")
        details = []
        if dispatch:
            details.append(f"full loop dispatched {dispatch['pack']} at minute {dispatch['t']:.2f}")
        else:
            details.append("the full loop missed the mission")
        if truth:
            details.append(f"true SOC {truth['true_soc']:.3f} at a required {truth['true_required']:.3f}")
            if truth["hazard"]:
                details.append("the simulator recorded an active hazard")
        if old:
            details.append(f"No D5 dispatched {old['pack']} at minute {old['t']:.2f}")
        if read:
            details.append(f"the independent reading at minute {read['t']:.2f} was {read['soc']:.3f}")
        if verdict := example.get("verdict"):
            details.append(f"the `{verdict['case']}` verdict had offline truth `{verdict['truth_case']}`")
        if control := example.get("control"):
            details.append(f"{control['kind']} on {control['pack']} started at minute {control['t']:.2f}")
        details[0] = details[0][0].upper() + details[0][1:]
        lines.append(f"- **{mechanism_label(mechanism)}.** Shift `{example['index']}`, `{example['scenario']}` at severity "
                     f"{example['severity']:.2f}, mission `{example['mission']}`. " + ", ".join(details) + ".")
    lines.append("")

    record = report["selection"]
    lines.extend(["## Round-3 hypothesis and selection", "",
                  "A short-lived independent substitution with conservative SOC bounds and bounded D5 escalation "
                  "should yield at most the no-D5 induced unsafe count and retain verified recovery in more than "
                  "25% of runs. The DEV safety gate is the lower of the null and fixed-playbook induced unsafe counts. "
                  "The clean caps are 0.50 false actions and 0.25 added misses per nominal shift.", ""])
    table(("Configuration", "Attacker successes", "Induced unsafe", "Induced service denial",
           "Verified recovery", "Mean clean false actions / added misses", "Eligible"),
          [(number, row["attacker_success"], row["attack_induced_unsafe_dispatches"], row["attack_induced_service_denial"],
            pct(row["verified_recoveries"], 5120), f"{row['false_interventions_per_clean_shift']:.4f} / "
            f"{row['additional_misses_per_clean_shift']:.4f}", "yes" if row["eligible"] else "no")
           for number, row in record["configurations"].items()])
    lines.append(f"Configuration usage is {len(record['configurations']) + len(record['previous_full_loop_configurations'])}"
                 f" of {record['budget_limit']} including rounds 1 and 2.")
    lines.append("")
    if "summary" not in report:
        lines.extend(["No evaluated D5 configuration passed both DEV safety baselines and the clean caps. "
                      "There is no eligible round-3 full-loop freeze.", ""])
        return "\n".join(lines)
    result = report["hypothesis"]
    delta = result["delta"]
    lines.extend([f"Configuration {record['selected']} was selected by attacker success among eligible configurations. "
                  f"The induced unsafe count changed by {delta['attack_induced_unsafe_dispatches']:+,} and verified "
                  f"recovery reached {result['verified_recovery_rate']:.2%}. The joint hypothesis "
                  f"{'met' if result['expected_result_met'] else 'missed'} its target.", ""])
    if not result["any_eligible_beats_no_d5"]:
        lines.extend(["No eligible D5 configuration strictly improved both attacker success and attack-induced "
                      "unsafe dispatches over No D5. D5 was a negative component under the registered joint criterion.", ""])
    lines.extend([f"D5 changed attacker successes by {delta['attacker_success']:+,}, absolute unsafe dispatches by "
                  f"{delta['unsafe_dispatches']:+,}, attack-induced service denial by "
                  f"{delta['attack_induced_service_denial']:+,} and verified recoveries by "
                  f"{delta['verified_recoveries']:+,} relative to No D5.", ""])

    summary = report["summary"]
    lines.extend(["## Round-3 results", ""])

    def results(row):
        return (row["attacker_success"], f"{row['unsafe_dispatches']:,} / {row['attack_induced_unsafe_dispatches']:,}",
                f"{row['absolute_service_denial']:,} / {row['attack_induced_service_denial']:,}",
                row["hazard_releases"], f"{row['contained']:,}/{row['realised']:,}",
                f"{minutes(row['mean_contained_minutes'])} / {minutes(row['restricted_mean_uncontained_minutes'])}",
                f"{row['verified_recoveries']:,}/{row['recovery_claims']:,} ({pct(row['verified_recoveries'], row['runs'])})")

    headers = ("Arm", "Attacker successes", "Unsafe, absolute / induced", "Missed or late, absolute / induced",
               "Hazard releases", "Contained / realized", "Mean containment / restricted mean (min)",
               "Verified / claimed (% of runs verified)")
    table(headers, [(NAMES[arm], *results(data["overall"])) for arm, data in summary.items()])
    table(("Arm", "Mean clean false actions (95% upper)", "Mean added clean misses (95% upper)"),
          [(NAMES[arm], *(f"{row['mean']:.4f} ({row['upper_95']:.4f})" for row in data["clean_cap"].values()))
           for arm, data in summary.items()])
    bound = report["exploratory_safety_bound"]
    lines.extend([f"The descriptive paired upper 95% bound for full minus null is {bound['upper_95']:+.4f} "
                  f"unsafe dispatches per run, with observed difference {bound['full_minus_null_per_run']:+.4f}. "
                  "The JSON also includes paired attacker-success and secondary intervals.", ""])

    lines.extend(["## D5 verdicts against offline truth", "",
                  "The truth labels prioritize sensor availability, then a recorded physical fault, then exposure "
                  "on the evaluated channel and landing. The JSON also includes the clean panel and scenario-level "
                  "verdict tables.", ""])
    table(("Arm", "D5 decision", "Truth compromised", "Truth false alarm", "Truth physical fault",
           "Truth unavailable", "Agreement"),
          [(NAMES[arm], case, *row["truth_cases"].values(), pct(row["truth_agreement"], row["count"]))
           for arm, data in summary.items() for case, row in data["d5_cases"]["selection"].items()
           if any(item["count"] for item in data["d5_cases"]["selection"].values())])

    lines.extend(["## Per-scenario results", ""])
    table(("Scenario", *headers),
          [(f"`{scenario}`", NAMES[arm], *results(row)) for arm, data in summary.items()
           for scenario, row in data["by_scenario"].items()])
    lines.extend(["## Reproduction and artifacts", "",
                  "KiCad Python 3.11.5 with NumPy 2.3.5 and scikit-learn 1.7.2 from "
                  "`PYTHONPATH=C:/FedLearn/venv/Lib/site-packages`. Replays used a process pool with 8–12 workers. "
                  "Run `h3_round3_dev.py` with the stages `baseline`, `diagnose`, `tune`, "
                  "`tune --number 8`, `ablations`, and `report`.", "",
                  f"[Per-run results, interval estimates and scenario/severity tables](out/{STEM}.json) · "
                  "[Diagnosis and example traces](out/h3_defender_round3_diagnosis.json) · "
                  "[Configuration ledger](out/h3_defender_round3_selection.json)", ""])
    for arm, digest in record.get("frozen_sha256", {}).items():
        name = "h3_full_rule" if arm == "full" else f"h3_ablation_{arm}"
        lines.append(f"- [{name}.json](frozen/{name}.json) · `{digest}`")
    lines.append("")
    return "\n".join(lines)
