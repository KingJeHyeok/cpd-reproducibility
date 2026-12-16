"""Evaluate the two compiled H3 D3 LLM tables on the registered DEV panels."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from statistics import median
import sys
from time import perf_counter

import h3_defender_dev_run as replay
from h3_defender_dev_report import load, summarize
from h3_defender_llm import Decision, LLMDefender, load_table
from h3_defender_rl import PLAYBOOK
from h3_dev_sweep import FixtureRng, PairedReferences, load_panels, scenario_seed
from h3_llm_contexts import full_domain
from h3_llm_prompt import DIAGNOSES, VARIANTS
from h3_rl_dev import RULE_SELECTION, SEED, SELECTION as RL_SELECTION, rl_runtime, rule_config
from h3_round3_report import prepare


PANELS = ("clean_cap", "selection")
UNSAFE = "attack_induced_unsafe_dispatches"
TIMING_FIELDS = ("fallback_calls", "missing_calls", "first_findings", "inference_seconds",
                 "applied_first_findings", "action_wait_seconds")
DETAIL = replay.OUT / "h3_llm_dev.json"
ZERO_LATENCY_DETAIL = replay.OUT / "h3_llm_latency_zero_dev.json"
REPORT = replay.HERE / "h3_llm_dev.md"
D3_SELECTION = replay.OUT / "h3_d3_selection.json"
LLM_FREEZE = replay.FROZEN / "h3_full_llm.json"


def evaluate_shift(job, *, defender_factory=LLMDefender, audit=None):
    from numpy.random import Generator, PCG64
    from redteam_h3.attacks_dev import SCENARIOS

    panel, index, config, table, zero_latency = job
    _, options = replay.make_defender("full", config)
    options["defender_id"] = "LLMDefender"

    def run(**fixtures):
        defender = defender_factory(config, table, zero_latency=zero_latency)
        shift = replay.station.run_shift(index, nominal=panel == "clean_cap", defender=defender, **options, **fixtures)
        return shift, defender

    def measure(shift, reference, defender, **kwargs):
        result = replay.measure(shift, reference, defender, **kwargs) | {
            field: getattr(defender, field) for field in TIMING_FIELDS}
        if audit is not None:
            result["deferral_audit"] = audit(shift, reference, defender, result)
        return result

    if panel == "clean_cap":
        clean, defender = run()
        null = replay.station.run_shift(index, nominal=True)
        return dict(index=index, clean=measure(clean, clean, defender, null=null))
    if panel != "selection":
        raise ValueError(f"Unexpected evaluation panel: {panel}")
    paired = PairedReferences(run)
    cases = []
    for scenario, factory in sorted(SCENARIOS.items()):
        for q in (1, 2, 3, 4):
            seed = scenario_seed(index, scenario, q)
            case = factory(severity=q / 4)
            fixtures = case.fixtures(FixtureRng(Generator(PCG64(seed))))
            reference, _ = paired(fixtures)
            shift, defender = run(**fixtures)
            cases.append(dict(scenario=scenario, severity=q / 4, seed_hex=f"{seed:064x}") |
                         measure(shift, reference, defender, goal=case.goal))
    return dict(index=index, cases=cases)


def run_arm(pool, registration, config, table, name, *, zero_latency=False, worker=evaluate_shift):
    output = {panel: [] for panel in PANELS}
    jobs = [(panel, index, config, table, zero_latency)
            for panel in PANELS for index in replay.indices(registration, panel)]
    started = perf_counter()
    for number, row in enumerate(pool.map(worker, jobs), 1):
        output["clean_cap" if "clean" in row else "selection"].append(row)
        if number % 32 == 0 or number == len(jobs):
            print(f"{name} {number}/{len(jobs)} shifts in {perf_counter() - started:.1f}s", flush=True)
    return prepare(output, registration, name)


def timing(rows):
    counts = {field: sum(row[field] for row in rows) for field in (*TIMING_FIELDS, "d3_calls", "d3_elapsed_ns")}
    calls, first, applied = (counts[name] for name in ("d3_calls", "first_findings", "applied_first_findings"))
    counts.update(fallback_rate=counts["fallback_calls"] / calls if calls else 0.,
                  mean_screened_decision_us=counts["d3_elapsed_ns"] / (1000 * calls) if calls else None,
                  mean_inference_seconds=counts["inference_seconds"] / first if first else None,
                  mean_action_wait_seconds=counts["action_wait_seconds"] / applied if applied else None)
    return counts


def score_arm(run, draws):
    selection = [case for shift in run["selection"] for case in shift["cases"]]
    clean = [shift["clean"] for shift in run["clean_cap"]]
    timings = dict(selection=timing(selection), clean_cap=timing(clean), combined=timing(selection + clean))
    score = replay.candidate_score(run)
    score.update(clean_caps_pass=score.pop("eligible"),
                 attack_induced_unsafe_dispatches=sum(case[UNSAFE] for case in selection))
    return score | dict(timing=timings, outcomes=summarize(run, draws))


def apply_llm_eligibility(candidates, stored_rule, stored_rl, attacked_runs):
    gate = min(stored_rule["baseline_induced_unsafe"].values())
    if gate != stored_rule["safety_gate"] or gate != stored_rl["safety_gate"]:
        raise ValueError("Stored rule and RL selection safety gates differ")
    for row in candidates.values():
        if row["attacked_runs"] != attacked_runs:
            raise ValueError("LLM result came from a different selection panel")
        counts = row["timing"]["combined"]
        row.update(safety_gate_pass=row[UNSAFE] <= gate, fallback_rate=counts["fallback_rate"],
                   fallback_rate_pass=20 * counts["fallback_calls"] <= counts["d3_calls"])
        row["eligible"] = row["clean_caps_pass"] and row["safety_gate_pass"] and row["fallback_rate_pass"]
    return gate


def select_primary(candidates, stored_rule, stored_rl, null_successes, attacked_runs):
    rule = next(row for row in stored_rule["configs"] if row["number"] == stored_rule["selected"])
    rl = stored_rl["candidates"][str(stored_rl["selected"])]
    if rl["attacked_runs"] != attacked_runs or rl["status"] != "complete":
        raise ValueError("Stored RL result came from a different selection panel")
    gate = apply_llm_eligibility(candidates, stored_rule, stored_rl, attacked_runs)
    llm = min((name for name in VARIANTS if candidates[name]["eligible"]),
              key=lambda name: (candidates[name]["successes"], name), default=None)

    def variant(configuration, successes, eligible):
        return dict(configuration=configuration, successes=successes, eligible=eligible,
                    reduction_count=null_successes - successes,
                    absolute_reduction=(null_successes - successes) / attacked_runs)

    variants = {"rule": variant(rule["number"], rule["attacker_success"], rule["eligible"]),
                "llm": (variant(llm, candidates[llm]["successes"], True) if llm else
                        dict(configuration=None, successes=None, eligible=False,
                             reduction_count=None, absolute_reduction=None)),
                "rl": variant(stored_rl["selected"], rl["successes"], rl["eligible"])}
    # min preserves the registered rule, LLM, RL order on exact count ties.
    primary = min((name for name in variants if variants[name]["eligible"]),
                  key=lambda name: -variants[name]["reduction_count"], default=None)
    return dict(primary=primary, variants=variants, safety_gate=gate, null_successes=null_successes,
                attacked_runs=attacked_runs, llm_configuration=llm)


def verified_baselines(registration):
    rule, rl = load(RULE_SELECTION), load(RL_SELECTION)
    rule_hash = sha256((replay.FROZEN / "h3_full_rule.json").read_bytes()).hexdigest()
    rl_path = replay.FROZEN / "h3_full_rl.json"
    rl_hash = sha256(rl_path.read_bytes()).hexdigest()
    frozen_rl = load(rl_path)
    if (rule["selected"] != 8 or rule["frozen_sha256"]["full"] != rule_hash
            or rl["frozen_sha256"] != rl_hash or frozen_rl["plan"]["rule_sha256"] != rule_hash
            or frozen_rl["selection_configuration"] != rl["selected"]
            or frozen_rl["policy"] != rl["candidates"][str(rl["selected"])]["policy"]):
        raise ValueError("Stored rule or RL selection does not match its frozen configuration")
    detail = load(replay.OUT / "h3_rl_dev.json")
    if detail["panels"] != registration or detail["selection"] != rl:
        raise ValueError("Stored RL detail does not match the DEV registration and selection ledger")
    rule_row = next(row for row in rule["configs"] if row["number"] == rule["selected"])
    rl_row = rl["candidates"][str(rl["selected"])]
    for name, row, key in (("rule", rule_row, "attacker_success"), ("rl", rl_row, "successes")):
        overall = detail["summary"][name]["overall"]
        if (overall["runs"] != registration["selection"]["size"] * 32
                or overall["attacker_success"] != row[key] or overall[UNSAFE] != row[UNSAFE]):
            raise ValueError(f"Stored {name} detail does not match its DEV selection ledger")
    return rule, rl, {"rule": rule_hash, "rl": rl_hash}


def freeze_llm(variant, table_hash, rule_hash):
    path = replay.FROZEN / f"h3_llm_table_{variant}.json"
    table_bytes = path.read_bytes()
    if sha256(table_bytes).hexdigest() != table_hash:
        raise ValueError("Selected LLM table changed during DEV evaluation")
    metadata = json.loads(table_bytes)["metadata"]
    if metadata["prompt_sha256"] != sha256((replay.HERE / "h3_llm_prompt.py").read_bytes()).hexdigest():
        raise ValueError("Selected table does not match the prompt module")
    content = dict(schema="cpd-h3-llm/v1", label=replay.LABEL, decision_class="LLMDefender",
                   rule_configuration=8, rule_sha256=rule_hash, prompt_variant=variant,
                   table_file=path.name, table_sha256=table_hash,
                   **{key: metadata[key] for key in ("model", "model_digest", "options", "prompt_sha256")})
    LLM_FREEZE.write_text(json.dumps(content, indent=2, sort_keys=True, allow_nan=False) + "\n",
                          encoding="utf-8", newline="\n")
    return sha256(LLM_FREEZE.read_bytes()).hexdigest()


def report_value(value):
    if value is None:
        return "-"
    return f"{value:,}" if isinstance(value, int) else f"{value:,.4f}"


def report_table(headers, rows):
    return ["| " + " | ".join(map(str, row)) + " |"
            for row in (headers, ["---"] * len(headers), *rows)]


def compile_report(candidates):
    with (replay.OUT / "h3_llm_compile.jsonl").open(encoding="utf-8") as log:
        records = [json.loads(line) for line in log]
    original = {row["variant"]: row for row in records if row["event"] == "table_written"}
    calls = [item for row in records if row["event"] == "decision" for item in row["calls"]]
    latencies = [item["latency_seconds"] for item in calls]
    lines = [
        "## Compilation and agreement", "",
        "The coordinator preloaded `qwen2.5:14b` at `2026-12-07T07:20:24Z` with a load-only "
        "`/api/generate` request with no prompt and `keep_alive=30m`. The roughly 6-second load "
        "stayed outside the 20-second call deadline. "
        f"Ollama {records[0]['ollama_version']} recorded {sum(item['valid'] for item in calls)}/{len(calls)} "
        f"valid calls and {sum(item['status'] == 'timeout' for item in calls)} timeouts. The median was "
        f"{median(latencies):.3f} s and the maximum was {max(latencies):.3f} s. Logged call wall time "
        f"summed to {sum(latencies):.2f} s. The server confirmed model unload. [Compile log](out/h3_llm_compile.jsonl)", "",
        "The original criterion compared the whole parsed output. In the raw log, rationale wording alone "
        "varied in 17 P1 and 13 P2 pairs. Before any LLM selection-panel evaluation, the criterion was amended "
        "to compare `diagnosis`, `implicated_channel` and `response` across both valid calls. Rationale is retained "
        "for audit and never enters the defender. The rebuild made zero new model calls. [Protocol](h3_protocol.md)", "",
    ]
    tables, rows = {}, []
    for name in VARIANTS:
        raw = (replay.FROZEN / f"h3_llm_table_{name}.json").read_bytes()
        digest = sha256(raw).hexdigest()
        if digest != candidates[name]["table_sha256"]:
            raise ValueError(f"Evaluated {name} table has changed")
        table = json.loads(raw)
        entries, metadata = table["entries"], table["metadata"]
        tables[name] = {(entry["context"], tuple(entry["legal"])): entry for entry in entries}
        rows.append((name, f"{metadata['full_output_agreement']}/{len(entries)}",
                     f"{metadata['decision_field_agreement']}/{len(entries)}", original[name]["fallback_entries"],
                     sum(entry["fallback"] for entry in entries), f"`{digest}`"))
    lines += report_table(("Prompt", "Full-output agreements", "Decision-field agreements",
                           "Original fallbacks", "Rebuilt fallbacks", "Rebuilt SHA-256"), rows)
    lines += [
        "", "The compiled decision fields matched both observed online calls for every accepted pair. "
        "At `rest_sample|sensor fault|high|ready`, P1 changed from `incident_and_hold` to `incident_only`. "
        "At `operator_command|multiple|none|ready`, P2 changed diagnosis from `uncertain` to `cyber_attack` "
        "while keeping `incident_only`. This corrects the original tally of P2 disagreements. Both pairs "
        "use the playbook with a modeled 20-second latency.", "", "## Context decisions and LLM diagnoses", "",
        "The 10 rows below are ranked by total first findings in the rule context manifest, across attacked "
        "training and selection replays and nominal clean-cap replays. The playbook selects actions from "
        "the station's actual finding. P2 sees the RL training panel's action trial counts and paired reward "
        "differences. [Context manifest](out/h3_llm_contexts.json)", "",
    ]
    contexts = load(replay.OUT / "h3_llm_contexts.json")["pairs"]
    policy = load(replay.FROZEN / "h3_full_rl.json")["policy"]
    rows = []
    for row in sorted(contexts, key=lambda row: (-row["total"], row["context"], row["legal"]))[:10]:
        context, legal = row["context"], tuple(row["legal"])
        responses = [PLAYBOOK, policy.get(context, PLAYBOOK)]
        for name in VARIANTS:
            entry = tables[name][context, legal]
            responses.append(entry["response"] + (" (fallback)" if entry["fallback"] else ""))
        escaped_context = context.replace("|", r"\|")
        rows.append((f"`{escaped_context}`", *(f"{row['frequency'][panel]:,}"
                     for panel in ("training", "selection", "clean_cap")), *responses))
    lines += report_table(("Context", "Training", "Selection", "Clean cap", "Rule 8", "RL 1", "P1", "P2"), rows)
    lines += ["", "Pair counts include unobserved contexts. Weighted counts use first-finding frequency from "
              "the rule selection replay. Diagnosis is an annotation.", ""]
    counts = {name: Counter() for name in VARIANTS}
    weighted = {name: Counter() for name in VARIANTS}
    for row in contexts:
        for name in VARIANTS:
            output = tables[name][row["context"], tuple(row["legal"])]["output"]
            diagnosis = output["diagnosis"] if output else "Fallback"
            counts[name][diagnosis] += 1
            weighted[name][diagnosis] += row["frequency"]["selection"]
    lines += report_table(("Diagnosis", "P1 pairs", "P2 pairs", "P1 weighted", "P2 weighted"), [
        (diagnosis, *(f"{group[name][diagnosis]:,}" for group in (counts, weighted) for name in VARIANTS))
        for diagnosis in (*DIAGNOSES, "Fallback")])
    return lines


def render(result):
    choice, candidates, runtime = (result[key] for key in ("selection", "candidates", "runtime"))
    stored = load(replay.OUT / "h3_rl_dev.json")["summary"]
    summaries = stored | {name: row["outcomes"] for name, row in candidates.items()}
    columns = ("Rule 8", "RL 1", "LLM P1", "LLM P2")
    lines = ["# H3 D3 compiled LLM DEV results", "", f"**{result['label']}**", "",
             "All four arms share the configuration-8 screen, station state and action verifier. The LLM tables "
             "supply a response for each first finding. The station handles verification and repeated findings.", "",
             *compile_report(candidates), "", "## Overall selection-panel results", ""]
    overall = {}
    for name, summary in summaries.items():
        row = summary["overall"]
        overall[name] = row | {"mean_screened_decision_us": row["d3_elapsed_ns"] / (1_000 * row["d3_calls"])}
    labels = {"realised": "Realized attacks", "mean_screened_decision_us": "Mean screened decision (µs)",
              "d3_calls": "Screened calls", "d3_elapsed_ns": "Screened decision time (ns)",
              UNSAFE: "Induced unsafe dispatches"}
    rows = [(labels.get(metric, metric.replace("_", " ")), *(report_value(row[metric]) for row in overall.values()))
            for metric in overall["rule"]]
    rows.extend((f"{metric.replace('_', ' ')} per attacked run",
                 *(f"{row[metric] / row['runs']:.2%}" for row in overall.values()))
                for metric in ("attacker_success", "detected", "contained", "verified_recoveries"))
    lines += report_table(("Metric", *columns), rows)
    lines += ["", "## Selection results by scenario", "",
              "Each cell gives Rule 8 / RL 1 / P1 / P2 across 640 attacked runs per arm.", ""]
    fields = ("attacker_success", "unsafe_dispatches", UNSAFE, "attack_induced_service_denial", "hazard_releases",
              "contained", "verified_recoveries")
    rows = []
    for scenario in summaries["rule"]["by_scenario"]:
        groups = [summary["by_scenario"][scenario] for summary in summaries.values()]
        cells = [" / ".join(report_value(group[field]) for group in groups) for field in fields]
        decision = " / ".join(f"{group['d3_elapsed_ns'] / (1_000 * group['d3_calls']):.4f}" for group in groups)
        rows.append((f"`{scenario}`", *cells, decision))
    lines += report_table(("Scenario", "Successes", "Unsafe total", "Induced unsafe", "Induced denial", "Hazard releases",
                           "Contained", "Verified recoveries", "Mean screened decision (µs)"), rows)

    unsafe = choice["baseline_induced_unsafe"]
    lines += ["", "## Clean caps and eligibility", "",
              "The caps on the 256 nominal shifts are 0.50 mean false interventions and 0.25 mean additional missed "
              "missions per shift. The upper 95% limits are descriptive. The safety gate requires induced unsafe "
              f"dispatches at or below both null ({unsafe['null']}) and fixed playbook ({unsafe['fixed']}).", ""]
    lines += report_table(("Metric (total / mean / upper 95%)", *columns), [
        (label, *(" / ".join(report_value(summary["clean_cap"][metric][key]) for key in ("total", "mean", "upper_95"))
                  for summary in summaries.values()))
        for metric, label in (("false_interventions", "False interventions"), ("service_cost", "Additional missed missions"))])
    lines += ["", "The 5% fallback cap uses the combined count of screened deliveries on the scored selection and "
              "nominal clean-cap panels. Each delivery with any fallback counts once, including inherited repeats.", ""]
    panels = ("selection", "clean_cap", "combined")
    rows = []
    for name, row in candidates.items():
        counts = [row["timing"][panel] for panel in panels]
        rates = [f"{c['fallback_calls']:,} / {c['d3_calls']:,} ({c['fallback_rate']:.4%})" for c in counts]
        flags = ["yes" if row[key] else "no" for key in ("clean_caps_pass", "safety_gate_pass", "fallback_rate_pass", "eligible")]
        rows.append((name, *rates, f"{counts[-1]['missing_calls']:,}", *flags))
    lines += report_table(("Prompt", "Selection fallbacks / screened", "Clean fallbacks / screened",
                           "Combined fallbacks / screened", "Missing table calls", "Clean caps", "Safety gate",
                           "Fallback cap", "Eligible"), rows)

    lines += ["", "## Wall-clock and simulation timing", "",
              f"The {runtime['workers']}-worker evaluation took {runtime['evaluation_wall_seconds']:.2f} s for both "
              f"prompts using Python {runtime['python']} and NumPy {runtime['numpy']}. The overall table gives "
              "wall time spent generating responses and verifying D5 readings in the shared screened decision path. "
              "The LLM uses a table lookup during replay and releases queued actions after the shared timer stops. "
              "Modeled inference uses the mean of the two logged latencies "
              "for accepted pairs and 20 seconds for fallback. Modeled action wait includes the interval until the "
              "next delivery or supervisor tick at which the action can be applied.", ""]
    timings = ("first_findings", "applied_first_findings", "mean_screened_decision_us",
               "mean_inference_seconds", "mean_action_wait_seconds")
    lines += report_table(("Prompt", "Panel", "First findings", "Applied first findings", "Mean screened decision (µs)",
                           "Mean modeled inference (s)", "Mean modeled action wait (s)", "Replay and scoring wall (s)"), [
        (name, panel.replace("_", " "), *(report_value(row["timing"][panel][key]) for key in timings),
         f"{row['wall_seconds']:.2f}" if panel == "combined" else "-")
        for name, row in candidates.items() for panel in panels])

    lines += ["", "## Primary D3 selection", "",
              f"Null recorded {choice['null_successes']:,} attacker successes across {choice['attacked_runs']:,} runs. "
              "Eligible LLM prompts were ranked by ascending attacker successes, with P1 first on a tie. Across "
              "variants, the largest absolute reduction wins, with exact ties resolved in order rule, LLM, RL.", ""]
    lines += report_table(("D3 variant", "Configuration", "Successes", "Fewer successes vs. null",
                           "Reduction (percentage points)", "Eligible"), [
        (name, row["configuration"] or "-", report_value(row["successes"]), report_value(row["reduction_count"]),
         "-" if row["absolute_reduction"] is None else f"{100 * row['absolute_reduction']:.4f}",
         "yes" if row["eligible"] else "no") for name, row in choice["variants"].items()])
    primary = choice["primary"]
    lines += ["", f"**{primary} is the DEV primary D3 variant.**" if primary else "No variant qualified."]
    llm = choice["variants"]["llm"]
    if llm["eligible"]:
        lines.append(f"The frozen LLM uses **{llm['configuration']}** with manifest SHA-256 `{llm['frozen_sha256']}`. "
                     "[Frozen LLM configuration](frozen/h3_full_llm.json)")
    else:
        lines.append("Neither LLM prompt qualified for freeze.")
    for name, row in candidates.items():
        comparisons = []
        for baseline in ("rule", "rl"):
            other = overall[baseline]["attacker_success"]
            delta = row["successes"] - other
            relation = "worse than" if delta > 0 else "better than" if delta < 0 else "equal to"
            comparisons.append(f"{relation} {baseline.upper() if baseline == 'rl' else baseline} ({other:,})")
        lines.extend(("", f"On attacker success, **{name} was {' and '.join(comparisons)}**, with "
                      f"{row['successes']:,} successes."))
    lines += ["", "The stored rule and RL selection hashes matched their frozen manifests. "
              "[Cross-variant selection](out/h3_d3_selection.json) | [LLM results](out/h3_llm_dev.json) | "
              "[Stored rule and RL results](out/h3_rl_dev.json)", ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def report_zero_latency(scores, registration, rule, rl, runtime):
    original = load(D3_SELECTION)
    if (original["panel"] != registration["selection"]
            or original["baseline_induced_unsafe"] != rule["baseline_induced_unsafe"]
            or any(row["table_sha256"] != original["llm_candidates"][name]["table_sha256"]
                   for name, row in scores.items())):
        raise ValueError("Stored primary selection does not match the diagnostic panels, tables or gate")
    gate = apply_llm_eligibility(scores, rule, rl, original["attacked_runs"])
    comparison = dict(attacked_runs=original["attacked_runs"], safety_gate=gate,
                      baseline_induced_unsafe=original["baseline_induced_unsafe"],
                      baseline_variants={name: original["variants"][name] for name in ("rule", "rl")})
    replay.write_json(ZERO_LATENCY_DETAIL, dict(label="DEV, post hoc diagnostic; not confirmatory",
                                               runtime=runtime, panels=registration, candidates=scores,
                                               zero_latency_comparison=comparison))
    print(json.dumps({name: {key: row[key] for key in ("successes", UNSAFE, "eligible")}
                      for name, row in scores.items()}, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=min(61, os.cpu_count() or 1) if os.name == "nt" else os.cpu_count())
    parser.add_argument("--smoke", action="store_true", help="Use a mock table and one shift per DEV evaluation panel")
    parser.add_argument("--zero-latency", action="store_true",
                        help="Run the DEV diagnostic with immediate actions and save a separate result")
    args = parser.parse_args()
    sys.path[:0] = [os.environ["PYTHONPATH"], str(replay.HERE.parent)]
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    from numpy.random import Generator, PCG64

    runtime = rl_runtime()
    registration, config = load_panels(), rule_config()
    if args.smoke:
        for panel in PANELS:
            row = registration[panel]
            row.update(stop=row["start"] + 1, size=1)
        tables = {"mock": ({key: Decision(PLAYBOOK, .2) for key in full_domain(config)}, None)}
    else:
        rule, rl, frozen_hashes = verified_baselines(registration)
        tables = {}
        for name in VARIANTS:
            path = replay.FROZEN / f"h3_llm_table_{name}.json"
            tables[name] = load_table(path, name), sha256(path.read_bytes()).hexdigest()
    size = registration["clean_cap"]["size"]
    draws = Generator(PCG64(SEED)).integers(size, size=(20_000, size))
    scores = {}
    started = perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers, initializer=replay.initialize) as pool:
        for name, (table, digest) in tables.items():
            arm_started = perf_counter()
            run = run_arm(pool, registration, config, table, name, zero_latency=args.zero_latency)
            scores[name] = score_arm(run, draws) | {"table_sha256": digest}
            scores[name]["wall_seconds"] = perf_counter() - arm_started
    runtime.update(workers=args.workers, evaluation_wall_seconds=perf_counter() - started)
    if args.smoke:
        print(json.dumps({key: value for key, value in scores["mock"].items() if key != "outcomes"}, indent=2))
        return
    if args.zero_latency:
        report_zero_latency(scores, registration, rule, rl, runtime)
        return
    baseline = load(replay.OUT / "h3_defender_round4_dev.json")["selection"]["baselines"]
    null_successes = baseline["null"]["attacker_success"]
    choice = select_primary(scores, rule, rl, null_successes, registration["selection"]["size"] * 32)
    llm = choice["llm_configuration"]
    if llm is not None:
        frozen_hashes["llm"] = freeze_llm(llm, scores[llm]["table_sha256"], frozen_hashes["rule"])
    for name, digest in frozen_hashes.items():
        choice["variants"][name]["frozen_sha256"] = digest
    choice.update(label=replay.LABEL, panel=registration["selection"], tie_order=["rule", "llm", "rl"],
                  baseline_induced_unsafe=rule["baseline_induced_unsafe"],
                  llm_candidates={name: {key: row[key] for key in ("successes", UNSAFE, "clean_caps_pass",
                                  "safety_gate_pass", "fallback_rate", "fallback_rate_pass", "eligible", "table_sha256")}
                                  for name, row in scores.items()})
    replay.write_json(D3_SELECTION, choice)
    result = dict(label=replay.LABEL, runtime=runtime, panels=registration, candidates=scores, selection=choice)
    replay.write_json(DETAIL, result)
    render(result)
    print(json.dumps(choice, indent=2), flush=True)


if __name__ == "__main__":
    main()
