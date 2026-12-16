"""Train, select and report an H3 D3 contextual bandit on registered DEV panels."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import sqrt
import os
from statistics import mean, stdev
import sys
from time import perf_counter

import h3_defender_dev_run as replay
from h3_defender_dev_report import load, summarize, validate
from h3_defender_rl import PLAYBOOK, RLDefender
from h3_dev_sweep import FixtureRng, PairedReferences, THREAT_FIXTURES, load_panels, scenario_seed
from h3_outcomes import evaluate
from h3_round3_report import prepare
from h3_rule_selection import REPORT as RULE_SELECTION, verify_freeze


HERE, OUT, FROZEN, LABEL = replay.HERE, replay.OUT, replay.FROZEN, replay.LABEL
PLAN = OUT / "h3_rl_training_plan.json"
TRAINING = OUT / "h3_rl_training.json"
SELECTION = OUT / "h3_rl_selection.json"
DETAIL = OUT / "h3_rl_dev.json"
MODEL = FROZEN / "h3_full_rl.json"
RULE = FROZEN / "h3_full_rule.json"
SEED = 202612073
WEIGHTS = {"attacker_success": 30., "attack_induced_unsafe_dispatches": 10.,
           "attack_induced_service_denial": 4., "false_interventions": .02}
CANDIDATES = {1: 1., 2: 0.}
MIN_TRIALS = 8


def rule_config():
    record = load(RULE_SELECTION)
    rule = load(RULE)
    config = {key: value for key, value in rule.items()
              if key not in {"components", "physics_only_anchor_mask", "decision_class", "source_sha256"}}
    verify_freeze(config, record["frozen_sha256"])
    return config


def protocol(registration):
    sources = ("h3_defender_rl.py", "h3_rl_dev.py", "h3_panels.json", "redteam_h3/attacks_dev.py")
    return dict(label=LABEL, schema="cpd-h3-bandit/v1", seed=SEED, reward_weights=WEIGHTS,
                training_panel=registration["training"], episodes_per_shift=2,
                severity_uniform=[.25, 1.], minimum_trials=MIN_TRIALS,
                candidate_standard_error_multipliers={str(key): value for key, value in CANDIDATES.items()},
                selection_budget_limit=30, rule_sha256=sha256(RULE.read_bytes()).hexdigest(),
                source_sha256={name: sha256((HERE / name).read_bytes()).hexdigest() for name in sources})


def reward(attacked, clean):
    return -sum(weight * ((attacked[field] or 0) + (clean[field] or 0)) for field, weight in WEIGHTS.items())


class ContextRecorder(RLDefender):
    def __init__(self, config):
        super().__init__(config, {})
        self.contexts = {}

    def _choose(self, context, legal):
        self.contexts[context] = legal[1:]
        return PLAYBOOK


def run(index, config, policy, fixtures, *, nominal=False, record=False):
    observer, options = replay.make_defender("full", config)
    if record:
        observer = ContextRecorder(config)
    elif policy is not None:
        observer = RLDefender(config, policy)
    if policy is not None or record:
        options["defender_id"] = "RLDefender"
    shift = replay.station.run_shift(index, nominal=nominal, defender=observer, **options, **fixtures)
    return shift, observer


def train_shift(job):
    from numpy.random import Generator, PCG64
    from redteam_h3.attacks_dev import SCENARIOS

    index, ordinal, config = job
    rng = Generator(PCG64([SEED, ordinal]))
    scenarios = sorted(SCENARIOS)
    rows = []
    for offset in rng.choice(len(scenarios), size=2, replace=False):
        scenario = scenarios[offset]
        seed = int.from_bytes(rng.bytes(32), "big")
        severity = float(rng.uniform(.25, 1.))
        case = SCENARIOS[scenario](severity=severity)
        fixtures = case.fixtures(FixtureRng(Generator(PCG64(seed))))
        trusted = {key: value for key, value in fixtures.items() if key not in THREAT_FIXTURES}

        def pair(policy, record=False):
            attacked, attack_observer = run(index, config, policy, fixtures, record=record)
            clean, clean_observer = run(index, config, policy, trusted, record=record)
            scores = evaluate(attacked, clean, goal=case.goal), evaluate(clean, clean)
            return scores, attack_observer, clean_observer

        scores, attack_observer, clean_observer = pair({}, record=True)
        baseline = reward(*scores)
        contexts = clean_observer.contexts | attack_observer.contexts
        row = dict(index=index, scenario=scenario, severity=severity, seed_hex=f"{seed:064x}",
                   rule_reward=baseline, trials={})
        if contexts:
            context = sorted(contexts)[int(rng.integers(len(contexts)))]
            row["context"] = context
            for choice in contexts[context]:
                trial, _, _ = pair({context: choice})
                row["trials"][choice] = reward(*trial)
        rows.append(row)
    return rows


def candidates(groups):
    values = {context: {choice: dict(trials=len(samples), mean=mean(samples),
                                    se=stdev(samples) / sqrt(len(samples)) if len(samples) > 1 else None)
                        for choice, samples in choices.items()}
              for context, choices in sorted(groups.items())}
    policies = {}
    for number, multiplier in CANDIDATES.items():
        policy = {}
        for context, choices in values.items():
            eligible = [(entry["mean"] - multiplier * entry["se"], choice) for choice, entry in choices.items()
                        if entry["trials"] >= MIN_TRIALS]
            advantage, action = max(eligible, default=(0., PLAYBOOK))
            if advantage > 0:
                policy[context] = action
        policies[str(number)] = policy
    return policies, values


def train(pool, registration, config, plan):
    if PLAN.exists() and load(PLAN) != plan:
        raise ValueError("The training protocol has changed since registration")
    replay.write_json(PLAN, plan)
    jobs = [(index, ordinal, config) for ordinal, index in enumerate(replay.indices(registration, "training"))]
    rows, curve, groups = [], [], defaultdict(lambda: defaultdict(list))
    block = []
    started = perf_counter()
    greedy = {}
    for i, episodes in enumerate(pool.map(train_shift, jobs), 1):
        for episode in episodes:
            baseline = episode["rule_reward"]
            action = greedy.get(episode.get("context"), PLAYBOOK)
            block.append((baseline, episode["trials"].get(action, baseline)))
            for choice, value in episode["trials"].items():
                groups[episode["context"]][choice].append(value - baseline)
            rows.append(episode)
        if i % 32 == 0 or i == len(jobs):
            policies, _ = candidates(groups)
            curve.append(dict(shifts=i, episodes=len(rows), rule_mean_reward=mean(row[0] for row in block),
                              previous_policy_mean_reward=mean(row[1] for row in block),
                              learned_contexts=len(policies["1"])))
            greedy = policies["1"]
            block.clear()
            print(f"Training: {i}/{len(jobs)} shifts in {perf_counter() - started:.1f}s", flush=True)
    policies, values = candidates(groups)
    result = dict(label=LABEL, plan=plan, curves=curve, episodes=rows, policies=policies, advantages=values)
    replay.write_json(TRAINING, result)
    return result


def evaluate_shift(job):
    from numpy.random import Generator, PCG64
    from redteam_h3.attacks_dev import SCENARIOS

    panel, index, config, policy = job
    if panel == "clean_cap":
        clean, observer = run(index, config, policy, {}, nominal=True)
        null = replay.station.run_shift(index, nominal=True)
        return dict(index=index, clean=replay.measure(clean, clean, observer, null=null))
    if panel != "selection":
        raise ValueError(f"Unexpected evaluation panel: {panel}")
    paired = PairedReferences(lambda **fixtures: run(index, config, policy, fixtures))
    rows = []
    for scenario, factory in sorted(SCENARIOS.items()):
        for q in (1, 2, 3, 4):
            seed = scenario_seed(index, scenario, q)
            case = factory(severity=q / 4)
            fixtures = case.fixtures(FixtureRng(Generator(PCG64(seed))))
            clean, _ = paired(fixtures)
            attacked, observer = run(index, config, policy, fixtures)
            rows.append(dict(scenario=scenario, severity=q / 4, seed_hex=f"{seed:064x}") |
                        replay.measure(attacked, clean, observer, goal=case.goal))
    return dict(index=index, cases=rows)


def run_arm(pool, registration, config, policy, name):
    path = OUT / f".h3_rl_{name}_replays.json"
    if path.is_file():
        result = load(path)
        if result["policy"] != policy or result["config"] != config:
            raise ValueError(f"Existing {name} replay has different parameters")
        validate(name, result, registration)
        return result
    result = dict(label=LABEL, config=config, policy=policy, clean_cap=[], selection=[])
    jobs = [(panel, index, config, policy) for panel in ("clean_cap", "selection")
            for index in replay.indices(registration, panel)]
    started = perf_counter()
    for i, row in enumerate(pool.map(evaluate_shift, jobs), 1):
        result["clean_cap" if "clean" in row else "selection"].append(row)
        if i % 32 == 0 or i == len(jobs):
            print(f"{name}: {i}/{len(jobs)} shifts in {perf_counter() - started:.1f}s", flush=True)
    prepare(result, registration, name)
    replay.write_json(path, result)
    return result


def freeze(config, training, number):
    manifest = dict(label=LABEL, schema="cpd-h3-bandit/v1", decision_class="RLDefender",
                    selection_configuration=int(number), rule_config=config, plan=training["plan"],
                    training_sha256=sha256(TRAINING.read_bytes()).hexdigest(), policy=training["policies"][number])
    encoded = (json.dumps(manifest, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
    digest = sha256(encoded).hexdigest()
    MODEL.write_bytes(encoded)
    checksum = MODEL.with_suffix(".sha256")
    line = f"{digest}  {MODEL.name}\n"
    checksum.write_text(line, encoding="ascii", newline="\n")
    if sha256(MODEL.read_bytes()).hexdigest() != digest or checksum.read_text(encoding="ascii") != line:
        raise ValueError("RL freeze could not be verified")
    return digest


def summarize_arm(run, draws):
    summary = summarize(run, draws)
    for group in (summary["overall"], *summary["by_scenario"].values(), *summary["by_scenario_severity"].values()):
        group["mean_screened_decision_us"] = group["d3_elapsed_ns"] / (1000 * group["d3_calls"])
    clean = [row["clean"] for row in run["clean_cap"]]
    calls = sum(row["d3_calls"] for row in clean)
    summary["clean_timing"] = dict(screened_calls=calls, deliveries=sum(row["delivery_count"] for row in clean),
                                   mean_screened_decision_us=(sum(row["d3_elapsed_ns"] for row in clean) / (1000 * calls)
                                                              if calls else None))
    return summary


def select(pool, registration, config, training):
    from numpy.random import Generator, PCG64

    rule_record = load(RULE_SELECTION)
    gate = rule_record["safety_gate"]
    record = dict(label=LABEL, safety_gate=gate, budget_limit=30, candidates={}, selected=None)
    if SELECTION.is_file():
        record = load(SELECTION)
    registered = record["candidates"]
    policies = training["policies"]
    if len(set(registered) | set(policies)) > record["budget_limit"]:
        raise ValueError("RL selection budget exhausted")
    seen = {}
    for number, policy in policies.items():
        key = tuple(sorted(policy.items()))
        if key in seen:
            registered[number] = dict(status="duplicate", same_policy_as=int(seen[key]), policy=policy)
            continue
        seen[key] = number
        entry = registered.setdefault(number, dict(status="started", policy=policy))
        if entry["policy"] != policy:
            raise ValueError(f"Configuration {number} was registered with a different policy")
        replay.write_json(SELECTION, record)
        run = run_arm(pool, registration, config, policy, f"candidate_{number}")
        score = replay.candidate_score(run)
        unsafe = sum(case["attack_induced_unsafe_dispatches"] for shift in run["selection"] for case in shift["cases"])
        entry.update(score, status="complete", attack_induced_unsafe_dispatches=unsafe,
                     clean_caps_pass=score["eligible"], safety_gate_pass=unsafe <= gate,
                     eligible=score["eligible"] and unsafe <= gate)
        replay.write_json(SELECTION, record)
        del run
    eligible = [number for number, entry in registered.items() if entry.get("eligible")]
    if not eligible:
        raise ValueError("No RL configuration passed both registered DEV gates")
    number = min(eligible, key=lambda n: (registered[n]["successes"], int(n)))
    record.update(selected=int(number), frozen_sha256=freeze(config, training, number),
                  evaluations_used=sum(entry["status"] == "complete" for entry in registered.values()))
    replay.write_json(SELECTION, record)
    rule = run_arm(pool, registration, config, None, "rule")
    archived = next(row for row in rule_record["configs"] if row["number"] == rule_record["selected"])
    rule_score = replay.candidate_score(rule)
    rule_unsafe = sum(case["attack_induced_unsafe_dispatches"] for shift in rule["selection"] for case in shift["cases"])
    if (rule_score["successes"], rule_unsafe) != (archived["attacker_success"], archived["attack_induced_unsafe_dispatches"]):
        raise ValueError("Rule replay did not reproduce the corrected selection")
    size = registration["clean_cap"]["size"]
    draws = Generator(PCG64(SEED)).integers(size, size=(20_000, size))
    summaries = {"rule": summarize_arm(rule, draws)}
    del rule
    rl = run_arm(pool, registration, config, policies[number], f"candidate_{number}")
    summaries["rl"] = summarize_arm(rl, draws)
    result = dict(label=LABEL, runtime=rl_runtime(), panels=registration, selection=record,
                  training_curves=training["curves"], summary=summaries)
    replay.write_json(DETAIL, result)
    from h3_rl_report import render

    render(result)


def rl_runtime():
    from h3_channel_replay import check_runtime

    return check_runtime()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("train", "select", "all"))
    parser.add_argument("--workers", type=int, default=min(12, os.cpu_count() or 1))
    args = parser.parse_args()
    sys.path[:0] = [os.environ["PYTHONPATH"], str(HERE.parent)]
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    print(f"Runtime: {rl_runtime()}; process workers: {args.workers}", flush=True)
    registration = load_panels()
    config = rule_config()
    plan = protocol(registration)
    with ProcessPoolExecutor(max_workers=args.workers, initializer=replay.initialize) as pool:
        if args.stage == "train" or not TRAINING.exists() and args.stage == "all":
            training = train(pool, registration, config, plan)
        else:
            training = load(TRAINING)
        if training["plan"] != plan:
            raise ValueError("Training data came from a different registered plan")
        if args.stage != "train":
            select(pool, registration, config, training)


if __name__ == "__main__":
    main()
