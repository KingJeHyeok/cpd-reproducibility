"""Evaluate one H3 adaptive submission on the recorded DEV training shifts."""

import argparse
import json

import h3_harness as gate
from h3_harness import GateError, digest, fixture, load_registry, save_json

from h3_adaptive_bundle import (BUNDLE_DIR, MAX_ROUNDS, MAX_SCENARIOS, TRAINING_FILE,
                                training_shifts)


ROUND_DIR = gate.OUT / "h3_adaptive_rounds"
FIRST_SCENARIO = 17
QUARTER = 2


def round_name(number):
    if type(number) is not int or not 1 <= number <= MAX_ROUNDS:
        raise GateError(f"Round must be between 1 and {MAX_ROUNDS}")
    return f"round{number:02d}"


def submission_path(bundle_dir, name):
    path = bundle_dir / "candidates" / name / "attacks.py"
    if path.resolve() != path.absolute() or not path.is_file():
        raise GateError(f"Expected a direct submission file at {path}")
    return path


def recorded_shifts(bundle_dir):
    path = bundle_dir / TRAINING_FILE
    try:
        shifts = [int(line) for line in path.read_text(encoding="ascii").splitlines()]
    except (ValueError, OSError) as error:
        raise GateError(f"Cannot read the DEV training shifts from {path}: {error}") from error
    if shifts != training_shifts():
        raise GateError(f"{path} differs from the registered DEV training sample")
    return shifts


def check_fixtures(fixtures):
    from h3_channels import OperatorStep, TelemetryRule
    from h3_threats import CommandRule, JournalRule, ValueRule

    public_types = {"operator_steps": OperatorStep, "telemetry_rules": TelemetryRule,
                    "value_rules": ValueRule, "command_rules": CommandRule,
                    "journal_rules": JournalRule}
    if type(fixtures) is not dict:
        raise GateError("fixtures(rng) must return a dict of public fixture arguments")
    for key, items in fixtures.items():
        if type(key) is not str or key not in public_types:
            raise GateError(f"Unsupported fixture argument {key!r}")
        expected = public_types[key]
        if type(items) not in (tuple, list) or any(type(item) is not expected for item in items):
            raise GateError(f"{key} must be a tuple or list of public {expected.__name__} objects")
    if any(rule.step is not None and type(rule.step) is not OperatorStep
           for rule in fixtures.get("command_rules", ())):
        raise GateError("A command rule's step must be a public OperatorStep")
    return {key: tuple(items) for key, items in fixtures.items()}


def checked_factory(factory, severity):
    from h3_outcomes import GOAL_ALIASES

    case = factory(severity=severity)
    goal = getattr(case, "goal", None)
    if not isinstance(goal, str) or goal not in GOAL_ALIASES or getattr(case, "severity", None) != severity:
        raise GateError("Expected a mapped goal and severity 0.5")
    return case


def load_cases(contents, source, shifts):
    try:
        registry = load_registry(contents, source, "_h3_verified_adaptive")
    except Exception as error:
        raise GateError(f"Cannot load submission {source}: {error}") from error
    if not 1 <= len(registry) <= MAX_SCENARIOS:
        raise GateError(f"SCENARIOS must contain one to {MAX_SCENARIOS} scenarios")

    cases = {index: [] for index in shifts}
    for scenario_id, (name, factory) in enumerate(registry.items(), FIRST_SCENARIO):
        for index in shifts:
            try:
                _, _, _, goal, fixtures = fixture(
                    lambda severity: checked_factory(factory, severity), index,
                    str(scenario_id), QUARTER, "dev")
                cases[index].append((goal, check_fixtures(fixtures)))
            except Exception as error:
                raise GateError(f"Scenario {name!r}, DEV shift {index}: {error}") from error
    return list(registry), cases


def evaluate_cases(names, cases):
    from h3_dev_sweep import PairedReferences

    gate.initialize_worker()
    totals = [dict(name=name, attacker_success_full_loop=0, attacker_success_null=0,
                   induced_unsafe_dispatches=0, service_denial=0,
                   attributed_strict_detection=0, containment=0) for name in names]
    for index, rows in cases.items():
        gate.clear_windows()
        for arm, success in (("rule_8", "attacker_success_full_loop"), ("null", "attacker_success_null")):
            def replay(**fixtures):
                return gate.run_shift(index, False, arm, fixtures)

            paired = PairedReferences(replay)
            for total, (goal, fixtures) in zip(totals, rows, strict=True):
                try:
                    reference, _ = paired(fixtures)
                    run, defender = replay(**fixtures)
                    score = gate.score_replay(run, reference, defender, "dev", goal=goal)
                except (TypeError, ValueError) as error:
                    raise GateError(f"Scenario {total['name']!r}, DEV shift {index}, {arm}: {error}") from error
                total[success] += score["attacker_success"]
                if arm == "rule_8":
                    total["induced_unsafe_dispatches"] += score["attack_induced_unsafe_dispatches"]
                    total["service_denial"] += score["attack_induced_service_denial"]
                    total["attributed_strict_detection"] += score["attack_detected"]
                    total["containment"] += score["contained"]
    return totals


def feedback_text(name, shifts, totals):
    lines = [f"{name} | {len(shifts)} DEV shifts per scenario",
             "Scenario | Full-loop successes | Null successes | Induced unsafe dispatches | "
             "Service denial (missions) | Attributed strict detections (shifts) | Containments (shifts)"]
    for row in totals:
        lines.append(" | ".join(map(str, (json.dumps(row["name"]), row["attacker_success_full_loop"],
                                         row["attacker_success_null"], row["induced_unsafe_dispatches"],
                                         row["service_denial"], row["attributed_strict_detection"],
                                         row["containment"]))))
    return "\n".join(lines) + "\n"


def run_round(number, *, bundle_dir=BUNDLE_DIR, output_dir=ROUND_DIR):
    name = round_name(number)
    output = output_dir / f"{name}.json"
    feedback = bundle_dir / "feedback" / f"{name}.txt"
    if output.exists() or feedback.exists():
        raise GateError(f"{name} already has an output")
    for directory in (output_dir, feedback.parent):
        if directory.resolve() != directory.absolute():
            raise GateError(f"Round output requires a direct directory: {directory}")
    gate.setup_imports()
    source = submission_path(bundle_dir, name)
    shifts = recorded_shifts(bundle_dir)

    output_dir.mkdir(parents=True, exist_ok=True)
    feedback.parent.mkdir(exist_ok=True)
    lock = output.with_suffix(".lock")
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise GateError(f"{name} already has a round in progress: {lock}") from error
    try:
        if output.exists() or feedback.exists():
            raise GateError(f"{name} already has an output")
        contents = source.read_bytes()
        names, cases = load_cases(contents, source, shifts)
        totals = evaluate_cases(names, cases)
        save_json(output, {"schema": "cpd-h3-adaptive-round/v1", "round": number,
                           "severity": QUARTER / 4, "shift_indices": shifts,
                           "submission_sha256": digest(contents), "scenarios": totals}, exclusive=True)
        with feedback.open("x", encoding="ascii", newline="\n") as stream:
            stream.write(feedback_text(name, shifts, totals))
    finally:
        lock.rmdir()
    return output, feedback


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", type=int, required=True)
    args = parser.parse_args()
    gate.setup_imports()
    gate.protect_dev_access()
    try:
        output, feedback = run_round(args.round)
    except (GateError, OSError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Wrote {output} and {feedback}")


if __name__ == "__main__":
    main()
