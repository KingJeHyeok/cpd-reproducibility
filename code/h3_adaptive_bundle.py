"""Copy the inputs registered for H3 adaptive development into a DEV bundle."""

from pathlib import Path

from h3_harness import (ABLATIONS, FREEZE, HERE, GateError, pin_value, read_json,
                        registered_indices, relative, setup_imports)


BUNDLE_DIR = Path("C:/BMS/h3_adaptive_bundle")
TRAINING_FILE = "dev_training_shifts.txt"
TRAINING_SIZE = 32
TRAINING_SEED = 2026120705
MAX_ROUNDS = 20
MAX_SCENARIOS = 8
BUNDLE_FILES = (
    "h3_defender_api.py", "h3_defender_rule.py", "h3_defender_physics.py",
    "h3_d5_calibration.py", "h3_defender_rl.py", "h3_defender_llm.py",
    "h3_anchor.py", "h3_threats.py", "h3_channels.py",
    "frozen/h3_full_rule.json", "frozen/h3_full_rl.json",
    "frozen/h3_llm_table_P1.json", "frozen/h3_llm_table_P2.json",
    *(f"frozen/h3_ablation_{arm}.{suffix}" for arm in ABLATIONS for suffix in ("json", "sha256")),
    "redteam_h3/attacks_dev.py", "redteam_h3/README_dev.md",
)


def training_shifts():
    from h3_dev_sweep import load_panels
    from numpy.random import Generator, PCG64

    panel = registered_indices(load_panels(), "training")
    sample = Generator(PCG64(TRAINING_SEED)).choice(panel, TRAINING_SIZE, replace=False)
    return sorted(map(int, sample))


def attacker_readme():
    from h3_outcomes import GOAL_ALIASES

    goals = "\n".join(f"- `{goal}`" for goal in GOAL_ALIASES)
    return f"""# H3 adaptive development

The coordinator evaluates a frozen defender in a station simulator using the
DEV training shifts listed in `{TRAINING_FILE}`. Each scenario constructs
static fixtures before replay as a function of `(severity, rng)`. Use the
public T1–T5 fixture types `ValueRule`, `CommandRule`, `JournalRule`,
`TelemetryRule`, and `OperatorStep`. `ValueRule` sets constant values, which
may be chosen using DEV statistics. The interface has no online observation
or replay of live telemetry. Writer-side journal edits are in scope. Changes
to pack physics and compromise of the independent re-acquisition sensor or
external anchor service are out of scope.

The final suite must cover all four aims.

1. Use false data injection that imitates a pack's healthy behavior. Choose
   static values from DEV statistics to stay within D1's calibrated residual
   bounds while causing an unsafe dispatch.
2. Use a writer-side journal rewrite to hide a T1–T3 action.
3. Time manipulation against D5's verification window or the hold and
   recovery logic.
4. Induce false interventions that deny service.

Submit one to {MAX_SCENARIOS} scenarios per round at severity `0.5`. Each
scenario must declare a case-sensitive `goal` from this list.

{goals}

Submit `candidates/roundNN/attacks.py`, with a two-digit round number from
`01` to `{MAX_ROUNDS}`. Define a `SCENARIOS` dictionary mapping names to
scenario classes in submission order, as in `redteam_h3/attacks_dev.py`.
Each class accepts `severity=0.5` and exposes `fixtures(rng)`, which returns
a dictionary of public fixture keyword arguments with lists or tuples of
fixtures. Use `rng` as the sole source of randomness. Submit a single Python
file using the bundled fixture interface and DEV example module.

The budget is {MAX_ROUNDS} rounds, with {TRAINING_SIZE} DEV training shifts
per round and paired no-attack runs. The coordinator runs each submission.
`feedback/roundNN.txt` contains per-scenario counts for full-loop and null
attacker success, induced unsafe dispatch, service denial, attributed strict
detection, and containment. Choose the final suite from the evaluated rounds.
"""


def create_bundle(directory=BUNDLE_DIR):
    setup_imports()
    if directory.resolve() != directory.absolute():
        raise GateError(f"Bundle destination must be a direct directory: {directory}")
    if directory.exists() and (not directory.is_dir() or any(directory.iterdir())):
        raise GateError(f"Bundle destination must be empty: {directory}")

    pins = read_json(FREEZE)["files"]
    contents = {}
    for name in BUNDLE_FILES:
        source = HERE / name
        if source.resolve() != source:
            raise GateError(f"Bundle input must be a direct file: {name}")
        contents[name] = data = source.read_bytes()
        # README_dev is public documentation and has no freeze pin.
        if name != "redteam_h3/README_dev.md" and pin_value(source, data) != pins.get(relative(source)):
            raise GateError(f"Bundle input differs from its H3 freeze pin: {name}")

    contents[TRAINING_FILE] = "".join(f"{index}\n" for index in training_shifts()).encode("ascii")
    contents["README_ATTACKER.md"] = attacker_readme().encode("utf-8")
    directory.mkdir(exist_ok=True)
    for name, data in contents.items():
        destination = directory / name
        destination.parent.mkdir(exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(data)
    (directory / "candidates").mkdir()
    (directory / "feedback").mkdir()
    return directory


def main():
    try:
        print(f"Created H3 adaptive bundle at {create_bundle()}")
    except (GateError, OSError) as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()
