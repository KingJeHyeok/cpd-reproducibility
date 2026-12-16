"""Report the round-4 DEV selection, matched arms and verdict agreement."""

from collections import Counter
from hashlib import sha256

from h3_defender_dev_report import (
    D5_CASES, NAMES, VERIFICATION_FIELDS, comparisons, d5_cases, load, minutes, secondary_comparisons, summarize,
)
from h3_defender_dev_run import ABLATIONS, FROZEN, HERE, LABEL, OUT, write_json
from h3_round3_dev import attack_totals, select
from h3_round3_report import PAIR_FIELDS, bootstrap_safety, cases, prepare
from h3_round4_dev import CALIBRATION, LEDGER, NUMBERS, result_path


STEM = "h3_defender_round4_dev"


def check_freeze(record):
    config = record["configurations"][str(record["selected"])]["config"]
    for arm, digest in record["frozen_sha256"].items():
        name = "h3_full_rule" if arm == "full" else f"h3_ablation_{arm}"
        path = FROZEN / f"{name}.json"
        manifest = load(path)
        if (sha256(path.read_bytes()).hexdigest() != digest or
                path.with_suffix(".sha256").read_text(encoding="ascii").split()[0] != digest):
            raise ValueError(f"Freeze checksum mismatch for {arm}")
        if any(manifest[key] != value for key, value in config.items()):
            raise ValueError(f"Freeze parameters differ from selection for {arm}")
        expected = {component: component != ABLATIONS.get(arm) for component in ("d1", "d2", "d5", "d6")}
        if manifest["components"] != expected:
            raise ValueError(f"Freeze component mask mismatch for {arm}")
        for source, checksum in manifest["source_sha256"].items():
            if sha256((HERE / source).read_bytes()).hexdigest() != checksum:
                raise ValueError(f"Freeze source mismatch for {source}")


def diagnostics(rows):
    columns = {name: VERIFICATION_FIELDS.index(name) for name in (
        "case", "channel_test", "prediction_test", "verdict_inconclusive")}
    totals = Counter()
    for row in rows:
        for decision in row.get("verification_checks", ()):
            if decision[columns["case"]] == "unavailable":
                continue
            totals["available"] += 1
            for name in ("channel_test", "prediction_test"):
                test = decision[columns[name]]
                if test and test["match"] is not None:
                    totals[f"{name}_supported"] += 1
                if test and test["match"] is False:
                    totals[f"{name}_extreme"] += 1
            totals["inconclusive"] += bool(decision[columns["verdict_inconclusive"]])
    return dict(totals)


def agreement(table):
    compromise = table["compromised"]
    all_counts = sum(row["count"] for row in table.values())
    compromised_truth = sum(row["truth_cases"]["compromised"] for row in table.values())
    return dict(compromise_agreements=compromise["truth_agreement"], compromise_verdicts=compromise["count"],
                compromise_precision=compromise["truth_agreement"] / compromise["count"] if compromise["count"] else None,
                compromised_truth=compromised_truth,
                compromise_recall=compromise["truth_agreement"] / compromised_truth if compromised_truth else None,
                all_agreements=sum(row["truth_agreement"] for row in table.values()), all_verdicts=all_counts)


def hypothesis(result, round3):
    full, control = (result["summary"][arm]["overall"] for arm in ("full", "no_d5"))
    delta = {key: full[key] - control[key] for key in (*PAIR_FIELDS, "hazard_releases")}
    recovered = full["verified_recoveries"] / full["runs"]
    before = agreement(result["truth_table"]["round3"])
    after = agreement(result["truth_table"]["round4"])
    precision_change = None if after["compromise_precision"] is None else (
        after["compromise_precision"] - before["compromise_precision"])
    return dict(full_minus_no_d5=delta, unsafe_at_most_no_d5=delta["attack_induced_unsafe_dispatches"] <= 0,
                attacker_success_at_most_round3=full["attacker_success"] <= round3["attacker_success"],
                attacker_success_change_round3=full["attacker_success"] - round3["attacker_success"],
                verified_recovery_rate=recovered, recovery_at_least_quarter=recovered >= .25,
                any_eligible_beats_no_d5=any(row["eligible"] and row["beats_no_d5"]
                                             for row in result["selection"]["configurations"].values()),
                selected_beats_no_d5=delta["attacker_success"] < 0 and delta["attack_induced_unsafe_dispatches"] < 0,
                compromise_precision_change=precision_change, agreement_before=before, agreement_after=after)


def report(registration):
    import numpy as np

    record = load(LEDGER)
    number = select(record)
    if number != record.get("selected"):
        raise ValueError("Finish the registered round-4 selection before reporting")
    prior = load(OUT / "h3_defender_round3_dev.json")["summary"]["full"]
    result = dict(label=LABEL, round=4, panels=registration, selection=record, calibration=load(CALIBRATION),
                  verification_check_fields=VERIFICATION_FIELDS, round3_full=prior["overall"],
                  truth_table={"round3": prior["d5_cases"]["selection"]}, candidate_verdicts={})
    for candidate_number in NUMBERS:
        candidate_run = prepare(load(result_path(f"candidate_{candidate_number}")), registration, "full")
        truth_table = d5_cases(cases(candidate_run))
        result["candidate_verdicts"][str(candidate_number)] = dict(
            truth_table=truth_table, agreement=agreement(truth_table), diagnostics=diagnostics(cases(candidate_run)))
    if number is not None:
        check_freeze(record)
        no_d5 = "selected_no_d5" if number != NUMBERS[0] else "no_d5"
        arms = {arm: prepare(load(result_path(no_d5 if arm == "no_d5" else arm)), registration, arm) for arm in NAMES}
        candidate = record["configurations"][str(number)]
        if any(total != candidate[key] for key, total in attack_totals(arms["full"]).items()):
            raise ValueError("Frozen full-arm outcomes differ from configuration selection")
        if attack_totals(arms["no_d5"]) != record["baselines"]["no_d5"]:
            raise ValueError("Matched no-D5 baseline outcomes changed after selection")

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
            summary[arm]["d5_diagnostics"] = diagnostics(cases(run))
        result["truth_table"]["round4"] = summary["full"]["d5_cases"]["selection"]
        if result["truth_table"]["round4"] != result["candidate_verdicts"][str(number)]["truth_table"]:
            raise ValueError("Frozen full-arm verdicts differ from the selection run")
        result.update(arms=arms, summary=summary, paired_bootstrap=comparisons(arms, attack),
                      exploratory_secondary_bootstrap=secondary_comparisons(arms, attack),
                      exploratory_safety_bound=bootstrap_safety(arms, attack))
        result["hypothesis"] = hypothesis(result, prior["overall"])
    write_json(OUT / f"{STEM}.json", result)
    (HERE / f"{STEM}.md").write_text(markdown(result), encoding="utf-8")


def markdown(result):
    lines = ["# H3 defender round 4", "", f"**{LABEL}**", "",
             "Each arm replayed 160 selection shifts at eight scenarios and four severities, for 5,120 attacked "
             "runs with same-defender references. The nominal clean-cap panel had 256 shifts.", ""]

    def table(headers, rows):
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join("---" for _ in headers) + " |")
        lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
        lines.append("")

    record, calibration = result["selection"], result["calibration"]
    samples, cells = calibration["independent_reads"], calibration["cells"]
    runtime = calibration["runtime"]
    supported = sum(cell["cutoff"] is not None for cell in cells.values())
    lines.extend(["## Training and selection", "",
                  f"The 1% nominal two-sided cutoffs used {samples['eligible']:,} independent reads from 256 attack-free training shifts. "
                  f"The offline fit excluded {samples.get('physical_fault', 0):,} reads with recorded physical faults "
                  f"and {samples.get('unavailable', 0):,} with an unavailable independent measurement. "
                  f"{supported} of {len(cells)} observed conditional or pooled cells supported a cutoff. "
                  "The sampled stable-phase reads were ready, so resting tests use the same-age pooled phase when available. "
                  "Half the clean training shifts used a bounded hold to collect later measurements. "
                  "Elapsed time uses the FC timestamp or the station-visible telemetry delivery time. "
                  "Reads cluster within shifts, and a 1% cutoff is a nominal rate under the clean null.", "",
                  f"The safety gate was {min(record['baselines'][arm]['attack_induced_unsafe_dispatches'] for arm in ('null', 'fixed'))} "
                  "induced unsafe dispatches. The clean means were capped at 0.50 false actions and 0.25 added misses per shift. "
                  f"The completed configurations used {len(record['previous_full_loop_configurations']) + len(record['configurations'])} "
                  "of 30 cumulative slots, including two in round 4.", ""])
    def format_agreement(row):
        rate = row["compromise_precision"]
        return f"{rate:.2%}" if rate is not None else "—"

    def truth_table_rows(tables):
        return [(panel, verdict, *(f"{row['truth_cases'][truth]:,}" for truth in D5_CASES),
                 f"{row['truth_agreement'] / row['count']:.2%}" if row["count"] else "—")
                for panel, truth_table in tables.items() for verdict, row in truth_table.items()]

    table(("Configuration", "Attacker successes", "Induced unsafe", "Induced service denial", "Verified recovery",
           "Compromise agreement",
           "Clean false actions / added misses", "Eligible", "Strictly beats No D5 on both"),
          [(number, row["attacker_success"], row["attack_induced_unsafe_dispatches"], row["attack_induced_service_denial"],
            f"{row['verified_recoveries'] / 5120:.2%}",
            format_agreement(result["candidate_verdicts"][number]["agreement"]),
            f"{row['false_interventions_per_clean_shift']:.4f} / {row['additional_misses_per_clean_shift']:.4f}",
            "yes" if row["eligible"] else "no", "yes" if row["beats_no_d5"] else "no")
           for number, row in record["configurations"].items()])
    number = record["selected"]
    if number is None:
        lines.extend(["No round-4 calibrated configuration met the registered DEV gates.", "", "## Four-case truth tables", ""])
        tables = {"Round 3": result["truth_table"]["round3"]} | {
            f"Configuration {number}": candidate["truth_table"] for number, candidate in result["candidate_verdicts"].items()}
        table(("Panel", "Verdict", "Truth compromised", "Truth false alarm", "Truth physical fault", "Truth unavailable",
               "Agreement"), truth_table_rows(tables))
        return "\n".join(lines)

    check = result["hypothesis"]
    before, after = check["agreement_before"], check["agreement_after"]
    delta = check["full_minus_no_d5"]
    full = result["summary"]["full"]["overall"]
    control = result["summary"]["no_d5"]["overall"]
    component = ("The selected configuration strictly improved both registered endpoints over No D5."
                 if check["selected_beats_no_d5"] else "D5 failed the registered joint criterion against No D5.")
    if check["any_eligible_beats_no_d5"] and not check["selected_beats_no_d5"]:
        component += " A different eligible configuration improved both endpoints."
    lines.extend([f"Configuration {number} was frozen under the registered attacker-success selection rule. {component}", "",
                  "## Hypothesis check", ""])

    change = check["compromise_precision_change"]
    change_text = "" if change is None else f" ({100 * change:+.2f} percentage points)"
    checks = (
        ("Compromise-verdict agreement", f"{before['compromise_agreements']:,}/{before['compromise_verdicts']:,} "
         f"({format_agreement(before)}) → {after['compromise_agreements']:,}/{after['compromise_verdicts']:,} "
         f"({format_agreement(after)}){change_text}", "rose" if change is not None and change > 0 else "missed"),
        ("Induced unsafe dispatches at most No D5", f"{full['attack_induced_unsafe_dispatches']:,} vs "
         f"{control['attack_induced_unsafe_dispatches']:,}", "met" if check["unsafe_at_most_no_d5"] else "missed"),
        ("Attacker successes at most round 3", f"{full['attacker_success']:,} vs {result['round3_full']['attacker_success']:,}",
         "met" if check["attacker_success_at_most_round3"] else "missed"),
        ("Verified recovery at least 25%", f"{check['verified_recovery_rate']:.2%}",
         "met" if check["recovery_at_least_quarter"] else "missed"),
    )
    table(("Expectation", "Observed", "Check"), checks)
    lines.extend([f"Relative to No D5, the full loop changed attacker successes by {delta['attacker_success']:+,}, "
                  f"absolute unsafe dispatches by {delta['unsafe_dispatches']:+,}, "
                  f"induced unsafe dispatches by {delta['attack_induced_unsafe_dispatches']:+,}, "
                  f"induced missed or late missions by {delta['attack_induced_service_denial']:+,}, "
                  f"and verified recoveries by {delta['verified_recoveries']:+,}.", "", "## Round-4 results", ""])
    table(("Arm", "Attacker successes", "Unsafe, absolute / induced", "Missed or late, absolute / induced",
           "Hazard releases", "Contained / realized", "Mean / restricted containment (min)",
           "Verified / claimed (% of runs verified)", "Clean false actions / added misses"),
          [arm_row(arm, summary) for arm, summary in result["summary"].items()])
    lines.extend(["## Four-case truth tables", "",
                  "Offline truth applies the existing priority of sensor availability, physical fault and channel exposure. "
                  "Each row's agreement is the share of verdicts in that row that match its truth label.", ""])
    table(("Round", "Verdict", "Truth compromised", "Truth false alarm", "Truth physical fault", "Truth unavailable", "Agreement"),
          truth_table_rows({name[-1]: truth_table for name, truth_table in result["truth_table"].items()}))
    audit = result["summary"]["full"]["d5_diagnostics"]
    safe = result["exploratory_safety_bound"]
    lines.extend([f"Across all four verdicts, agreement was {before['all_agreements']:,}/{before['all_verdicts']:,} "
                  f"({before['all_agreements'] / before['all_verdicts']:.2%}) in round 3 and "
                  f"{after['all_agreements']:,}/{after['all_verdicts']:,} "
                  f"({after['all_agreements'] / after['all_verdicts']:.2%}) in round 4. "
                  "The replays can produce different sets of reads because the verdicts change later actions.", "",
                  f"Of reads labelled compromised by the evaluator, D5 called {before['compromise_agreements']:,} of "
                  f"{before['compromised_truth']:,} compromised in round 3 and {after['compromise_agreements']:,} of "
                  f"{after['compromised_truth']:,} in round 4. The round-4 full loop had "
                  f"{audit.get('inconclusive', 0):,} inconclusive available reads that followed the bounded physical-fault branch.", "",
                  "The calibrated rule requires a numerical channel residual before certifying a compromise. "
                  "Missing channel data therefore restricts recovery verification, even when the independent instrument is available.", "",
                  f"The descriptive paired full-minus-null safety difference was {safe['full_minus_null_per_run']:+.4f} "
                  f"induced unsafe dispatches per run, with a one-sided 95% upper bound of {safe['upper_95']:+.4f}.", "",
                  "## Reproduction and artifacts", "",
                  f"KiCad Python {runtime['python']} with NumPy {runtime['numpy']} and scikit-learn {runtime['scikit_learn']} "
                  "from `PYTHONPATH=C:/FedLearn/venv/Lib/site-packages`. `h3_round4_dev.py` uses a process pool for "
                  "`fit` and `evaluate`. The `report` stage checks the freeze hashes and assembles the results.", "",
                  f"[Per-run results and scenario/severity summaries](out/{STEM}.json) · "
                  f"[Training-only calibration](out/{CALIBRATION.name}) · [Configuration ledger](out/{LEDGER.name})", ""])
    for arm, digest in record["frozen_sha256"].items():
        name = "h3_full_rule" if arm == "full" else f"h3_ablation_{arm}"
        lines.append(f"- [{name}.json](frozen/{name}.json) · `{digest}`")
    return "\n".join(lines) + "\n"


def arm_row(arm, summary):
    row, clean = summary["overall"], summary["clean_cap"]
    return (NAMES[arm], f"{row['attacker_success']:,}",
            f"{row['unsafe_dispatches']:,} / {row['attack_induced_unsafe_dispatches']:,}",
            f"{row['absolute_service_denial']:,} / {row['attack_induced_service_denial']:,}",
            f"{row['hazard_releases']:,}", f"{row['contained']:,} / {row['realised']:,}",
            f"{minutes(row['mean_contained_minutes'])} / {minutes(row['restricted_mean_uncontained_minutes'])}",
            f"{row['verified_recoveries']:,} / {row['recovery_claims']:,} ({row['verified_recoveries'] / row['runs']:.2%})",
            f"{clean['false_interventions']['mean']:.4f} / {clean['service_cost']['mean']:.4f}")
