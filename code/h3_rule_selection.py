"""Correct H3 rule selection from all completed DEV rounds."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from importlib.abc import MetaPathFinder, SourceLoader
from importlib.util import spec_from_loader
import json
import os
from subprocess import check_output
import sys

import h3_defender_dev_run as replay
from h3_defender_dev_report import load, validate
from h3_defender_dev_run import ABLATIONS, FROZEN, HERE, LABEL, OUT, ROUND1_COMMIT, candidate_score, freeze, write_json
from h3_dev_sweep import load_panels
from h3_round3_dev import attack_totals


REPORT = OUT / "h3_rule_selection.json"
REPLAY_1 = OUT / "h3_rule_selection_round1_metrics.json"
STEMS = {"full": "h3_full_rule"} | {arm: f"h3_ablation_{arm}" for arm in ABLATIONS}
UNSAFE = "attack_induced_unsafe_dispatches"
FALSE = "false_interventions_per_clean_shift"
MISSES = "additional_misses_per_clean_shift"


def archived(path):
    return check_output(["git", "show", f"{ROUND1_COMMIT}:analysis/cpd/{path}"], cwd=HERE.parent.parent)


class ArchivedRoundOne(MetaPathFinder, SourceLoader):
    """Load the pinned round-1 runtime from Git directly into replay workers."""

    def __init__(self, sources):
        self.sources = sources

    def find_spec(self, fullname, path=None, target=None):
        return spec_from_loader(fullname, self) if fullname in self.sources else None

    def get_filename(self, fullname):
        return f"{ROUND1_COMMIT}/{fullname}.py"

    def get_data(self, path):
        return self.sources[path.rsplit("/", 1)[-1].removesuffix(".py")]

    def get_code(self, fullname):
        return self.source_to_code(self.sources[fullname], self.get_filename(fullname))


def initialize_round_one(sources):
    sys.meta_path.insert(0, ArchivedRoundOne(sources))
    replay.initialize()
    from h3_anchor import AnchorCadence
    from h3_defender_rule import RuleDefender

    def make_defender(_arm, config):
        return RuleDefender(config), dict(defender_id="full", monitor_minutes=config["clock_minutes"],
                                         anchor_cadence=AnchorCadence(config["anchor_records"], config["clock_minutes"]))

    replay.make_defender = make_defender


def complete_round_one(registration, workers):
    manifest = json.loads(archived("frozen/h3_full_rule.json"))
    sources = {}
    for name, digest in manifest["source_sha256"].items():
        blob = archived(name)
        if sha256(blob).hexdigest() != digest:
            blob = blob.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if sha256(blob).hexdigest() != digest:
            raise ValueError(f"Round-1 source hash differs for {name}")
        sources[name.removesuffix(".py")] = blob
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    config = load(OUT / "h3_defender_dev.json")["configuration_log"][0]["config"]
    scratch = OUT / ".h3_rule_selection_archived_round1_replay.json"
    if scratch.is_file():
        run = load(scratch)
    else:
        with ProcessPoolExecutor(max_workers=workers, initializer=initialize_round_one, initargs=(sources,)) as pool:
            run = replay.run_arm(pool, registration, "full", config, scratch)
    validate("configuration 1", run, registration)
    if run["config"] != config:
        raise ValueError("Round-1 replay used a different configuration")
    write_json(REPLAY_1, dict(label=LABEL, source_commit=ROUND1_COMMIT, config=config,
                              score=candidate_score(run), totals=attack_totals(run)))


def verify_freeze(config, hashes):
    for arm, stem in STEMS.items():
        path = FROZEN / f"{stem}.json"
        digest = hashes[arm]
        manifest = load(path)
        components = {name: name != ABLATIONS.get(arm) for name in ("d1", "d2", "d5", "d6")}
        if (sha256(path.read_bytes()).hexdigest() != digest
                or path.with_suffix(".sha256").read_text(encoding="ascii").strip() != f"{digest}  {path.name}"
                or manifest["components"] != components or manifest["physics_only_anchor_mask"] != (arm == "no_d2")
                or any(manifest[key] != value for key, value in config.items())):
            raise ValueError(f"Freeze verification failed for {arm}")
        for name, expected in manifest["source_sha256"].items():
            if sha256((HERE / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Source hash mismatch for {arm}: {name}")


def correct(registration):
    early = load(OUT / "h3_defender_dev.json")
    third = load(OUT / "h3_defender_round3_dev.json")["selection"]
    fourth = load(OUT / "h3_defender_round4_dev.json")["selection"]
    baselines = {arm: fourth["baselines"][arm][UNSAFE] for arm in ("null", "fixed")}
    if baselines != {arm: third["baselines"][arm][UNSAFE] for arm in baselines}:
        raise ValueError("Baseline safety counts differ across rounds")

    configs = {row["number"]: row["config"] for row in early["configuration_log"]}
    unsafe = {1: None, 2: early["round1_summary"]["full"]["overall"][UNSAFE],
              3: early["summary"]["full"]["overall"][UNSAFE],
              4: early["round2_candidate_outcomes"]["4"][UNSAFE]}
    if REPLAY_1.is_file():
        replay = load(REPLAY_1)
        archived = early["configuration_log"][0]
        score = replay["score"]
        if replay["config"] != archived["config"] or any(score[key] != archived[key] for key in score):
            raise ValueError("Configuration 1 replay differs from the archived aggregate")
        unsafe[1] = replay["totals"][UNSAFE]
        del replay

    rows = []
    for row in early["configuration_log"]:
        number = row["number"]
        rows.append(dict(number=number, round=row["round"], status=row["status"],
                         attacker_success=row["successes"], **{UNSAFE: unsafe[number], FALSE: row[FALSE],
                                                               MISSES: row[MISSES]}))
    for round_number, ledger in ((3, third), (4, fourth)):
        for key, row in ledger["configurations"].items():
            number = int(key)
            configs[number] = row["config"]
            rows.append(dict(number=number, round=round_number,
                             **{field: row[field] for field in ("status", "attacker_success", UNSAFE, FALSE, MISSES)}))
    if sorted(row["number"] for row in rows) != list(range(1, 11)):
        raise ValueError("Expected the ten completed rule configurations")
    gate = min(baselines.values())
    for row in rows:
        if row.pop("status") != "complete":
            raise ValueError("Selection requires completed runs")
        row["clean_caps_pass"] = row[FALSE] <= .5 and row[MISSES] <= .25
        row["safety_gate_pass"] = None if row[UNSAFE] is None else row[UNSAFE] <= gate
        if row["clean_caps_pass"] and row["safety_gate_pass"] is None:
            raise ValueError("A configuration passing the clean caps is missing its safety result")
        row["eligible"] = row["clean_caps_pass"] and row["safety_gate_pass"]
    rows.sort(key=lambda row: (not row["eligible"], row["attacker_success"], row["number"]))
    eligible = [row for row in rows if row["eligible"]]
    if not eligible:
        raise ValueError("No eligible rule configuration")
    for rank, row in enumerate(eligible, 1):
        row["rank"] = rank
    selected = eligible[0]["number"]
    config = configs[selected]
    hashes = {arm: freeze(arm, config) for arm in STEMS}
    verify_freeze(config, hashes)
    record = dict(label=LABEL, selected=selected, configurations_used=len(rows), budget_limit=30,
                  safety_gate=gate, baseline_induced_unsafe=baselines, configs=rows, frozen_sha256=hashes)
    write_json(REPORT, record)
    print(json.dumps(record, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--complete-missing", action="store_true")
    parser.add_argument("--workers", type=int, default=min(12, os.cpu_count() or 1))
    args = parser.parse_args()
    sys.path.insert(0, os.environ["PYTHONPATH"])
    registration = load_panels()
    if args.complete_missing and not REPLAY_1.exists():
        complete_round_one(registration, args.workers)
    correct(registration)


if __name__ == "__main__":
    main()
