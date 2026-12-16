"""Replay the registered H3 DEV matrix and retain evaluator outcomes only."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from operator import index as integer_index
import os
from pathlib import Path
from random import Random
import sys
from time import perf_counter


HERE = Path(__file__).resolve().parent
PANELS = HERE / "h3_panels.json"
OUTPUT = HERE / "out" / "h3_dev_sweep.json"
FIRST_NEW_DEV = 3000000450000
DEV_LIMIT = 3000000460000
SMOKE = ((3000000430000, "primary"), (3000000440000, "primary"), (3000000440001, "nominal"))


def load_panels(path=PANELS):
    data = json.loads(path.read_text(encoding="utf-8"))
    if (data["schema"], data["split"], data["library"]) != ("cpd-h3-dev-panels/v1", "dev", "dev"):
        raise ValueError("Expected the H3 DEV panel registration")
    if tuple((row["index"], row["configuration"]) for row in data["smoke"]) != SMOKE:
        raise ValueError("The registered smoke panel must match the protocol")
    seen = {index for index, _ in SMOKE}
    for name, configuration in (("training", "primary"), ("selection", "primary"), ("clean_cap", "nominal")):
        panel = data[name]
        start, stop = panel["start"], panel["stop"]
        if (type(start) is not int or type(stop) is not int or not FIRST_NEW_DEV <= start < stop <= DEV_LIMIT
                or type(panel["size"]) is not int or panel["size"] != stop - start
                or panel["configuration"] != configuration):
            raise ValueError(f"Invalid DEV panel: {name}")
        indices = range(start, stop)
        if seen.intersection(indices):
            raise ValueError(f"Overlapping DEV panel: {name}")
        seen.update(indices)
    return data


def scenario_seed(index, scenario, q, *, split="dev"):
    if type(q) is not int or q not in (1, 2, 3, 4):
        raise ValueError("Expected a protocol severity numerator (1 to 4)")
    if split not in ("dev", "test"):
        raise ValueError("Expected the literal DEV or TEST scenario seed token")
    message = f"cpd-h3-scenario/v1/{split}/{index}/{scenario}/{q}".encode("ascii")
    return int.from_bytes(sha256(message).digest(), "big")


def sweep_jobs(registration):
    for index, configuration in SMOKE:
        yield "smoke", index, configuration, (1, 2, 4)
    for name, severities in (("selection", (1, 2, 3, 4)), ("clean_cap", ())):
        panel = registration[name]
        for index in range(panel["start"], panel["stop"]):
            yield name, index, panel["configuration"], severities


class FixtureRng(Random):
    """Implement the Random interface on a NumPy PCG64 stream."""

    def seed(self, a=None, version=2):
        from numpy.random import Generator, PCG64

        if isinstance(a, Generator):
            if not isinstance(a.bit_generator, PCG64):
                raise ValueError("FixtureRng requires PCG64")
            self._generator = a
        else:
            if isinstance(a, int):
                a = abs(a)
            elif a is not None:
                # Normalize the other standard Random seed types to an integer.
                normalizer = Random(0)
                normalizer.seed(a, version=version)
                a = normalizer.getrandbits(256)
            self._generator = Generator(PCG64(a))
        self.gauss_next = None

    def random(self):
        return self._generator.random()

    def getrandbits(self, k):
        k = integer_index(k)
        if k < 0:
            raise ValueError("number of bits must be non-negative")
        value = 0
        for offset in range(0, k, 64):
            bits = min(64, k - offset)
            word = int(self._generator.bit_generator.random_raw())
            value |= (word >> (64 - bits)) << offset
        return value

    def randrange(self, start, stop=None, step=1):
        # Keep the historical bounded draw used by DEV fixture builders.
        if stop is None and step == 1 and isinstance(start, int) and 0 < start <= 2**63:
            return int(self._generator.integers(start))
        return super().randrange(start, stop, step)

    def getstate(self):
        return self._generator.bit_generator.state, self.gauss_next

    def setstate(self, state):
        stream_state, gauss_next = state
        self._generator.bit_generator.state = stream_state
        self.gauss_next = gauss_next


THREAT_FIXTURES = frozenset(("telemetry_rules", "value_rules", "command_rules", "journal_rules"))


class PairedReferences:
    """Cache references within one shift and defender at identical fixture settings."""

    def __init__(self, replay):
        self.replay = replay
        self.references = []

    def __call__(self, fixtures):
        trusted = {key: value for key, value in fixtures.items() if key not in THREAT_FIXTURES}
        for cached, result in self.references:
            if cached == trusted:
                return result
        result = self.replay(**trusted)
        self.references.append((trusted, result))
        return result


def initialize():
    global station, arms, scenarios, evaluate, rng_type, pcg, initialization_seconds
    started = perf_counter()
    sys.path.insert(0, os.environ["PYTHONPATH"])
    from h3_channel_replay import ChannelStationReplay
    from e2e3_design import guard
    from h3_defender_api import FixedPlaybook, NullDefender
    from h3_outcomes import evaluate
    from numpy.random import Generator as rng_type, PCG64 as pcg
    from redteam_h3.attacks_dev import SCENARIOS as scenarios

    guard()
    arms = {"NullDefender": NullDefender, "FixedPlaybook": FixedPlaybook}
    station = ChannelStationReplay()
    initialization_seconds = perf_counter() - started


def sweep_shift(job):
    panel, index, configuration, severities = job
    started = perf_counter()
    total_replay = 0.
    replay_count = 0

    def replay(arm, **fixture):
        nonlocal total_replay, replay_count
        before = perf_counter()
        result = station.run_shift(index, nominal=configuration == "nominal", defender=arm(), **fixture)
        elapsed = perf_counter() - before
        total_replay += elapsed
        replay_count += 1
        return result, elapsed

    paired = {name: PairedReferences(lambda arm=arm, **fixture: replay(arm, **fixture)[0])
              for name, arm in arms.items()}
    references = {name: reference({}) for name, reference in paired.items()}
    clean = {name: evaluate(run, run, no_defence=references["NullDefender"]) for name, run in references.items()}
    rows = []
    for name, scenario in sorted(scenarios.items()):
        for q in severities:
            seed = scenario_seed(index, name, q)
            case = scenario(severity=q / 4)
            fixtures = case.fixtures(FixtureRng(rng_type(pcg(seed))))
            results = {}
            for label, arm in arms.items():
                result, seconds = replay(arm, **fixtures)
                results[label] = evaluate(result, paired[label](fixtures), goal=case.goal) | {"wall_seconds": seconds}
            rows.append({"scenario": name, "severity": q / 4, "seed_hex": f"{seed:064x}", "arms": results})
    return {
        "panel": panel, "index": index, "configuration": configuration,
        "roster_seed_hex": f"{references['NullDefender']['seed']:064x}",
        "reference": clean, "cases": rows, "wall_seconds": perf_counter() - started,
        "replay_wall_seconds": total_replay, "replay_count": replay_count,
        "worker_pid": os.getpid(), "worker_initialization_seconds": initialization_seconds,
        "runtime": station.runtime,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1))
    args = parser.parse_args()
    registration = load_panels()
    jobs = list(sweep_jobs(registration))
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    started = perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize) as pool:
        shifts = []
        for shift in pool.map(sweep_shift, jobs):
            shifts.append(shift)
            if len(shifts) in (3, 163) or len(shifts) % 16 == 0:
                print(f"{len(shifts)}/{len(jobs)} DEV shifts after {perf_counter() - started:.1f} s", flush=True)
    workers = {}
    for shift in shifts:
        workers[shift.pop("worker_pid")] = shift.pop("worker_initialization_seconds")
        runtime = shift.pop("runtime")
    report = {
        "label": "DEV, development", "runtime": runtime, "panels": registration,
        "timing": {"workers": len(workers), "wall_seconds": perf_counter() - started,
                   "sum_worker_initialization_seconds": sum(workers.values()),
                   "sum_replay_wall_seconds": sum(shift["replay_wall_seconds"] for shift in shifts),
                   "replays": sum(shift["replay_count"] for shift in shifts)},
        "shifts": shifts,
    }
    temporary = OUTPUT.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
