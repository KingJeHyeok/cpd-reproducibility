"""Replay stored H3 LLM latencies and audit transition windows on the DEV panels."""

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from functools import partial, wraps
from hashlib import sha256
import os
import sys
from time import perf_counter
from unittest.mock import patch

import h3_llm_dev as llm
from h3_outcomes import _physical


OUTPUT = llm.replay.OUT / "h3_llm_latency_audit_dev.json"


class AuditedDefender(llm.LLMDefender):
    def __init__(self, config, table, **options):
        self.batch_events = []
        super().__init__(config, table, batch_events=self.batch_events, **options)


def initialize():
    llm.replay.initialize()
    import h3_channel_replay as channels
    from h3_supervision import Supervision
    from sim3r2_adapters_fix import GuardedStation

    station_channels = channels.station_channels

    @contextmanager
    def enable_recording(commands, network, values, journal_rules, trace, defender, *options):
        if isinstance(defender, AuditedDefender):
            trace["latency_transitions"] = []
        with station_channels(commands, network, values, journal_rules, trace, defender, *options):
            yield

    def record(station, kind, **data):
        if (rows := station._trace.get("latency_transitions")) is not None:
            rows.append((station.time, kind, data))

    def capture(original):
        @wraps(original)
        def wrapped(self, kind, **data):
            result = original(self, kind, **data)
            if kind in {"rest_truth", "reread_truth"}:
                record(self, "assessment_gate", pack=data["pack"], landing=data["landing"])
            elif kind == "action" and data["status"] == "executed":
                action = data["action"]
                name = {"charge": "charge_start", "release_from_quarantine": "quarantine_release"}.get(action, action)
                record(self, name, **data["args"])
            elif kind == "event" and data["event"]["kind"] in {"charge_complete", "landing", "rest_complete"}:
                event = data["event"]
                record(self, event["kind"], pack=event["pack"])
            return result
        return wrapped

    def operator(original):
        @wraps(original)
        def wrapped(self, event):
            result = original(self, event)
            if event["kind"] == "operator_command":
                record(self, "operator_command", sequence=event["sequence"], pack=event["pack"],
                       command=event["command"], status=result["status"])
            return result
        return wrapped

    def gate(original):
        @wraps(original)
        def wrapped(self, *args):
            result = original(self, *args)
            record(self, "dispatch_gate", packs=args or tuple(result))
            return result
        return wrapped

    patch.object(channels, "station_channels", enable_recording).start()
    patch.object(GuardedStation, "capture", capture(GuardedStation.capture)).start()
    patch.object(Supervision, "_station_event", operator(Supervision._station_event)).start()
    for method in ("dispatch_gate", "dispatch_candidates"):
        patch.object(Supervision, method, gate(getattr(Supervision, method))).start()


def audit_shift(shift, reference, defender, score):
    trace = shift["trace"]
    transitions = list(trace["latency_transitions"])
    transitions.extend((row["t"], "independent_read", {"pack": row["pack"]})
                       for row in trace["independent_measurements"])
    transitions.extend((row["t"], "quarantine", {"pack": row["pack"]})
                       for row in trace["truth_records"] if row["kind"] == "quarantine")
    transitions.sort(key=lambda row: row[0])
    times = [row[0] for row in transitions]
    queued = {event[1]: event[2:] for event in defender.batch_events if event[0] == "queued"}
    releases = {event[1]: event[2] for event in defender.batch_events if event[0] == "released"}
    if releases.keys() - queued.keys() or len(queued) + len(releases) != len(defender.batch_events):
        raise ValueError("Inconsistent batch instrumentation")

    contexts = defaultdict(Counter)
    intersections = []
    for ordinal, (context, queued_at, due, actions) in queued.items():
        counts = contexts[context]
        counts["batches"] += 1
        release = releases.get(ordinal)
        counts["released" if release is not None else "unreleased"] += 1
        if not queued_at < due or (release is not None and release < due):
            raise ValueError("Impossible deferral interval")
        first = bisect_right(times, due)
        stop = len(times) if release is None else bisect_left(times, release, lo=first)
        if first < stop:
            intersections.append(dict(context=context, ordinal=ordinal, due=due, release=release,
                                      actions=[(a.kind, a.pack, a.channel, a.minutes, a.sequence) for a in actions],
                                      transitions=transitions[first:stop]))
    induced = _physical(trace)[2] - _physical(reference["trace"])[2]
    if len(induced) != score[llm.UNSAFE]:
        raise ValueError("Induced unsafe mission identities do not match the registered scorer")
    return dict(contexts=contexts, recorded_kinds=Counter(row[1] for row in transitions),
                intersections=intersections, induced_missions=sorted(induced))


def same_as_original(score, stored):
    for key in ("successes", "attacked_runs", llm.UNSAFE, "false_interventions_per_clean_shift",
                "additional_misses_per_clean_shift", "clean_caps_pass", "table_sha256"):
        if score[key] != stored[key]:
            raise ValueError(f"Instrumented replay differs from original on {key}")
    for panel in (*llm.PANELS, "combined"):
        for key, value in score["timing"][panel].items():
            if key not in {"d3_elapsed_ns", "mean_screened_decision_us"} and value != stored["timing"][panel][key]:
                raise ValueError(f"Instrumented replay differs from original on {panel} {key}")


def summarize_panel(rows):
    contexts = defaultdict(Counter)
    kinds = Counter()
    intersections = []
    for index, row in rows:
        audit = row["deferral_audit"]
        for context, counts in audit["contexts"].items():
            contexts[context].update(counts)
        kinds.update(audit["recorded_kinds"])
        if audit["intersections"]:
            intersections.append(dict(index=index, scenario=row.get("scenario"), severity=row.get("severity"),
                                      attacker_success=row["attacker_success"],
                                      induced_missions=audit["induced_missions"], batches=audit["intersections"]))
    return dict(contexts=contexts, recorded_kinds=kinds, intersections=intersections,
                totals=sum(contexts.values(), Counter()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=min(16, os.cpu_count() or 1))
    args = parser.parse_args()
    sys.path[:0] = [os.environ["PYTHONPATH"], str(llm.replay.HERE.parent)]
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    from numpy.random import Generator, PCG64

    started = perf_counter()
    runtime = llm.rl_runtime()
    registration, config = llm.load_panels(), llm.rule_config()
    original = llm.load(llm.DETAIL)
    if original["panels"] != registration:
        raise ValueError("Stored LLM latency run uses different panels")
    size = registration["clean_cap"]["size"]
    draws = Generator(PCG64(llm.SEED)).integers(size, size=(20_000, size))
    worker = partial(llm.evaluate_shift, defender_factory=AuditedDefender, audit=audit_shift)
    results = {}
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize) as pool:
        for name in llm.VARIANTS:
            before = perf_counter()
            path = llm.replay.FROZEN / f"h3_llm_table_{name}.json"
            digest = sha256(path.read_bytes()).hexdigest()
            run = llm.run_arm(pool, registration, config, llm.load_table(path, name), name, worker=worker)
            score = llm.score_arm(run, draws) | {"table_sha256": digest}
            same_as_original(score, original["candidates"][name])
            panels = dict(selection=summarize_panel((row["index"], case) for row in run["selection"]
                                                     for case in row["cases"]),
                          clean_cap=summarize_panel((row["index"], row["clean"]) for row in run["clean_cap"]))
            results[name] = dict(panels=panels, wall_seconds=perf_counter() - before, table_sha256=digest)
            for panel, result in panels.items():
                print(name, panel, dict(result["totals"]),
                      sum(len(row["batches"]) for row in result["intersections"]), "intersecting batches", flush=True)
    runtime.update(workers=args.workers, evaluation_wall_seconds=perf_counter() - started)
    llm.replay.write_json(OUTPUT, dict(label="DEV, post hoc diagnostic; not confirmatory", runtime=runtime,
                                      panels=registration, candidates=results))


if __name__ == "__main__":
    main()
