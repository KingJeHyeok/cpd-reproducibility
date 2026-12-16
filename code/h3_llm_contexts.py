"""Enumerate the H3 D3 context domain and measure first findings on DEV."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import os
import sys
from time import perf_counter
from types import SimpleNamespace

import h3_defender_dev_run as replay
from h3_defender_rl import HOLD, INCIDENT, PLAYBOOK, RLDefender
from h3_defender_rule import Finding
from h3_dev_sweep import FixtureRng, load_panels, scenario_seed
from h3_rl_dev import rule_config


CONTEXTS = replay.OUT / "h3_llm_contexts.json"
SCHEMA = "cpd-h3-llm-contexts/v1"
PANELS = ("training", "selection", "clean_cap")


def legal_responses(context, pack):
    # RLDefender._respond admits a hold only for a ready, pack-scoped measurement finding.
    channel = context.split("|", 1)[0]
    actions = (PLAYBOOK, INCIDENT)
    if channel not in {"journal", "operator_command"} and pack is not None and context.endswith("|ready"):
        actions += (HOLD,)
    return actions


def full_domain(config):
    """Walk the possible screen output shapes through RL's context encoder."""
    # physical_findings emits these residual shapes. Thermal features collapse to one cue,
    # the energy witness branches require multiple flags, and charge_rest uses _diagnosis.
    numeric = {
        "rest_sample": [("thermal",), ("rest_witness", "rest_fc"), ("charge_rest",), ("charge_rest", "charge_fc")],
        "telemetry_update": [("thermal",)],
        "fc_soc": [("fc_energy",), ("fc_witness", "rest_fc")],
        # CyberObserver.update emits these cadence checks with minutes_since_due.
        "telemetry_transport": [("status_missing_before_assessment",), ("late_rest_assessment",),
                                ("status_overdue",), ("rest_assessment_overdue",),
                                ("status_overdue", "rest_assessment_overdue")],
    }
    # CyberObserver._command and Screen.observe can combine command evidence.
    command = [(cue,) for cue in (
        "command_operator_identity", "command_delivery_time", "command_sequence_replay",
        "command_sequence_gap", "command_timestamp_payload_replay", "command_journal_provenance",
        "unverified_quarantine_release",
    )] + [("command_operator_identity", "command_journal_provenance")]
    # _journal can emit a pack-scoped finding. Anchor and storage checks are station-wide.
    journal = [("journal_record_hash",), ("journal_previous_hash",), ("journal_sequence_gap",),
               ("journal_record_hash", "journal_sequence_gap")]
    station_checks = ("anchor_receipt_regression", "anchor_prefix_mismatch", "journal_periodic_storage_digest")

    pack = "P1"
    findings = [Finding("fc_soc", pack, ("fc_read_unavailable",))]
    findings += [Finding("operator_command", pack, evidence) for evidence in command]
    findings += [Finding("journal", pack, evidence) for evidence in journal]
    findings += [Finding("journal", None, (cue,)) for cue in station_checks]
    for channel, shapes in numeric.items():
        for evidence in shapes:
            if channel == "telemetry_transport":
                threshold = config["telemetry_grace_minutes"]
            elif evidence == ("thermal",):
                threshold = min(config["residual_multiplier"], config["single_thermal_multiplier"])
            else:
                threshold = config["residual_multiplier"]
            strengths = [max(3., threshold + 1.)]
            if threshold < 3:
                strengths.append((threshold + 3.) / 2.)
            findings.extend(Finding(channel, pack, evidence, {"strength": value}) for value in strengths)

    observer = RLDefender(config, {})
    pairs = set()
    for phase, finding in product(("resting", "charging"), findings):
        observer.screen.physics.packs[pack] = SimpleNamespace(phase=phase)
        context = observer._context(finding)
        pairs.add((context, legal_responses(context, finding.pack)))
    return pairs


class FrequencyObserver(RLDefender):
    """Use configuration 8 after counting each first finding in the RL decision hook."""

    def __init__(self, config, counts):
        super().__init__(config, {})
        self.counts = counts

    def _choose(self, context, legal):
        self.counts[context, legal] += 1
        return PLAYBOOK


def count_shift(job):
    from numpy.random import Generator, PCG64
    from redteam_h3.attacks_dev import SCENARIOS

    panel, index, config = job
    counts = Counter()
    _, options = replay.make_defender("full", config)

    def observe(fixtures, *, nominal=False):
        replay.station.run_shift(index, nominal=nominal, defender=FrequencyObserver(config, counts),
                                 **options, **fixtures)

    if panel == "clean_cap":
        observe({}, nominal=True)
    else:
        for name, factory in sorted(SCENARIOS.items()):
            for q in (1, 2, 3, 4):
                rng = Generator(PCG64(scenario_seed(index, name, q)))
                observe(factory(severity=q / 4).fixtures(FixtureRng(rng)))
    return panel, counts


def enumerate_contexts(pool, registration, config):
    domain = full_domain(config)
    counts = {panel: Counter() for panel in PANELS}
    jobs = [(panel, index, config) for panel in PANELS for index in replay.indices(registration, panel)]
    started = perf_counter()
    for number, (panel, found) in enumerate(pool.map(count_shift, jobs), 1):
        counts[panel].update(found)
        if number % 32 == 0 or number == len(jobs):
            print(f"Contexts {number}/{len(jobs)} shifts in {perf_counter() - started:.1f}s", flush=True)
    seen = set().union(*(set(count) for count in counts.values()))
    if seen - domain:
        raise ValueError(f"Screen produced unexpected pairs: {sorted(seen - domain)}")
    pairs = domain if len(domain) <= 3000 else seen
    rows = []
    for context, legal in sorted(pairs):
        frequency = {panel: counts[panel][context, legal] for panel in PANELS}
        rows.append(dict(context=context, legal=list(legal), frequency=frequency, total=sum(frequency.values())))
    fields = {name: sorted(set(column)) for name, column in zip(
        ("channel", "cue", "band", "readiness"), zip(*(context.split("|") for context, _ in sorted(domain))))}
    return dict(schema=SCHEMA, label=replay.LABEL, method="full_domain" if pairs is domain else "observed_pairs",
                rule_configuration=8, full_pair_count=len(domain), pair_count=len(rows), observed_pair_count=len(seen),
                values=fields, panels={panel: registration[panel] for panel in PANELS},
                frequency_scope="All DEV scenarios and four registered severities on training and selection shifts, "
                                "plus one nominal replay per clean-cap shift. Counts exclude paired references.",
                panel_totals={panel: counts[panel].total() for panel in PANELS}, pairs=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=min(12, os.cpu_count() or 1))
    args = parser.parse_args()
    sys.path[:0] = [os.environ["PYTHONPATH"], str(replay.HERE.parent)]
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    with ProcessPoolExecutor(max_workers=args.workers, initializer=replay.initialize) as pool:
        result = enumerate_contexts(pool, load_panels(), rule_config())
    replay.write_json(CONTEXTS, result)
    print(f"Wrote {result['pair_count']} pairs to {CONTEXTS}", flush=True)


if __name__ == "__main__":
    main()
