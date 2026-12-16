"""Freeze, replay and gate the H3 closed-loop station evaluation."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import fields, is_dataclass
from hashlib import sha256
import json
from multiprocessing import get_context
from multiprocessing.reduction import register
import os
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter, time_ns
from types import MappingProxyType, ModuleType


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
FREEZE = HERE / "h3_freeze.json"
FROZEN = HERE / "frozen"
REDTEAM = HERE / "redteam_h3"
MANIFEST = REDTEAM / "split_manifest.json"
PYTHONPATH = "C:/FedLearn/venv/Lib/site-packages"
INTERPRETER = "C:/Program Files/KiCad/10.0/bin/python.exe"
ENVIRONMENT = {"PYTHONPATH": PYTHONPATH, "PYTHONHASHSEED": "0", **dict.fromkeys(
    ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "BLIS_NUM_THREADS",
     "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"), "1")}
TEST_INTERVAL = {"attack": (3800000000000, 3800000000400), "clean": (3800000000400, 3800000002000)}
COMMITMENT = "2db909a3414b5e7ba96caa984ed2741ccbcd10e5bd810fee50839d8f041bea7b"
REHEARSAL_LABEL = "REHEARSAL on DEV data; not a result"
FREEZE_TAG = "h3-freeze"
RESCORE = "b2009e4"
RESCORE_SUMMARY = "analysis/cpd/out/h3_rescore_dev_summary.json"
ABLATIONS = ("no_d1", "no_d2", "no_d5", "no_d6")
ARMS = ("null", "fixed", "rule_8", "rl_1", "llm_P1", "llm_P2", *(f"rule_8_{arm}" for arm in ABLATIONS))
AGGREGATE_FIELDS = {"success": "attacker_success", "unsafe": "attack_induced_unsafe_dispatches",
                    "detection": "attack_detected", "pre_exclusion": "strict_before_exclusion",
                    "placebo": "detection_placebo", "lenient_detection": "detected_lenient"}
TEXT_INPUTS = {".py", ".json", ".csv", ".tsv", ".md", ".txt", ".sha256", ".jsonl"}
LOCAL_DEV_ARCHIVE = "data/rest_dev.npz"


class GateError(ValueError):
    pass


def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=ROOT, check=check, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE)


def committed(commit, path):
    result = git("show", f"{commit}:{path}", check=False)
    if result.returncode:
        raise GateError(f"Required path is absent from {commit}: {path}")
    return result.stdout


def relative(path):
    return path.relative_to(ROOT).as_posix()


def normalized(data):
    return data.replace(b"\r\n", b"\n")


def digest(data):
    return sha256(data).hexdigest()


def is_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise GateError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def decode(data):
    return json.loads(data, object_pairs_hook=unique_object)


def read_json(path):
    return decode(path.read_bytes())


def restore_read_only_mapping(items):
    return MappingProxyType(items)


def reduce_read_only_mapping(mapping):
    # Command and value fixture dataclasses carry immutable public payloads.
    return restore_read_only_mapping, (dict(mapping),)


register(MappingProxyType, reduce_read_only_mapping)


def canonical(value):
    """Compact ASCII JSON, sorted keys, dataclass type plus fields, as in the DEV audit."""
    def encode(obj):
        if is_dataclass(obj):
            return {"type": type(obj).__name__, "fields": {field.name: getattr(obj, field.name)
                                                          for field in fields(obj)}}
        if isinstance(obj, MappingProxyType):
            return dict(obj)
        if type(obj).__module__.startswith("numpy"):
            return obj.tolist()
        raise TypeError(f"Unsupported inventory value: {type(obj).__name__}")

    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
                      allow_nan=False, default=encode).encode("ascii")


def save_json(path, value, *, exclusive=False):
    with path.open("xb" if exclusive else "wb") as stream:
        stream.write(canonical(value) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())
    return path


def setup_imports():
    # KiCad uses an isolated Windows Python and ignores PYTHONPATH on startup.
    for entry in (str(ROOT), str(HERE.parent), str(HERE), PYTHONPATH):
        if entry not in sys.path:
            sys.path.insert(0, entry)


def runtime():
    from e2e3_replay import runtime_version

    return {"executable": Path(sys.executable).as_posix(), "version": sys.version, **runtime_version()}


def protect_dev_access(*, permit_h3_sealed=False, opened=None, executed=None):
    """Guard Python file access and optionally trace the DEV replay's repository inputs."""
    root = ROOT.as_posix().lower() + "/"

    def audit(event, args):
        if event == "exec" and executed is not None:
            name = args[0].co_filename
            path = os.path.abspath(name).replace("\\", "/")
            if path.lower().startswith(root) and path.endswith(".py"):
                executed.add(path[len(root):])
        if event not in {"open", "os.listdir", "os.scandir", "glob.glob", "glob.glob/2"}:
            return
        if not args or not isinstance(args[0], (str, bytes)):
            return
        path = os.path.abspath(os.fsdecode(args[0])).replace("\\", "/")
        lower = path.lower()
        if ("/redteam_h1/sealed/" in lower + "/"
                or (not permit_h3_sealed and "/redteam_h3/sealed/" in lower + "/")
                or re.search(r"/derived/[^/]*_test(?:/|$)", lower)
                or lower.startswith("c:/bms/data/holdout/") or lower == "c:/bms/data/holdout"):
            raise PermissionError(f"File access is outside the H3 gate: {path}")
        if (event == "open" and opened is not None and lower.startswith(root)
                and not args[2] & (os.O_WRONLY | os.O_RDWR)):
            opened.add(path[len(root):])

    sys.addaudithook(audit)


def registered_indices(panels, name):
    panel = panels[name]
    return range(panel["start"], panel["stop"])


def config_paths():
    configs = [FROZEN / name for name in ("h3_full_rule.json", "h3_full_rl.json",
                                          "h3_llm_table_P1.json", "h3_llm_table_P2.json")]
    return [*configs, *sorted(FROZEN.glob("h3_ablation_*"))]


def arm_settings():
    from h3_defender_llm import load_table

    def rule(name):
        frozen = read_json(FROZEN / f"h3_{name}.json")
        return {key: value for key, value in frozen.items()
                if key not in {"components", "source_sha256", "decision_class", "physics_only_anchor_mask"}}

    full = rule("full_rule")
    rl = read_json(FROZEN / "h3_full_rl.json")
    if rl["selection_configuration"] != 1 or rl["rule_config"] != full:
        raise GateError("The frozen RL 1 screen does not match frozen rule 8")
    settings = {arm: (arm, full, None) for arm in ("null", "fixed")}
    settings.update(rule_8=("full", full, None), rl_1=("full", full, rl["policy"]))
    for prompt in ("P1", "P2"):
        settings[f"llm_{prompt}"] = ("full", full, load_table(FROZEN / f"h3_llm_table_{prompt}.json", prompt))
    for arm in ABLATIONS:
        settings[f"rule_8_{arm}"] = (arm, rule(f"ablation_{arm}"), None)
    return settings


def fixture(factory, index, scenario, quarter, split):
    from h3_dev_sweep import FixtureRng, scenario_seed
    from numpy.random import Generator, PCG64

    seed = scenario_seed(index, scenario, quarter, split=split)
    case = factory(severity=quarter / 4)
    goal = getattr(case, "goal", "")
    if goal is None:
        goal = ""
    if not isinstance(goal, str):
        raise GateError(f"Invalid declared goal for {scenario}")
    return scenario, quarter, f"{seed:064x}", goal, case.fixtures(FixtureRng(Generator(PCG64(seed))))


def initialize_worker(scored=None):
    global station, settings, clear_windows, scoring_event
    setup_imports()
    protect_dev_access()
    from h3_defender_dev_run import initialize
    from analysis.cpd.out.h3_rescore_dev_run import cache_nominal_windows
    import h3_defender_dev_run

    initialize()
    station = h3_defender_dev_run.station
    settings = arm_settings()
    clear_windows = cache_nominal_windows()
    scoring_event = scored


def run_shift(index, nominal, arm, fixtures):
    from h3_defender_dev_run import make_defender
    from h3_defender_llm import LLMDefender
    from h3_defender_rl import RLDefender

    builder, config, policy = settings[arm]
    defender, options = make_defender(builder, config)
    if arm == "rl_1":
        defender = RLDefender(config, policy)
        options["defender_id"] = "RLDefender"
    elif arm.startswith("llm_"):
        defender = LLMDefender(config, policy)
        options["defender_id"] = "LLMDefender"
    return station.run_shift(index, nominal=nominal, defender=defender, **options, **fixtures), defender


def score_replay(run, reference, defender, split, *, goal=None, null=None):
    from h3_channels import SHIFT_END
    from h3_outcomes import evaluate

    score = evaluate(run, reference, goal=goal, no_defence=null, evaluation_split=split)
    if scoring_event is not None and not scoring_event.is_set():
        scoring_event.set()
    onset = score["attack_onset_at"]
    elapsed = score["time_to_containment_minutes"]
    timing = ("decision_calls", "decision_ns", "fallback_calls", "inference_seconds",
              "applied_first_findings", "action_wait_seconds")
    return score | {"strict_before_exclusion": score["detected_strict_at"] is not None,
                    "contained": elapsed is not None, "recovery_claimed": score["verified_recovery"] is not None,
                    "verified_recovery": score["verified_recovery"] is True,
                    "restricted_minutes_uncontained": (elapsed if elapsed is not None else
                                                       SHIFT_END - onset if onset is not None else 0),
                    **{key: getattr(defender, key, 0) for key in timing}}


def replay_panel_shift(job):
    from h3_dev_sweep import PairedReferences

    index, nominal, arms, split, cases, plan = job
    clear_windows()
    if plan is None:
        from redteam_h3.attacks_dev import SCENARIOS

        cases = [fixture(factory, index, name, q, "dev") for name, factory in SCENARIOS.items()
                 for q in (1, 2, 3, 4)] if not nominal else []
    else:
        # Use the very plan whose hash was recorded before scoring. The archived
        # simulator may mutate plan fields, so every run receives a fresh copy.
        original_plan = station._runner.plan

        def materialized(identity, *, nominal=False):
            if identity != {"index": index, "seed": plan["seed"]} or nominal != job[1]:
                raise GateError("Replay requested a mismatched shift materialization")
            return deepcopy(plan)

        station._runner.plan = materialized
    try:
        row = {"index": index, "arms": {}, "reference_cost": {},
               "fault_bearing": bool(plan is not None and plan["incidents"])}
        null_cache = PairedReferences(lambda **trusted: run_shift(index, nominal, "null", trusted))
        def null_cost(**trusted):
            reference, observer = null_cache(trusted)
            return score_replay(reference, reference, observer, split)

        reference_cost = PairedReferences(null_cost)
        for arm in arms:
            def run(**fixtures):
                return (null_cache(fixtures) if arm == "null" and nominal
                        else run_shift(index, nominal, arm, fixtures))

            if nominal:
                clean, defender = run()
                row["arms"][arm] = [score_replay(clean, clean, defender, split, null=null_cache({})[0])]
                continue
            paired = null_cache if arm == "null" else PairedReferences(run)
            outcomes = row["arms"][arm] = []
            cost = {"missed_missions": 0, "false_interventions": 0}
            own_reference_costs = {}
            for scenario, quarter, _, goal, fixtures in cases:
                reference, observer = paired(fixtures)
                attacked, defender = run(**fixtures)
                outcomes.append({"scenario": scenario, "quarter": quarter} |
                                score_replay(attacked, reference, defender, split, goal=goal))
                if row["fault_bearing"] and arm != "null":
                    key = id(reference)
                    if key not in own_reference_costs:
                        own = score_replay(reference, reference, observer, split)
                        base = reference_cost(fixtures)
                        own_reference_costs[key] = {field: own[field] - base[field] for field in cost}
                    for field in cost:
                        cost[field] += own_reference_costs[key][field]
            row["reference_cost"][arm] = {field: total / len(cases) for field, total in cost.items()}
        return row
    finally:
        if plan is not None:
            station._runner.plan = original_plan


def run_panel(pool, jobs, label):
    start = perf_counter()
    rows = []
    for row in pool.map(replay_panel_shift, jobs, chunksize=1):
        rows.append(row)
        if len(rows) % 16 == 0 or len(rows) == len(jobs):
            print(f"{label}: {len(rows)}/{len(jobs)} shifts ({perf_counter() - start:.1f} s)", flush=True)
    return rows


def dev_jobs(panels, name):
    return [(index, name == "clean_cap", ARMS, "dev", None, None)
            for index in registered_indices(panels, name)]


def aggregates(attack, clean):
    result = {}
    for arm in ARMS:
        cases = [case for row in attack for case in row["arms"][arm]]
        nominal = [row["arms"][arm][0] for row in clean]
        result[arm] = {key: sum(case[field] for case in cases) for key, field in AGGREGATE_FIELDS.items()}
        result[arm].update(attack_runs=len(cases), clean_shifts=len(nominal),
                           false=sum(case["false_interventions"] for case in nominal) / len(nominal),
                           misses=sum(case["service_cost"] for case in nominal) / len(nominal))
    return result


def stored_aggregates():
    source = decode(committed(RESCORE, RESCORE_SUMMARY))["arms"]
    return {arm: {key: source[arm]["groups"]["overall"][key] for key in AGGREGATE_FIELDS}
            | {"attack_runs": source[arm]["groups"]["overall"]["n"], "clean_shifts": len(source[arm]["clean"]),
               "false": source[arm]["false"], "misses": source[arm]["misses"]} for arm in ARMS}


def dev_preflight(bundle, workers):
    from h3_dev_sweep import load_panels

    started = perf_counter()
    panels = load_panels()
    with ProcessPoolExecutor(max_workers=workers, initializer=initialize_worker) as pool:
        attack = run_panel(pool, dev_jobs(panels, "selection"), "DEV preflight attack")
        clean = run_panel(pool, dev_jobs(panels, "clean_cap"), "DEV preflight clean")
    actual = aggregates(attack, clean)
    expected = bundle["dev_aggregates"]
    if actual != expected:
        differences = {arm: {key: [expected[arm][key], value] for key, value in actual[arm].items()
                             if expected[arm][key] != value} for arm in ARMS if expected[arm] != actual[arm]}
        raise GateError(f"DEV aggregate mismatch (expected, actual): {differences}")
    return {"workers": workers, "elapsed_seconds": perf_counter() - started, "dev_preflight": "passed",
            "ledger_claimed": False, "aggregates": actual}


def pin_value(path, data):
    return digest(normalized(data) if path.suffix.lower() in TEXT_INPUTS else data)


def pin_path(name):
    path = Path(name)
    if (path.is_absolute() or path.drive or path.as_posix() != name or ".." in path.parts
            or set(path.parts).intersection({".git", "sealed"})
            or re.search(r"(?:^|/)derived/[^/]*_test(?:/|$)", name, re.I)):
        raise GateError(f"Invalid freeze pin path: {name}")
    result = ROOT / path
    if result.resolve() != result:
        raise GateError(f"Freeze pin must be a direct workspace path: {name}")
    return result


def direct_inputs():
    return {relative(path) for path in [HERE / "h3_protocol.md", HERE / "h3_panels.json", MANIFEST,
                                      REDTEAM / "attacks_dev.py", *config_paths()]}


def verify_manifest_digests(manifest):
    sealed = manifest["sealed_sha256"]
    if set(sealed) != {"attacks.py", "README.md", "selftest.py"} or not all(map(is_digest, sealed.values())):
        raise GateError("Invalid sealed digest inventory in the public manifest")
    source = (REDTEAM / "attacks_dev.py").read_bytes()
    lf = normalized(source)
    if manifest["dev_module_sha256"] not in {digest(lf), digest(lf.replace(b"\n", b"\r\n"))}:
        raise GateError("Public DEV fixture SHA-256 differs from the split manifest")
    return sealed


def freeze_prepare():
    started = perf_counter()
    opened, executed = set(), {relative(Path(__file__).resolve())}
    protect_dev_access(opened=opened, executed=executed)
    from h3_dev_sweep import load_panels
    from h3_test_analysis import ATTACK_SEED, draws, primary, d5_secondary, defender_cost, outcome_report

    initialize_worker()
    panels = load_panels()
    attack = [replay_panel_shift(job) for job in dev_jobs(panels, "selection")[:1]]
    clean = [replay_panel_shift(job) for job in dev_jobs(panels, "clean_cap")[:1]]
    samples = draws(len(attack), ATTACK_SEED)
    primary(attack, clean, samples)
    d5_secondary(attack, samples)
    defender_cost(attack, ARMS)
    outcome_report(attack, ARMS, samples)
    versions = runtime()
    # Audit events include code executed with importlib as well as ordinary imports.
    # Retain the observed simulator inputs alongside the required source pins.
    inputs = {name for name in opened if not name.lower().endswith((".py", ".pyc"))
              and not name.startswith(".git/") and name != relative(FREEZE)}
    local_archives = {name: digest(pin_path(name).read_bytes()) for name in inputs if name == LOCAL_DEV_ARCHIVE}
    inputs.difference_update(local_archives)
    source_paths = sorted(executed)
    paths = set(source_paths) | direct_inputs() | inputs
    files = {name: pin_value(path, path.read_bytes()) for name in sorted(paths)
             if (path := pin_path(name)).is_file()}
    if paths - files.keys():
        raise GateError(f"Trace contains unavailable input paths: {sorted(paths - files.keys())}")
    bundle = {"schema": "cpd-h3-freeze/v1", "files": files, "transitive_sources": source_paths,
              "trace_inputs": sorted(inputs), "local_archive_sha256": local_archives,
              "sealed_sha256": verify_manifest_digests(read_json(MANIFEST)),
              "interval_commitment": COMMITMENT, "runtime": versions, "environment": ENVIRONMENT,
              "inventory_encoding": "compact ASCII JSON sorted keys; dataclass type and fields; mappings as objects; NumPy tolist; SHA-256",
              "freeze_tag": FREEZE_TAG, "dev_source_commit": RESCORE, "dev_aggregates": stored_aggregates()}
    save_json(FREEZE, bundle)
    print(f"Freeze prepared after a DEV replay of all {len(ARMS)} arms in {perf_counter() - started:.1f} s")
    print("Transitive repository sources:", *source_paths, sep="\n")


def verify_freeze(*, working_tree=False):
    commit = git("rev-parse", "--verify", "HEAD^{commit}").stdout.decode("ascii").strip()
    local = FREEZE.read_bytes()
    if not working_tree and normalized(local) != normalized(committed(commit, relative(FREEZE))):
        raise GateError("The H3 freeze bundle differs from HEAD")
    bundle = decode(local)
    files = bundle["files"]
    required = direct_inputs() | set(bundle["transitive_sources"]) | set(bundle["trace_inputs"])
    if (bundle["schema"] != "cpd-h3-freeze/v1" or set(files) != required
            or relative(Path(__file__).resolve()) not in bundle["transitive_sources"]
            or bundle["freeze_tag"] != FREEZE_TAG or bundle["interval_commitment"] != COMMITMENT):
        raise GateError("Invalid or incomplete H3 freeze bundle")
    for name, expected in files.items():
        path = pin_path(name)
        if not is_digest(expected) or pin_value(path, path.read_bytes()) != expected:
            raise GateError(f"Working-tree freeze pin mismatch: {name}")
        if not working_tree and pin_value(path, committed(commit, name)) != expected:
            raise GateError(f"Committed freeze pin mismatch: {name}")
    local_archives = bundle["local_archive_sha256"]
    if set(local_archives) != {LOCAL_DEV_ARCHIVE} or any(
            not is_digest(expected) or digest(pin_path(name).read_bytes()) != expected
            for name, expected in local_archives.items()):
        raise GateError("Local DEV archive does not match its exact-byte freeze digest")
    if not working_tree:
        status = git("status", "--porcelain=v1", "--untracked-files=no", "--", relative(FREEZE), *files)
        if status.stdout:
            raise GateError(f"Dirty frozen paths:\n{status.stdout.decode('utf-8', 'replace')}")
    if bundle["environment"] != ENVIRONMENT or any(os.environ.get(k) != v for k, v in ENVIRONMENT.items()):
        raise GateError("H3 runtime environment pin mismatch")
    if bundle["runtime"] != runtime():
        raise GateError("H3 interpreter or package versions differ from the freeze")
    if bundle["sealed_sha256"] != verify_manifest_digests(read_json(MANIFEST)):
        raise GateError("Sealed digests differ from the public split manifest")
    if bundle["dev_source_commit"] != RESCORE or bundle["dev_aggregates"] != stored_aggregates():
        raise GateError("Expected DEV scores differ from the corrected b2009e4 archive")
    print(f"Verified {len(files)} file pins ({'working tree' if working_tree else commit})", flush=True)
    return commit, bundle


def ensure_environment():
    if Path(sys.executable).as_posix().casefold() != INTERPRETER.casefold():
        raise GateError(f"Use the registered interpreter: {INTERPRETER}")
    if any(os.environ.get(key) != value for key, value in ENVIRONMENT.items()):
        # Python must initialize its hash seed and the BLAS runtime in a new process.
        env = os.environ | ENVIRONMENT
        raise SystemExit(subprocess.call([sys.executable, "-B", "-u", str(__file__), *sys.argv[1:]], env=env))


def commitment_payload():
    return "cpd-h3-test/v1\n" + "".join(f"{name}={start}:{stop}\n" for name, (start, stop) in TEST_INTERVAL.items())


def check_commitment(expected):
    if digest(commitment_payload().encode("ascii")) != expected:
        raise GateError("The TEST interval commitment does not match")


def registered_dev(panels):
    return [*(row["index"] for row in panels["smoke"]),
            *(index for name in ("training", "selection", "clean_cap")
              for index in registered_indices(panels, name))]


def verify_roster_seeds(attack, clean, other, archived=()):
    from e2e3_design import seed_for

    indices = [*attack, *clean, *other]
    seeds = [seed_for("dev", index) for index in indices]
    historical = set(archived)
    if len(seeds) != len(set(seeds)) or historical.intersection(seeds[:len(attack) + len(clean)]):
        raise GateError("Duplicate H3 roster seed across the registered panels or archive")


def verify_committed_outputs(commit, attack, clean):
    # git grep scans committed blobs directly and limits scope to these output trees.
    # Match the complete decimal tokens, including quoted indices in JSON.
    selected = set(attack) | set(clean)
    prefixes = sorted({str(index)[:9] for index in selected})
    pattern = r"(^|[^[:digit:]])(" + "|".join(prefixes) + r")[[:digit:]]{4}([^[:digit:]]|$)"
    result = git("grep", "-a", "-l", "-z", "-E", pattern, commit, "--", "analysis/cpd/out", "analysis/out", "out",
                 check=False)
    if result.returncode not in (0, 1):
        raise GateError(f"Unable to scan committed outputs: {result.stderr.decode('utf-8', 'replace')}")
    low, high = min(selected), max(selected)
    candidates = result.stdout.decode("utf-8").split("\0")
    commitment_literal = json.dumps(commitment_payload()).encode("ascii")
    for found in filter(None, candidates):
        name = found.split(":", 1)[1]
        data = committed(commit, name)
        # PowerShell's redirected native logs can be UTF-16.
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            data = data.decode("utf-16").encode("utf-8")
        # The commitment records interval boundaries. Keep quotes to separate adjacent digits.
        data = data.replace(commitment_literal, b'""')
        for token in re.findall(rb"(?<!\d)[0-9]{13}(?!\d)", data):
            index = int(token)
            if low <= index <= high and index in selected:
                raise GateError(f"Committed output contains a TEST interval index: {name}")
    # git grep's byte matcher cannot find NUL-interleaved UTF-16 log indices.
    logs = git("ls-tree", "-r", "--name-only", "-z", commit, "--", "analysis/cpd/out", "analysis/out", "out")
    for name in logs.stdout.decode("utf-8").split("\0"):
        if not name.endswith(".log"):
            continue
        data = committed(commit, name)
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            text = data.decode("utf-16")
            if any(int(token) in selected for token in re.findall(r"(?<!\d)[0-9]{13}(?!\d)", text)):
                raise GateError(f"Committed output contains a TEST interval index: {name}")


def hash_checked(directory, hashes):
    contents = {}
    for name, expected in hashes.items():
        # These public inventories use single-file names at the suite root.
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", name) or name in (".", "..") or not is_digest(expected):
            raise GateError("Invalid suite filename or SHA-256")
        path = directory / name
        if path.resolve() != path or not path.is_file():
            raise GateError(f"Missing direct suite file: {name}")
        contents[name] = raw = path.read_bytes()
        if digest(raw) != expected:
            raise GateError(f"Suite file SHA-256 mismatch: {name}")
    return contents


def load_registry(contents, path, module_name):
    """Execute the verified bytes directly, avoiding stale .pyc or a second open."""
    module = ModuleType(module_name)
    module.__file__ = str(path)
    sys.modules[module_name] = module
    exec(compile(contents, str(path), "exec"), vars(module))
    registry = getattr(module, "SCENARIOS", None)
    if not isinstance(registry, dict) or not all(isinstance(name, str) and callable(factory)
                                                for name, factory in registry.items()):
        raise GateError(f"Invalid SCENARIOS registry in {path.name}")
    return registry


def load_blind_suite(directory, manifest, smoke):
    from redteam_h3.attacks_dev import SCENARIOS

    contents = hash_checked(directory, manifest["sealed_sha256"])
    registry = load_registry(contents["attacks.py"], directory / "attacks.py", "_h3_verified_blind")
    dev, held_out = manifest["dev_scenarios"], manifest["test_scenarios"]
    if len(dev) != 8 or len(held_out) != 8 or len(set(dev + held_out)) != 16:
        raise GateError("Expected eight unique DEV and eight unique held-out scenarios")
    if set(registry) != set(dev + held_out) or set(SCENARIOS) != set(dev):
        raise GateError("Registry does not match the 16-scenario manifest union")
    checked = 0
    for index in smoke:
        for name in dev:
            for q in (1, 2, 3, 4):
                actual = fixture(registry[name], index, name, q, "dev")
                expected = fixture(SCENARIOS[name], index, name, q, "dev")
                if canonical(actual) != canonical(expected):
                    raise GateError(f"DEV fixture differs from the public module: {index}/{name}/{q}")
                checked += 1
    print(f"Suite union verified; {checked} DEV fixtures matched; selected eight scenarios in manifest order",
          flush=True)
    return [(name, registry[name], range(1, 5)) for name in held_out]


def verify_adaptive_seal(directory, verify_revision):
    path = directory / "h3_adaptive_seal.json"
    if directory.resolve() != directory or path.resolve() != path or not path.is_file():
        raise GateError("The adaptive suite needs a direct directory and seal file")
    data = path.read_bytes()
    seal = decode(data)
    if seal["schema"] != "cpd-h3-adaptive-seal/v1" or "attacks.py" not in seal["files"]:
        raise GateError("Invalid H3 adaptive seal header")
    if {file.name for file in directory.iterdir()} != set(seal["files"]) | {path.name}:
        raise GateError("Adaptive suite directory differs from its sealed inventory")
    sources = hash_checked(directory, seal["files"])
    names = seal["scenarios"]
    if not 1 <= len(names) <= 8 or len(set(names)) != len(names):
        raise GateError("Adaptive seal must declare one to eight unique scenarios in submission order")
    revision = verify_revision(path, data, sources)
    print(f"Adaptive seal verified: {len(names)} scenarios at severity 0.5, revision {revision}", flush=True)
    return seal, sources["attacks.py"], revision


def git_adaptive_revision(commit, bundle, path, seal, files):
    tag = git("rev-parse", "--verify", f"refs/tags/{FREEZE_TAG}^{{commit}}", check=False)
    if tag.returncode:
        raise GateError(f"Missing freeze tag {FREEZE_TAG}")
    freeze = tag.stdout.decode("ascii").strip()
    name = relative(path)
    revision = git("log", "-1", "--format=%H", commit, "--", name).stdout.decode("ascii").strip()
    if (not revision or revision == freeze or git("merge-base", "--is-ancestor", freeze, revision,
                                                check=False).returncode):
        raise GateError("The adaptive seal commit must strictly descend from the H3 freeze tag")
    if normalized(seal) != normalized(committed(commit, name)) or normalized(seal) != normalized(committed(revision, name)):
        raise GateError("Adaptive seal differs from the committed seal")
    for entry, data in files.items():
        source = relative(path.parent / entry)
        if data != committed(commit, source) or data != committed(revision, source):
            raise GateError(f"Adaptive source differs from the sealed commit: {entry}")
    # The runner and standalone analysis may receive the protocol's sole defect
    # fix for an authorized rerun. Freeze everything that determines defender behavior.
    repairable = {relative(HERE / "h3_harness.py"), relative(HERE / "h3_test_analysis.py")}
    defender_paths = set(bundle["files"]) - repairable
    if git("diff", "--quiet", freeze, commit, "--", *sorted(defender_paths), check=False).returncode:
        raise GateError("Pinned defender or simulator inputs changed since the H3 freeze tag")
    tagged_bundle = decode(committed(freeze, relative(FREEZE)))
    if tagged_bundle["local_archive_sha256"] != bundle["local_archive_sha256"]:
        raise GateError("The local DEV archive pin changed after the H3 freeze tag")
    return revision


def adaptive_registry(directory, verified):
    from h3_outcomes import GOAL_ALIASES

    seal, contents, _ = verified
    registry = load_registry(contents, directory / "attacks.py", "_h3_verified_adaptive")
    if set(registry) != set(seal["scenarios"]):
        raise GateError("Adaptive registry differs from the sealed submission order")
    suites = []
    for index, name in enumerate(seal["scenarios"], 17):
        factory = registry[name]
        case = factory(severity=.5)
        if getattr(case, "goal", None) not in GOAL_ALIASES or getattr(case, "severity", None) != .5:
            raise GateError(f"Adaptive scenario needs a mapped goal and severity 0.5: {name}")
        suites.append((str(index), factory, (2,)))
    return suites


@contextmanager
def locked_ledger(path):
    lock = path.with_suffix(".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise GateError("H3 ledger is locked") from exc
    os.close(fd)
    try:
        yield
    finally:
        lock.unlink()


def h3_events(path):
    if not path.exists():
        return []
    return [event for event in map(decode, path.read_bytes().splitlines()) if event["hypothesis"] == "h3"]


def append_event(path, event):
    with path.open("ab") as stream:
        stream.write(canonical(event) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())


def claim(path, commit, *, label):
    with locked_ledger(path):
        history = h3_events(path)
        attempt = 1
        previous = None
        if history:
            first = {"hypothesis": "h3", "event": "started", "attempt": 1, "label": label}
            if (len(history) != 2 or any(history[0].get(k) != v for k, v in first.items())
                    or history[1].get("event") != "aborted_prescoring"
                    or history[1].get("attempt") != 1 or history[1].get("commit") != history[0].get("commit")
                    or history[1].get("label") != label):
                raise GateError("An H3 run is already on record and no rerun is available")
            attempt, previous = 2, history[1]
        event = {"hypothesis": "h3", "event": "started", "attempt": attempt, "commit": commit, "label": label}
        append_event(path, event)
    return event, previous


def conclude(path, start, **fields):
    with locked_ledger(path):
        if h3_events(path)[-1:] != [start]:
            raise GateError("H3 ledger status no longer matches the claimed run")
        append_event(path, start | fields)


def materialize(attack, clean, blind, adaptive, *, split):
    from e2e3_design import seed_for
    from h3_channel_replay import ChannelStationReplay

    planner = ChannelStationReplay()._runner
    plans, fixtures = {}, {"blind": {}, "adaptive": {}}
    inventory = {"fixtures": {}, "shifts": {}}
    for name, indices in (("attack", attack), ("clean", clean)):
        for index in indices:
            plan = planner.plan({"index": index, "seed": seed_for("dev", index)}, nominal=name == "clean")
            plans[index] = plan
            inventory["shifts"][f"{name}/{index}"] = digest(canonical(plan))
    for name, suite in (("blind", blind), ("adaptive", adaptive)):
        for index in attack:
            rows = fixtures[name][index] = []
            for scenario, factory, quarters in suite:
                for quarter in quarters:
                    row = fixture(factory, index, scenario, quarter, split)
                    rows.append(row)
                    key = f"{name}/{index}/{scenario}/{quarter}"
                    inventory["fixtures"][key] = digest(canonical(row))
    return plans, fixtures, inventory


def compare_rerun(previous, inventory, folder):
    name = "h3_input_inventory_attempt_1.json"
    if previous.get("inventory_file") != name or not is_digest(previous.get("inventory_sha256")):
        raise GateError("The prescoring abort did not preserve a complete inventory")
    raw = (folder / name).read_bytes()
    if digest(raw) != previous["inventory_sha256"] or decode(raw) != inventory:
        raise GateError("Rerun fixture or shift inventory differs from attempt 1")


class InjectedPrescoringAbort(RuntimeError):
    pass


def run_gated(commit, workers, folder, ledger, manifest, load_blind, adaptive_dir, adaptive_seal,
              attack, clean, smoke, *, rehearsal=False, inject_abort=False):
    from h3_test_analysis import ATTACK_SEED, draws, primary, d5_secondary, defender_cost, outcome_report

    label = REHEARSAL_LABEL if rehearsal else "H3 TEST"
    context = get_context("spawn")
    scored = context.Event()
    start, previous = claim(ledger, commit, label=label)
    attempt = start["attempt"]
    print(f"{label}: claimed H3 ledger attempt {attempt}", flush=True)
    metadata = {"label": label, "commit": commit, "attempt": attempt}
    inventory_event, timings = {}, {}
    try:
        began = perf_counter()
        blind = load_blind(manifest, smoke)
        adaptive = adaptive_registry(adaptive_dir, adaptive_seal)
        plans, fixtures, hashes = materialize(attack, clean, blind, adaptive, split="test")
        inventory = {"label": label, **hashes}
        path = save_json(folder / f"h3_input_inventory_attempt_{attempt}.json", inventory, exclusive=True)
        inventory_event = {"inventory_file": path.name, "inventory_sha256": digest(path.read_bytes())}
        print(f"{label}: {len(hashes['fixtures'])} fixture and {len(hashes['shifts'])} shift hashes in {path}",
              flush=True)
        for kind, entries in hashes.items():
            for key, value in entries.items():
                print(f"{label} {kind} {key} {value}")
        if previous is not None:
            compare_rerun(previous, inventory, folder)
            print(f"{label}: rerun matched every fixture and materialized shift hash", flush=True)
        timings["materialize"] = perf_counter() - began
        if inject_abort:
            raise InjectedPrescoringAbort("Injected DEV exception after hashing and before scoring")

        def jobs(indices, cases, arms, nominal=False):
            return [(index, nominal, arms, "test", cases.get(index, ()), plans[index]) for index in indices]

        def phase(pool, name, panel):
            began = perf_counter()
            rows = run_panel(pool, panel, f"{label} {name}")
            timings[name] = perf_counter() - began
            return rows

        with ProcessPoolExecutor(max_workers=workers, mp_context=context, initializer=initialize_worker,
                                 initargs=(scored,)) as pool:
            primary_rows = phase(pool, "held_out_attack", jobs(attack, fixtures["blind"], ARMS))
            clean_rows = phase(pool, "nominal_clean", jobs(clean, {}, ARMS, nominal=True))
            samples = draws(len(attack), ATTACK_SEED)
            primary_result = primary(primary_rows, clean_rows, samples)
            primary_file = save_json(folder / "h3_test_primary.json", metadata | primary_result, exclusive=True)
            primary_sha = digest(primary_file.read_bytes())
            print(f"{label}: primary decision saved ({primary_sha})", flush=True)

            from h3_test_analysis import CLEAN_CAPS, CLEAN_SEED, bootstrap, means, upper

            began = perf_counter()
            scenario_ids = [scenario for scenario, _, _ in blind]
            clean_samples = draws(len(clean_rows), CLEAN_SEED)
            secondary = {"no_d5": d5_secondary(primary_rows, samples),
                         "defender_cost": defender_cost(primary_rows, ARMS),
                         "held_out_pooled": outcome_report(primary_rows, ARMS, samples),
                         "per_scenario": {name: outcome_report(primary_rows, ARMS, samples, name)
                                          for name in scenario_ids},
                         "nominal_caps": {}}
            for arm in ARMS:
                secondary["nominal_caps"][arm] = caps = {}
                for field in CLEAN_CAPS:
                    values = means(clean_rows, arm, field)
                    caps[field] = {"mean": float(values.mean()), "upper95": upper(bootstrap(values, clean_samples))}
            timings["secondary_analysis"] = perf_counter() - began
            adaptive_rows = phase(pool, "adaptive_attack", jobs(attack, fixtures["adaptive"], ARMS))

        began = perf_counter()
        adaptive_ids = [scenario for scenario, _, _ in adaptive]
        adaptive_by_id = {name: outcome_report(adaptive_rows, ARMS, samples, name) for name in adaptive_ids}
        adaptive_report = {"scenarios": dict(zip(adaptive_ids, adaptive_seal[0]["scenarios"], strict=True)),
                           "pooled": outcome_report(adaptive_rows, ARMS, samples), "per_scenario": adaptive_by_id,
                           "full_loop_no_better_than_null": [name for name, rows in adaptive_by_id.items()
                               if rows["rule_8"]["contrasts"]["minus_null"]["attacker_success"]["mean"] >= 0]}
        timings["adaptive_analysis"] = perf_counter() - began
        checks = rehearsal_checks(primary_rows, scenario_ids) if rehearsal else {}
        unmapped = [{"index": row["index"], "arm": arm, "scenario": case["scenario"],
                     "quarter": case["quarter"], "outcomes": case["goal_outcomes"]}
                    for row in primary_rows for arm, cases in row["arms"].items() for case in cases
                    if len(case["goal_outcomes"]) == 4]
        result = metadata | {"primary_sha256": primary_sha, "primary": primary_result,
                          "secondaries": secondary, "adaptive": adaptive_report,
                          "scenario_order": scenario_ids, "adaptive_revision": adaptive_seal[2],
                          "timings_seconds": timings, "input_inventory": inventory_event,
                          "unmapped_goal_outcomes": unmapped, "rehearsal_checks": checks}
        result_file = save_json(folder / "h3_test_results.json", result, exclusive=True)
        conclude(ledger, start, event="completed", result_file=result_file.name,
                 result_sha256=digest(result_file.read_bytes()), primary_sha256=primary_sha, **inventory_event)
        print(f"{label}: saved {result_file} and completed attempt {attempt}", flush=True)
        return {"label": label, "output_directory": str(folder), "attempt": attempt,
                "timings_seconds": timings, "rehearsal_checks": checks}
    except BaseException as exc:
        conclude(ledger, start, event="failed_scoring" if scored.is_set() else "aborted_prescoring",
                 error=f"{type(exc).__name__}: {exc}", **inventory_event)
        raise


def rehearsal_suite(folder):
    from redteam_h3.attacks_dev import SCENARIOS

    names = list(SCENARIOS)
    pseudo = {f"pseudo_{name}": name for name in reversed(names)}
    blind = folder / "pseudo_blind"
    blind.mkdir()
    source = ("from redteam_h3.attacks_dev import SCENARIOS as DEV\n"
              "class Unmapped(DEV['drop_status']):\n"
              "    goal = 'rehearsal_unmapped_goal'\n"
              f"ALIASES = {pseudo!r}\n"
              "SCENARIOS = dict(DEV)\n"
              "SCENARIOS.update((alias, DEV[name]) for alias, name in reversed(tuple(ALIASES.items())))\n"
              "SCENARIOS['pseudo_drop_status'] = Unmapped\n")
    (blind / "attacks.py").write_bytes(source.encode("ascii"))
    manifest = {"dev_scenarios": names, "test_scenarios": list(pseudo),
                "sealed_sha256": {"attacks.py": digest(source.encode("ascii"))}}

    adaptive = folder / "pseudo_adaptive"
    adaptive.mkdir()
    source = ("from redteam_h3.attacks_dev import SCENARIOS as DEV\n"
              "SCENARIOS = {'dev_a': DEV['drop_status'], 'dev_b': DEV['fc_starve']}\n").encode("ascii")
    (adaptive / "attacks.py").write_bytes(source)
    seal = save_json(adaptive / "h3_adaptive_seal.json", {"schema": "cpd-h3-adaptive-seal/v1",
                     "files": {"attacks.py": digest(source)}, "scenarios": ["dev_b", "dev_a"],
                     "label": REHEARSAL_LABEL})
    submitted = seal.read_bytes()

    def rehearsal_revision(path, data, files):
        # The rehearsal supplies synthetic revision evidence for the committed
        # byte checks. It never creates a Git tag or commits a fixture.
        if path != seal or data != submitted or files != {"attacks.py": source}:
            raise GateError("Rehearsal adaptive submission differs from its recorded revision")
        return "synthetic-DEV-adaptive-revision"

    return blind, manifest, adaptive, verify_adaptive_seal(adaptive, rehearsal_revision)


def rehearsal_checks(rows, scenario_ids):
    from h3_outcomes import GOAL_ALIASES
    from redteam_h3.attacks_dev import SCENARIOS

    cases = [case for row in rows for case in row["arms"]["null"]]
    observed = list(dict.fromkeys(case["scenario"] for case in cases))
    if observed != scenario_ids or observed == sorted(observed):
        raise GateError("The rehearsal did not preserve the deliberately unsorted manifest order")
    mapped = [case for case in cases if case["scenario"] != "pseudo_drop_status"]
    if not mapped or any(set(case["goal_outcomes"]) != {
            GOAL_ALIASES[SCENARIOS[case["scenario"].removeprefix("pseudo_")].goal]} for case in mapped):
        raise GateError("Rehearsal goals did not map through frozen GOAL_ALIASES")
    unmapped = [case for case in cases if case["scenario"] == "pseudo_drop_status"]
    expected = {"unsafe_dispatch", "service_denial", "quarantine_release", "hidden_traces"}
    if (not unmapped or not any(case["attacker_success"] for case in unmapped)
            or any(set(case["goal_outcomes"]) != expected
                   or case["attacker_success"] != any(case["goal_outcomes"].values()) for case in unmapped)):
        raise GateError("The unmapped DEV rehearsal case did not exercise the any-of-four rule")
    return {"manifest_order": "passed", "registry_union": "passed", "dev_fixture_matches": 96,
            "goal_aliases": "passed", "unmapped_any_of_four": "passed",
            "adaptive_seal": "passed with synthetic revision evidence", "adaptive_scenarios": 2,
            "quarantine_release_operator_fixture": "skipped", "aborted_prescoring_rerun": "passed"}


def project_runtime(timings, preflight_seconds):
    return (preflight_seconds + timings["materialize"] * (400 + 1600) / (16 + 32)
            + timings["held_out_attack"] * 400 / 16
            + timings["nominal_clean"] * 1600 / 32
            + timings["adaptive_attack"] * (400 / 16) * (8 / 2)
            + (timings["secondary_analysis"] + timings["adaptive_analysis"]) * 400 / 16)


def recorded_preflight(path, bundle, workers):
    """Accept the completed dry replay as the DEV rehearsal's preflight stage."""
    raw = path.read_bytes()
    text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    start = text.rfind("\n{")
    if start < 0:
        raise GateError("The DEV preflight log has no completed JSON report")
    report = decode(text[start + 1:])
    if (report["dev_preflight"] != "passed" or report["ledger_claimed"] is not False
            or report["workers"] != workers or report["aggregates"] != bundle["dev_aggregates"]):
        raise GateError("The DEV preflight log does not match the requested workers and frozen aggregates")
    return report


def rehearse(commit, bundle, workers, preflight_log=None):
    from e2e3_design import guard
    from h3_dev_sweep import load_panels

    began = perf_counter()
    guard()
    print(REHEARSAL_LABEL, flush=True)
    preflight = (dev_preflight(bundle, workers) if preflight_log is None
                 else recorded_preflight(preflight_log, bundle, workers))
    if preflight_log is not None:
        print(f"{REHEARSAL_LABEL}: accepted completed DEV preflight at {workers} workers from {preflight_log}",
              flush=True)
    panels = load_panels()
    attack = list(registered_indices(panels, "selection"))[:16]
    clean = list(registered_indices(panels, "clean_cap"))[:32]
    smoke = [row["index"] for row in panels["smoke"]]
    check_commitment(bundle["interval_commitment"])
    verify_roster_seeds(attack, clean, sorted(set(registered_dev(panels)) - set(attack + clean)))
    scratch = OUT / "rehearsal_h3"
    folder = scratch / f"run-{time_ns()}"
    folder.mkdir(parents=True)
    blind, manifest, adaptive, seal = rehearsal_suite(folder)
    ledger = folder / "rehearsal_ledger.jsonl"

    def load_blind(spec, indices):
        return load_blind_suite(blind, spec, indices)

    args = (commit, workers, folder, ledger, manifest, load_blind, adaptive, seal, attack, clean, smoke)
    try:
        run_gated(*args, rehearsal=True, inject_abort=True)
    except InjectedPrescoringAbort:
        print(f"{REHEARSAL_LABEL}: injected prescoring exception recorded", flush=True)
    else:
        raise GateError("Rehearsal did not abort before scoring on the first attempt")
    result = run_gated(*args, rehearsal=True)
    try:
        claim(ledger, commit, label=REHEARSAL_LABEL)
    except GateError:
        result["rehearsal_checks"]["third_claim"] = "refused"
    else:
        raise GateError("H3 ledger allowed a third rehearsal attempt")
    result.update(dev_preflight_seconds=preflight["elapsed_seconds"], elapsed_seconds=perf_counter() - began,
                  workers=workers, projected_test_seconds=project_runtime(result["timings_seconds"],
                                                                         preflight["elapsed_seconds"]))
    if preflight_log is not None:
        result["dev_preflight_log"] = str(preflight_log)
    save_json(scratch / "latest_timing.json", result)
    return result


def run_test(commit, bundle, workers):
    """The only route to files in the real sealed directory."""
    from e2e3_design import allocation, guard, LIBRARIES, seed_for
    from h3_dev_sweep import load_panels
    from sim3r2_dev_run import seed_namespace_check

    guard()
    timing = OUT / "rehearsal_h3" / "latest_timing.json"
    if timing.is_file():
        estimate = read_json(timing)
        print(f"H3 TEST projected wall time: {estimate['projected_test_seconds'] / 60:.1f} minutes "
              f"from the DEV rehearsal at {estimate['workers']} workers (requested {workers})", flush=True)
    else:
        # Rehearsal timings are operational metadata, not another authorization gate.
        archive = decode(committed(RESCORE, RESCORE_SUMMARY))["arms"]
        wall = sum(archive[arm]["wall_seconds"] for arm in ARMS)
        print(f"H3 TEST projected wall time: {wall * 5 / 60:.1f} minutes from archived DEV timing", flush=True)
    preflight = dev_preflight(bundle, workers)
    print(f"H3 TEST: DEV preflight matched in {preflight['elapsed_seconds']:.1f} s", flush=True)
    check_commitment(bundle["interval_commitment"])
    attack, clean = (range(*bounds) for bounds in TEST_INTERVAL.values())
    panels = load_panels()
    historical = {row["seed"] for library in allocation(400).values() for rows in library.values() for row in rows}
    historical.update(seed_for(library, index) for library in (*LIBRARIES, "dev") for index in range(1, 12_001))
    verify_roster_seeds(attack, clean, registered_dev(panels), historical)
    seed_namespace_check({seed_for("dev", index) for panel in (attack, clean) for index in panel})
    verify_committed_outputs(commit, attack, clean)
    print("H3 TEST: interval commitment, roster seed separation and committed outputs verified", flush=True)
    adaptive = REDTEAM / "adaptive"
    seal = verify_adaptive_seal(adaptive, lambda path, data, sources:
                                git_adaptive_revision(commit, bundle, path, data, sources))

    def load_blind(manifest, smoke):
        return load_blind_suite(REDTEAM / "sealed", manifest, smoke)

    return run_gated(commit, workers, OUT, OUT / "test_ledger.jsonl", read_json(MANIFEST), load_blind,
                     adaptive, seal, attack, clean, [row["index"] for row in panels["smoke"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    commands.add_parser("freeze-prepare")
    dry = commands.add_parser("dev-preflight")
    dry.add_argument("--working-tree", action="store_true")
    for mode in ("rehearse", "test"):
        commands.add_parser(mode)
    commands.choices["rehearse"].add_argument("--dev-preflight-log", type=Path,
                                             help="use a completed dry DEV replay at the same worker count")
    for mode in ("dev-preflight", "rehearse", "test"):
        commands.choices[mode].add_argument("--workers", type=int, choices=range(1, 62), default=16,
                                           metavar="N")
    args = parser.parse_args()
    try:
        ensure_environment()
        setup_imports()
        if args.mode == "freeze-prepare":
            freeze_prepare()
            return
        protect_dev_access(permit_h3_sealed=args.mode == "test")
        commit, bundle = verify_freeze(working_tree=args.mode == "rehearse" or getattr(args, "working_tree", False))
        if args.mode == "dev-preflight":
            result = dev_preflight(bundle, args.workers)
        elif args.mode == "rehearse":
            result = rehearse(commit, bundle, args.workers, args.dev_preflight_log)
        else:
            result = run_test(commit, bundle, args.workers)
        print(json.dumps(result, indent=2, allow_nan=False), flush=True)
    except (GateError, subprocess.CalledProcessError, OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(1, f"H3 stopped: {exc}\n")


if __name__ == "__main__":
    main()
