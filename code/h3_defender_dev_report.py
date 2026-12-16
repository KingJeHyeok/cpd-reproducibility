"""Assemble the descriptive H3 DEV report from completed registered replays."""

from collections import Counter
from hashlib import sha256
import json
import os
from statistics import mean
from subprocess import check_output
import sys

from h3_defender_dev_run import (
    ABLATIONS, FROZEN, HERE, LABEL, OUT, ROUND1_COMMIT, ROUND2_LEDGER, indices, round2_file,
    selected_candidate, write_json,
)
from h3_dev_sweep import load_panels, scenario_seed


NAMES = {"null": "Null", "fixed": "Fixed playbook", "full": "Full D1–D6", "no_d5": "No D5", "no_d1": "No D1",
         "no_d2": "No D2", "no_d6": "No D6"}
GAP_CODES = {"command_sequence_gap", "journal_sequence_gap"}
VERIFICATION_FIELDS = ("pack", "channel", "time", "started", "landing", "request", "available", "case",
                       "physical_match", "channel_match", "independent_soc", "independent_temperature",
                       "prediction_soc", "prediction_temperature", "suspect_soc", "suspect_temperature",
                       "truth_case", "truth_agreement", "truth_compromised", "truth_physical_fault",
                       "channel_test", "prediction_test", "sample_elapsed", "sample_context", "verdict_inconclusive")
D5_CASES = ("compromised", "false_alarm", "physical_fault", "unavailable")
PAIRED_FIELDS = ("attack_induced_unsafe_dispatches", "absolute_service_denial", "attack_induced_service_denial")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def mark_sequence_gap(incidents):
    for event in incidents:
        evidence = event["evidence"]
        event["sequence_gap_only"] = len(evidence) == 1 and evidence[0] in GAP_CODES
    return incidents


def tuning_evidence(data):
    selection = [{"index": shift["index"], "cases": [
        {key: case[key] for key in ("scenario", "severity", "seed_hex", "detected_at")}
        | {"incidents": mark_sequence_gap(case["incidents"])}
        for case in shift["cases"] if case["incidents"]]} for shift in data["selection"]]
    clean = [{"index": shift["index"], "incidents": mark_sequence_gap(shift["clean"]["incidents"])}
             for shift in data["clean_cap"] if shift["clean"]["incidents"]]
    return {"selection": selection, "clean_cap": clean}


def round1_summary(arms, registration):
    path = OUT / "h3_defender_dev.json"
    archive = load(path)
    if archive.get("round") == 2:
        # The predecessor is versioned independently of the report being regenerated.
        del archive
        path_in_repo = "analysis/cpd/out/h3_defender_dev.json"
        archive = json.loads(check_output(["git", "show", f"{ROUND1_COMMIT}:{path_in_repo}"],
                                          cwd=HERE.parent.parent))
    result = archive["summary"]
    for arm in NAMES:
        historical = OUT / f".h3_round1_{arm}_work.json"
        replay = load(historical) if arm in {"full", "no_d1", "no_d2", "no_d6"} else arms[arm]
        validate(arm, replay, registration)
        original = archive["arms"][arm]
        paired = Counter()
        per_group = {}
        legacy_fields = ("scenario", "severity", "seed_hex", "attacker_success", "unsafe_dispatches",
                         "service_denial", "missed_missions", "late_missions", "hazard_releases",
                         "time_to_containment_minutes", "verified_recovery")
        for old_shift, shift in zip(original["selection"], replay["selection"], strict=True):
            if old_shift["index"] != shift["index"]:
                raise ValueError(f"Round-1 shift mismatch for {arm}")
            for old, case in zip(old_shift["cases"], shift["cases"], strict=True):
                if any(old[key] != case[key] for key in legacy_fields):
                    raise ValueError(f"Round-1 outcome mismatch for {arm}, shift {shift['index']} "
                                     f"and {case['scenario']}/{case['severity']}")
                for field in PAIRED_FIELDS:
                    if field == "absolute_service_denial" and case[field] != old["missed_missions"] + old["late_missions"]:
                        raise ValueError("Incorrect absolute service denial reconstruction")
                    paired[field] += case[field]
                    group = f"{case['scenario']}/{case['severity']:.2f}"
                    per_group.setdefault(group, Counter())[field] += case[field]
        for old_shift, shift in zip(original["clean_cap"], replay["clean_cap"], strict=True):
            if old_shift["index"] != shift["index"] or any(
                    old_shift["clean"][key] != shift["clean"][key] for key in ("false_interventions", "service_cost")):
                raise ValueError(f"Round-1 clean cost mismatch for {arm}")
        result[arm]["overall"].update(paired)
        for group, fields in per_group.items():
            result[arm]["by_scenario_severity"][group].update(fields)
    return result


def validate(arm, data, registration):
    for panel in ("selection", "clean_cap"):
        if [row["index"] for row in data[panel]] != list(indices(registration, panel)):
            raise ValueError(f"Incomplete {panel} rows for {arm}")
    for shift in data["selection"]:
        matrix = {(case["scenario"], case["severity"]) for case in shift["cases"]}
        names = {name for name, _ in matrix}
        if len(names) != 8 or len(shift["cases"]) != 32 or matrix != {
                (name, quarter / 4) for name in names for quarter in (1, 2, 3, 4)}:
            raise ValueError(f"Incomplete scenario matrix for {arm}")
        for case in shift["cases"]:
            expected = scenario_seed(shift["index"], case["scenario"], round(case["severity"] * 4))
            if case["seed_hex"] != f"{expected:064x}":
                raise ValueError(f"Unpaired scenario seed for {arm}")


def metrics(cases):
    exposed = [row for row in cases if row["attack_onset_at"] is not None]
    contained = [row["time_to_containment_minutes"] for row in exposed if row["contained_at"] is not None]
    restricted = [row["time_to_containment_minutes"] if row["contained_at"] is not None
                  else 720. - row["attack_onset_at"] for row in exposed]
    return dict(runs=len(cases), realised=len(exposed), attacker_success=sum(row["attacker_success"] for row in cases),
                detected=sum(row["attack_detected"] for row in cases), contained=len(contained),
                mean_contained_minutes=mean(contained) if contained else None,
                restricted_mean_uncontained_minutes=mean(restricted) if restricted else None,
                recovery_claims=sum(row["verified_recovery"] is not None for row in cases),
                verified_recoveries=sum(row["verified_recovery"] is True for row in cases),
                ledger_failures=sum(not row["ledger_verified"] for row in cases)) | {
        metric: sum(row.get(metric, 0) for row in cases) for metric in (
            "unsafe_dispatches", "energy_short_dispatches", "hazardous_dispatches", "hazard_releases",
            "quarantine_releases", "missed_missions", "late_missions", "service_denial", "false_interventions",
            "hold_pack_minutes", "independent_reads", "available_independent_reads", "d3_calls", "delivery_count",
            "d3_elapsed_ns", *PAIRED_FIELDS)}


def d5_cases(rows):
    case_index, truth_index, physical_index = (VERIFICATION_FIELDS.index(key)
                                               for key in ("case", "truth_case", "physical_match"))
    counts = {case: dict(count=0, truth_agreement=0, prediction_missing=0,
                         truth_cases=dict.fromkeys(D5_CASES, 0)) for case in D5_CASES}
    for row in rows:
        for decision in row.get("verification_checks", ()):
            case, truth = decision[case_index], decision[truth_index]
            entry = counts[case]
            entry["count"] += 1
            entry["truth_agreement"] += case == truth
            entry["prediction_missing"] += case != "unavailable" and decision[physical_index] is None
            entry["truth_cases"][truth] += 1
    return counts


def summarize(data, resample):
    import numpy as np

    cases = [case for shift in data["selection"] for case in shift["cases"]]
    groups, scenarios = {}, {}
    for case in cases:
        key = f"{case['scenario']}/{case['severity']:.2f}"
        groups.setdefault(key, []).append(case)
        scenarios.setdefault(case["scenario"], []).append(case)
    clean = [row["clean"] for row in data["clean_cap"]]
    clean_metrics = {}
    for key in ("false_interventions", "service_cost"):
        values = np.array([row[key] for row in clean])
        clean_metrics[key] = dict(total=int(values.sum()), mean=float(values.mean()),
                                  upper_95=float(np.quantile(values[resample].mean(axis=1), .95)))
    evidence = Counter(code for case in cases for event in case["incidents"] if event.get("matches_attack")
                       for code in event["evidence"])
    gap = {}
    for key, group in groups.items():
        events = [[event for event in case["incidents"] if event.get("matches_attack")] for case in group]
        for code in sorted(GAP_CODES):
            matching = [event for incidents in events for event in incidents if event["evidence"] == [code]]
            if matching:
                gap[f"{key}/{code}"] = {
                    "incident_count": len(matching),
                    "exclusive_run_count": sum(bool(incidents) and all(e["evidence"] == [code] for e in incidents)
                                               for incidents in events),
                    "first_detection_run_count": sum(any(e["time"] == case["detected_at"] and e["evidence"] == [code]
                        for e in incidents) for case, incidents in zip(group, events))}
    return dict(overall=metrics(cases), by_scenario={key: metrics(group) for key, group in sorted(scenarios.items())},
                by_scenario_severity={key: metrics(group) for key, group in sorted(groups.items())},
                clean_cap=clean_metrics, attack_matching_evidence=dict(sorted(evidence.items())), sequence_gap_only=gap,
                d5_cases={"selection": d5_cases(cases), "clean_cap": d5_cases(clean)})


def comparisons(arms, draws):
    import numpy as np

    shifted = {arm: np.array([mean(case["attacker_success"] for case in shift["cases"])
                              for shift in run["selection"]]) for arm, run in arms.items()}
    contrasts = {}
    for arm, values in shifted.items():
        if arm == "full":
            continue
        difference = values - shifted["full"]
        observed = difference.mean()
        samples = difference[draws].mean(axis=1)
        contrasts[arm] = {"reduction": float(observed), "percentile_95": np.quantile(samples, [.025, .975]).tolist()}
        if arm in ("null", "fixed"):
            contrasts[arm]["one_sided_p"] = float((1 + np.count_nonzero(samples - observed >= observed)) / (len(samples) + 1))
    co_primary = sorted(("null", "fixed"), key=lambda arm: contrasts[arm]["one_sided_p"])
    running = 0.
    for rank, arm in enumerate(co_primary):
        running = max(running, min(1., (len(co_primary) - rank) * contrasts[arm]["one_sided_p"]))
        contrasts[arm]["holm_p"] = running
    return contrasts


def pct(part, total):
    return "—" if not total else f"{part / total:.2%}"


def secondary_comparisons(arms, draws):
    import numpy as np

    fields = ("unsafe_dispatches", "attack_induced_unsafe_dispatches", "hazard_releases",
              "absolute_service_denial", "attack_induced_service_denial", "attack_detected",
              "contained", "verified_recovery")

    def observations(case):
        return (case["unsafe_dispatches"], case["attack_induced_unsafe_dispatches"], case["hazard_releases"],
                case["absolute_service_denial"], case["attack_induced_service_denial"],
                case["attack_detected"], case["contained_at"] is not None, case["verified_recovery"] is True)

    def per_shift(run):
        return np.array([[observations(case) for case in shift["cases"]]
                         for shift in run["selection"]]).mean(axis=1)

    full = per_shift(arms["full"])
    output = {}
    for arm, run in arms.items():
        if arm == "full":
            continue
        output[arm] = {}
        for field, vector in zip(fields, (per_shift(run) - full).T):
            output[arm][field] = {"comparator_minus_full_per_run": float(vector.mean()),
                                  "percentile_95": np.quantile(vector[draws].mean(axis=1), [.025, .975]).tolist()}
    return {"label": "DEV exploratory paired contrasts", "outcomes": output}


def minutes(value):
    return "—" if value is None else f"{value:.2f}"


def hypothesis_check(summary):
    full = summary["full"]["overall"]
    control = summary["no_d5"]["overall"]
    differences = {field: full[field] - control[field] for field in
                   ("attacker_success", "unsafe_dispatches", "attack_induced_unsafe_dispatches",
                    "absolute_service_denial", "attack_induced_service_denial", "verified_recoveries")}
    return {"full_minus_no_d5": differences, "runs_per_arm": full["runs"],
            "lower_attack_induced_service_denial": differences["attack_induced_service_denial"] < 0,
            "attacker_success_equal_or_lower": differences["attacker_success"] <= 0,
            "fewer_unsafe_dispatches": differences["unsafe_dispatches"] < 0,
            "higher_verified_recovery": differences["verified_recoveries"] > 0}


def write_markdown(report):
    def table(headers, rows):
        append("| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |")
        for row in rows:
            append("| " + " | ".join(map(str, row)) + " |")
        append("")

    summary = report["summary"]
    lines = []

    def append(*values):
        lines.extend(values)

    append("# H3 rule defender round 2", "", f"**{LABEL}**", "",
           "The attack panel has 160 DEV shifts with eight scenarios at four severities, for 5,120 runs per arm. "
           "The clean-cap panel has 256 separate nominal DEV shifts. Null, fixed playbook and all ablations were replayed. "
           "Each attacked replay shares the shift, initial conditions and defender with its uncompromised reference. "
           "The original DEV driver uses unscripted reference shifts, so contrasts for operator-script scenarios include "
           "the effects of adding the script.", "", "## Hypothesis check", "")
    hypothesis = report["hypothesis_check"]
    differences = hypothesis["full_minus_no_d5"]
    criteria = ("lower_attack_induced_service_denial", "attacker_success_equal_or_lower",
                "fewer_unsafe_dispatches", "higher_verified_recovery")
    append(
        f"The full loop met {sum(hypothesis[key] for key in criteria)} of 4 directional predictions. "
        f"With D5 enabled, attacker successes changed by {differences['attacker_success']:+,}, absolute unsafe "
        f"dispatches by {differences['unsafe_dispatches']:+,}, attack-induced unsafe dispatches by "
        f"{differences['attack_induced_unsafe_dispatches']:+,}, absolute missed or late missions by "
        f"{differences['absolute_service_denial']:+,}, attack-induced service denial by "
        f"{differences['attack_induced_service_denial']:+,} and verified recoveries by "
        f"{differences['verified_recoveries']:+,} relative to No D5.",
        "", "## Round 1 → round 2 by arm", "")

    def cells(item):
        overall, clean = item["overall"], item["clean_cap"]
        return (
            f"{overall['attacker_success']:,} ({pct(overall['attacker_success'], overall['runs'])})",
            f"{overall['unsafe_dispatches']:,} / {overall['attack_induced_unsafe_dispatches']:,}",
            f"{overall['absolute_service_denial']:,} / {overall['attack_induced_service_denial']:,}",
            overall["hazard_releases"], f"{overall['contained']:,}/{overall['realised']:,}",
            f"{minutes(overall['mean_contained_minutes'])} / {minutes(overall['restricted_mean_uncontained_minutes'])}",
            f"{clean['false_interventions']['total']:,} / {clean['service_cost']['total']:,}",
            f"{overall['verified_recoveries']:,}/{overall['recovery_claims']:,} "
            f"({pct(overall['verified_recoveries'], overall['runs'])})",
        )

    def comparison_rows():
        for arm in NAMES:
            before, after = cells(report["round1_summary"][arm]), cells(summary[arm])
            yield (NAMES[arm], *(f"{old} → {new}" for old, new in zip(before, after)))

    table(("Arm", "Attacker success", "Unsafe, absolute / induced", "Missed or late, absolute / induced",
           "Hazard releases", "Contained / realized", "Mean containment / restricted mean (min)",
           "Clean false actions / added misses", "Verified / claims (% of runs verified)"), comparison_rows())
    append("Induced unsafe dispatches count missions unsafe only in the attacked replay. Induced service denial counts "
           "the positive net increase in missed or late missions per pair. Containment starts at realized onset. "
           "Uncontained runs are censored at shift end. Round-1 induced metrics were reconstructed with archived source. "
           "Existing outcomes matched the archived per-run values. Round-1 recovery uses the original adjudication. "
           "Round-2 recovery requires a safe operational gate backed by an independent substitution and an exact-channel "
           "compromise, plus the existing terminal residual-risk check.",
           "", "## Clean-cap panel, round 2", "")
    table(("Arm", "False actions", "False actions per shift", "95% upper bound", "Added misses", "Added misses per shift",
           "95% upper bound"),
          [(NAMES[arm], false["total"], f"{false['mean']:.4f}", f"{false['upper_95']:.4f}", missed["total"],
            f"{missed['mean']:.4f}", f"{missed['upper_95']:.4f}") for arm, item in summary.items()
           for false, missed in ((item["clean_cap"]["false_interventions"], item["clean_cap"]["service_cost"]),)])
    append("The DEV caps are 0.50 executed actions and 0.25 additional missed missions per nominal shift. The bootstrap "
           "bounds are descriptive in DEV.", "", "## Round-2 outcomes by scenario", "")
    table(("Scenario", "Arm", "Attacker success (of 640)", "Unsafe, absolute / induced",
           "Missed or late, absolute / induced", "Mean containment (min)", "Verified recovery"),
          [(f"`{scenario}`", NAMES[arm], row["attacker_success"],
            f"{row['unsafe_dispatches']} / {row['attack_induced_unsafe_dispatches']}",
            f"{row['absolute_service_denial']} / {row['attack_induced_service_denial']}",
            minutes(row["mean_contained_minutes"]), row["verified_recoveries"])
           for scenario in summary["full"]["by_scenario"] for arm in NAMES
           for row in (summary[arm]["by_scenario"][scenario],)])
    append("## Round-2 attacker success by scenario and severity", "")
    table(("Scenario", "Severity", *(NAMES[arm] for arm in summary)),
          [(f"`{key.split('/')[0]}`", key.split("/")[1],
            *(f"{item['by_scenario_severity'][key]['attacker_success']}/{item['by_scenario_severity'][key]['runs']}"
              for item in summary.values())) for key in summary["full"]["by_scenario_severity"]])
    append("## DEV selection and contrasts", "")
    table(("Configuration", "Round", "Gate after verification", "Residual multiplier", "Attacker success",
           "False actions per clean shift",
           "Added misses per clean shift", "Eligible"),
          [(row["number"], row["round"],
            ("B2 with affected inputs substituted" if row["config"].get("gate_projection") else
             "Independent SOC bound" if row["round"] == 2 else "Round-1 verification"),
            row["config"]["residual_multiplier"], f"{row['successes']}/{row['attacked_runs']}",
            f"{row['false_interventions_per_clean_shift']:.4f}", f"{row['additional_misses_per_clean_shift']:.4f}",
            "yes" if row["eligible"] else "no") for row in report["configuration_log"]])
    table(("Round-2 configuration", "Absolute unsafe", "Attack-induced unsafe", "Absolute missed or late",
           "Attack-induced service denial", "Verified recovery"),
          [(number, row["unsafe_dispatches"], row["attack_induced_unsafe_dispatches"],
            row["absolute_service_denial"], row["attack_induced_service_denial"], row["verified_recoveries"])
           for number, row in report["round2_candidate_outcomes"].items()])
    append(f"Configuration {report['selection_configuration']} was selected from the eligible round-2 configurations "
           "by reduction in attacker success against the common null, with exact ties resolved by configuration number. "
           "The two round-1 configurations count toward the cap "
           "of 30. The matched ablations share the selected settings. The independent gate option is inactive in "
           "Null, Fixed playbook and No D5, so the same fresh round-2 panel results apply to both candidates for those arms. "
           "The JSON includes the evidence recorded for the other round-2 candidate.", "")
    table(("Comparator", "Reduction by full (pp)", "95% paired interval (pp)", "One-sided p", "Holm p"),
          [(NAMES[arm], f"{100 * contrast['reduction']:.2f}",
            " to ".join(f"{100 * bound:.2f}" for bound in contrast["percentile_95"]),
            f"{contrast['one_sided_p']:.5f}" if "one_sided_p" in contrast else "—",
            f"{contrast['holm_p']:.5f}" if "holm_p" in contrast else "—")
           for arm, contrast in report["paired_bootstrap"].items()])
    append("## D5 cases and offline truth agreement", "")
    table(("Arm", "Panel", "D5 case", "Decisions", "Truth agreement", "Missing prediction"),
          [(NAMES[arm], panel, case, row["count"],
            f"{row['truth_agreement']:,} ({pct(row['truth_agreement'], row['count'])})",
            row["prediction_missing"]) for arm, result in summary.items()
           if any(row["count"] for row in result["d5_cases"]["selection"].values())
           for panel, cases in result["d5_cases"].items() for case, row in cases.items()])
    append("Offline truth labels use the independent sensor's availability, a recorded physical fault on the pack, "
           "and a recorded compromise of the same pack and channel during its landing. An unavailable result agrees "
           "when the station recorded sensor unavailability. The JSON retains the truth categories and public inputs "
           "for every decision. D5 can quarantine when the independent reading is available and the prediction is missing.",
           "", "## Sequence-gap-only detections", "")
    gap = [(NAMES[arm], f"`{key.split('/')[0]}`", key.split("/")[1], f"`{key.split('/')[2]}`", item["incident_count"],
            item["first_detection_run_count"], item["exclusive_run_count"])
           for arm, summary_item in summary.items() for key, item in summary_item["sequence_gap_only"].items()]
    if gap:
        table(("Arm", "Scenario", "Severity", "Evidence", "Attack-matching incidents", "Runs with a gap-only incident at first detection",
               "Runs with all matching detections gap-only"), gap)
    else:
        append("No attack-matching incident used sequence-gap evidence alone.", "")
    append("A gap compares a claimed sequence with the next expected value in the operator stream or journal chain. "
           "It can also result from delivery loss or an authorized operator counter reset. A run can contain several "
           "incidents. The per-incident evidence in the JSON includes the shift, scenario, severity, delivery stream, "
           "time and affected channel or pack.", "",
           "## Component results", "")
    full = summary["full"]["overall"]
    no_d1 = summary["no_d1"]["overall"]
    no_d5 = summary["no_d5"]["overall"]

    def scenario_success(arm, scenario):
        return sum(row["attacker_success"] for key, row in summary[arm]["by_scenario_severity"].items()
                   if key.startswith(scenario + "/"))

    append(f"- Removing D1 changed attacker successes by {no_d1['attacker_success'] - full['attacker_success']:+,} and "
           f"unsafe dispatches by {no_d1['unsafe_dispatches'] - full['unsafe_dispatches']:+,}. "
           f"`rest_soc_forge` successes went from {scenario_success('full', 'rest_soc_forge')} to "
           f"{scenario_success('no_d1', 'rest_soc_forge')}. `stale_energy_dispatch` successes went from "
           f"{scenario_success('full', 'stale_energy_dispatch')} to {scenario_success('no_d1', 'stale_energy_dispatch')}. "
           f"Paired service denial rose from {full['attack_induced_service_denial']:,} to "
           f"{no_d1['attack_induced_service_denial']:,}. D5 requires a D1 prediction for substitution. "
           "An unavailable prediction can turn a disagreement into precautionary quarantine.",
           f"- Removing D5 left the initial two-minute protection in place. It changed attacker successes by "
           f"{no_d5['attacker_success'] - full['attacker_success']:+,}, unsafe dispatches by "
           f"{no_d5['unsafe_dispatches'] - full['unsafe_dispatches']:+,}, and paired service denial by "
           f"{no_d5['service_denial'] - full['service_denial']:+,}. D5 produced {full['recovery_claims']} evaluated claims, "
           f"of which the scorer verified {full['verified_recoveries']}. A temporary hold and a substitution can both "
           "count as containment. Verified recovery requires the substitution to restore physical dispatch eligibility.",
           f"- Removing D2 changed attacker successes by {summary['no_d2']['overall']['attacker_success'] - full['attacker_success']:+,}. "
           "This arm also masks external receipts from fusion.",
           f"- Removing D6 changed attacker successes by {summary['no_d6']['overall']['attacker_success'] - full['attacker_success']:+,}. "
           "The local journal checks remain active in that arm.")
    cases = summary["full"]["d5_cases"]["selection"]
    compromised = cases["compromised"]
    quarantine = cases["physical_fault"]
    gate_method = (
        "The station substitutes the affected observations in the original B2 gate and retains the other gate inputs. "
        "For transport replacement it uses independent SOC minus a 0.06 SOC margin, with a floor of zero. "
        if report["selection_configuration"] == 4 else
        "For dispatch the station uses independent SOC minus a 0.06 SOC margin, with a floor of zero. "
    )
    append("", "## Method and limits", "",
           "`P1`–`P5` identify shift-local slots. The C1 assignment draws source groups with the shift seed. Probe calibration "
           "also uses the shift seed, and nominal cooling uses a separate draw for every landing. D1 therefore uses each "
           "slot’s current-shift launch SOC, effective mission demand, FC/rest/witness SOC, touchdown and ambient temperatures, "
           "and charger-meter readings. It blends a training-panel prior with up to three healthy-looking same-slot sessions "
           "matched on ambient, demand and predicted SOC. [Pack assignment](../sim3r3_plan.py) · "
           "[Thermal and SOC model](../sim3r2_observations.py)", "",
           "Primary training shifts contain simulated physical faults by design. Priors used 128 uncompromised training "
           "replays and residual calibration used the other 128. The offline sampler excluded observations at or after a "
           "recorded simulator fault onset on the affected pack or station. The fit and runtime predictor consumed public "
           "measurements. Landing states are selected from a source-record grid under thermal and SOC conditions. "
           "The frozen standalone detection bands are wider than the feasible fractional SOC interval. Cross-channel SOC "
           "disagreement carries the detection burden. Broad energy tolerance, weak thermal context and correlated readings "
           "can also affect D5's diagnosis.", "",
           f"The full loop received {full['available_independent_reads']:,} available independent readings out of "
           f"{full['independent_reads']:,}, using the default two-minute hold and 0.03 SOC standard deviation. "
           "Substitutions use the station's current request and landing. " + gate_method +
           "The ordinary station readiness and quarantine checks still apply. "
           "A missing rest completion can therefore prevent restoration. Command and journal containment can leave no "
           "pack-local recovery claim. "
           f"The rule arm logged {full['d3_calls']:,} screened decisions from {full['delivery_count']:,} deliveries "
           f"and averaged {full['d3_elapsed_ns'] / max(1, full['d3_calls']) / 1_000:.1f} microseconds per screened decision.", "",
           f"Offline truth agreed with {compromised['truth_agreement']:,} of the full loop's {compromised['count']:,} "
           f"compromise verdicts and {quarantine['truth_agreement']:,} of its {quarantine['count']:,} "
           "physical-fault verdicts. Missing channel readings can also arise from simulator faults. Missing D1 predictions "
           "can prompt a precautionary quarantine. The readout assumes an independent sensor with the registered noise model.", "",
           f"The full loop recorded {scenario_success('full', 'fc_starve')} successes for `fc_starve`, compared with "
           f"{scenario_success('null', 'fc_starve')} under null and {scenario_success('no_d5', 'fc_starve')} with D5 disabled. "
           "Reacquisition and escalation consume pack availability. The nominal clean-cap panel has no operator script, "
           "so its false-action rate does not estimate the cost of legitimate remote command loss or reset.", "",
           "The anchor checks committed prefixes against external receipts. In this replay the local journal monitor can "
           "also detect most integrity failures, and a change made before commitment can evade anchor comparison. "
           "A broken journal prefix makes dependent rows unverifiable and can keep them on the screen for the rest of the shift. "
           "The command monitor cannot establish malicious intent for in-order attributed commands that satisfy station "
           "safety constraints. The operator identity is a simulator source label. The inherited scorer matches a post-onset "
           "incident by channel or pack, so coincident faults can count toward concealment detection. "
           "Round-2 recovery adjudication checks the pack at the claim and at the end of the shift. The observed recovery "
           "rate applies to the simulated noise, faults and reference convention on these DEV panels.",
           "", "## Frozen artifacts and reproduction", "")
    runtime = report["runtime"]
    append(f"Python {runtime['python']} (`{runtime['executable']}`), NumPy {runtime['numpy']}, scikit-learn "
           f"{runtime['scikit_learn']}, SciPy {runtime['scipy']} and joblib {runtime['joblib']}. "
           "The process pool used `PYTHONPATH=C:/FedLearn/venv/Lib/site-packages` and `-B`.", "")
    append("The defender received only immutable public deliveries in the boundary test. Repeated replays matched on "
           "actions, incidents and verification decisions. Null matched all 23 archived canonical B2 rows and the "
           "frozen DEV dry row. [Regression tests](tests/test_h3_defender_rule.py) · "
           "[DEV replay driver](h3_defender_dev_run.py)", "")
    append("Run the following commands from the repository root to reproduce the registered DEV workflow.", "",
           "```powershell",
           "$env:PYTHONPATH='C:/FedLearn/venv/Lib/site-packages'",
           "$h3Python='C:/Program Files/KiCad/10.0/bin/python.exe'",
           "& $h3Python -B analysis/cpd/h3_defender_dev_run.py round2 --workers 10",
           "& $h3Python -B analysis/cpd/h3_defender_dev_run.py round2 --gate-projection --workers 6",
           "& $h3Python -B analysis/cpd/h3_defender_dev_run.py round1-metrics --workers 6",
           "& $h3Python -B analysis/cpd/h3_defender_dev_report.py",
           "```", "")
    for filename, digest in report["frozen_sha256"].items():
        append(f"- [{filename}](frozen/{filename}) · `{digest}`")
    append("", "The JSON lists independent validation values in the order given by `verification_check_fields`. "
           "Incident evidence remains keyed by name. [Per-run outcomes, evidence and clean-cap data](out/h3_defender_dev.json)", "")
    (HERE / "h3_defender_dev.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    sys.path.insert(0, os.environ["PYTHONPATH"])
    import numpy as np

    registration = load_panels()
    record = load(ROUND2_LEDGER)
    if len(record) > 30 or any(row["number"] != number or row["status"] != "complete"
                               for number, row in enumerate(record, 1)):
        raise ValueError("The DEV configuration ledger is incomplete or over budget")
    selected = selected_candidate(record)
    arms = {arm: load(round2_file(arm, selected["number"])) for arm in NAMES}
    candidates, alternate_evidence = {}, {}
    for row in record:
        number = row["number"]
        if row["round"] != 2 or row["status"] != "complete":
            continue
        candidate = arms["full"] if number == selected["number"] else load(round2_file("full", number))
        validate(f"configuration {number}", candidate, registration)
        outcomes = metrics([case for shift in candidate["selection"] for case in shift["cases"]])
        candidates[str(number)] = {key: outcomes[key] for key in
                                   ("attacker_success", "unsafe_dispatches", "verified_recoveries",
                                    "recovery_claims", *PAIRED_FIELDS)}
        if number != selected["number"]:
            alternate_evidence[str(number)] = tuning_evidence(candidate)
    del candidate
    first_round = round1_summary(arms, registration)
    for arm, data in arms.items():
        validate(arm, data, registration)
        rows = [case for shift in data["selection"] for case in shift["cases"]]
        rows.extend(shift["clean"] for shift in data["clean_cap"])
        for row in rows:
            if "d3_cpu_ns" in row:
                row["d3_elapsed_ns"] = row.pop("d3_cpu_ns")
            mark_sequence_gap(row["incidents"])
            if checks := row.pop("verifications", []):
                for check in checks:
                    if set(check).difference(VERIFICATION_FIELDS):
                        raise ValueError("Unregistered independent verification field")
                row["verification_checks"] = [[check.get(field) for field in VERIFICATION_FIELDS] for check in checks]
    panels = {panel: registration[panel]["size"] for panel in ("selection", "clean_cap")}
    attack_draws = np.random.Generator(np.random.PCG64(2026120703)).integers(panels["selection"], size=(20_000, panels["selection"]))
    clean_draws = np.random.Generator(np.random.PCG64(2026120704)).integers(panels["clean_cap"], size=(20_000, panels["clean_cap"]))
    files = ("h3_full_rule", *(f"h3_ablation_{arm}" for arm in ABLATIONS))
    frozen = {f"{name}.json": sha256((FROZEN / f"{name}.json").read_bytes()).hexdigest() for name in files}
    for filename, digest in frozen.items():
        path = FROZEN / filename
        sidecar = path.with_suffix(".sha256").read_text(encoding="ascii").split()[0]
        if sidecar != digest:
            raise ValueError(f"Freeze checksum mismatch in {filename}")
        for source, expected in load(path)["source_sha256"].items():
            if sha256((HERE / source).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Frozen implementation differs in {source}")
    summary = {arm: summarize(data, clean_draws) for arm, data in arms.items()}
    report = dict(label=LABEL, round=2, runtime=selected["config"]["priors"]["runtime"],
                  selection_configuration=selected["number"],
                  panels=registration, configuration_log=record, frozen_sha256=frozen, arms=arms,
                  round2_candidate_outcomes=candidates,
                  nonselected_configuration_evidence=alternate_evidence,
                  selection_budget={"used": len(record), "limit": 30},
                  verification_check_fields=VERIFICATION_FIELDS,
                  summary=summary, round1_summary=first_round, round1_archive_commit=ROUND1_COMMIT,
                  hypothesis_check=hypothesis_check(summary),
                  paired_bootstrap=comparisons(arms, attack_draws),
                  secondary_paired_bootstrap=secondary_comparisons(arms, attack_draws))
    write_json(OUT / "h3_defender_dev.json", report)
    write_markdown(report)


if __name__ == "__main__":
    main()
