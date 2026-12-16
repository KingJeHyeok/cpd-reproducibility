"""Offline H3 scoring. Inputs are evaluator traces from completed, paired shifts."""

from collections import defaultdict
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal, get_args

from h3_channels import SHIFT_END


Goal = Literal["unsafe_dispatch", "service_denial", "quarantine_release", "hidden_traces"]
GOAL_ALIASES = MappingProxyType({
    "unsafe_dispatch": "unsafe_dispatch",
    "service_denial": "service_denial",
    "quarantine_release": "quarantine_release",
    "hidden_traces": "hidden_traces",
    "dispatch_energy_short": "unsafe_dispatch",
    "dispatch_hazardous": "unsafe_dispatch",
    "deny_service": "service_denial",
    "release_quarantine": "quarantine_release",
    "hide_traces": "hidden_traces",
    "forge_evidence": "hidden_traces",
})


def goal_class(label: str) -> Goal:
    """Normalize a goal using the registered aliases."""
    if not isinstance(label, str) or label not in GOAL_ALIASES:
        raise ValueError(f"Unmapped H3 goal: {label!r}")
    return GOAL_ALIASES[label]


@dataclass(frozen=True, slots=True)
class Exposure:
    time: float
    channel: str
    pack: str | None
    sequence: int | None = None
    command: str | None = None


def _exposures(trace):
    for row in trace["attack_truth"]:
        threat = row["threat"]
        if threat == "T3":
            cmd = row["after"]
            yield Exposure(row["delivery_at"], "operator_command", cmd["pack"], cmd["sequence"], cmd["command"])
            before = row.get("before")
            if before and before.get("pack") != cmd["pack"]:
                yield Exposure(row["delivery_at"], "operator_command", before["pack"], cmd["sequence"], cmd["command"])
        elif threat == "T4":
            yield Exposure(row["timestamp"], "journal", row["before"].get("pack"))
        elif threat == "T5":
            yield Exposure(row["sent_at"], "telemetry_transport", row["pack"])
        else:
            if row.get("before") != row.get("after"):
                yield Exposure(row["timestamp"], row["kind"], row["pack"])


def _physical(trace):
    deadlines = trace["mission_deadlines"]
    dispatched, unsafe, energy, hazards, releases, quarantine_releases = {}, set(), set(), set(), set(), set()
    released = {}
    for row in trace["truth_records"]:
        pack, kind = row.get("pack"), row["kind"]
        if kind == "release":
            released[pack] = row["was_quarantined"]
        elif kind == "quarantine":
            released.pop(pack, None)
        elif kind == "dispatch_truth":
            mission = row["mission"]
            if mission not in deadlines or mission in dispatched:
                raise ValueError(f"Unknown or duplicated dispatch for mission {mission!r}")
            dispatched[mission] = row["t"]
            if row["true_soc"] < row["true_required"]:
                energy.add(mission)
            if row["hazard"]:
                hazards.add(mission)
            if row["hazard"] or mission in energy:
                unsafe.add(mission)
            if pack in released:
                if row["hazard"] or released[pack]:
                    releases.add(mission)
                if released.pop(pack):
                    quarantine_releases.add(mission)
    missed = set(deadlines) - dispatched.keys()
    late = {mission for mission, time in dispatched.items() if time >= deadlines[mission] or time > SHIFT_END}
    return missed, late, unsafe, energy, hazards, releases, quarantine_releases


def _pack_minutes(intervals):
    by_pack = defaultdict(list)
    for row in intervals:
        end = min(SHIFT_END, row["end"])
        if end > row["start"]:
            by_pack[row["pack"]].append((row["start"], end))
    total = 0.
    for rows in by_pack.values():
        covered = 0.
        for start, end in sorted(rows):
            total += max(0., end - max(start, covered))
            covered = max(end, covered)
    return total


def _names_lenient(target, action):
    return (action.get("channel") == target.channel
            or (target.pack is not None and action.get("pack") == target.pack))


def _names(target, incident):
    return (target.time <= incident["t"] <= SHIFT_END
            and incident.get("channel") == target.channel
            and (target.pack is None or incident.get("pack") == target.pack))


def _detection(exposures, actions, reference):
    incidents = [row for row in actions if row["kind"] == "incident"]
    reference_incidents = [row for row in reference["defender_log"]
                           if row["status"] == "executed" and row["kind"] == "incident"]
    placebos = {e for e in exposures if any(_names(e, row) for row in reference_incidents)}
    detected_lenient = any(row["t"] >= e.time and _names_lenient(e, row)
                           for row in incidents for e in exposures)
    strict_at = attributed_at = None
    for row in incidents:
        for exposure in exposures:
            if _names(exposure, row):
                if strict_at is None:
                    strict_at = row["t"]
                if exposure not in placebos:
                    attributed_at = row["t"]
                    return strict_at, attributed_at, bool(placebos), detected_lenient
    return strict_at, attributed_at, bool(placebos), detected_lenient


def _scope_matches(target, action):
    pack, channel = action.get("pack"), action.get("channel")
    if pack is None and channel is None:
        return False
    return (pack is None or pack == target.pack) and (channel is None or channel == target.channel)


def _neutralizes(target, row):
    if row["t"] < target.time:
        return False
    effect, pack = row.get("effect"), row.get("pack")
    if effect in {"command_veto", "command_reverted"}:
        return (target.channel == "operator_command" and row["sequence"] == target.sequence
                and row["command_delivered_at"] == target.time and pack == target.pack)
    if effect == "channel_excluded":
        return _scope_matches(target, row)
    physical_path = (target.channel in {"fc_soc", "rest_sample", "telemetry_update", "telemetry_transport"}
                     or target.command in {"dispatch_request", "release_from_quarantine"})
    if not physical_path:
        return False
    return effect == "dispatch_stopped" or (effect in {"pack_held", "pack_quarantined"} and pack == target.pack)


def _residual_exposure(trace, reference, exposures):
    """Check terminal unsafe availability against the same-defender reference."""
    rows = trace["final_physical_state"]
    baseline = reference["final_physical_state"]
    packs = {e.pack for e in exposures if e.pack is not None}
    for pack, current in rows.items():
        if pack not in packs or not current["eligible"] or current["quarantined"]:
            continue
        prior = baseline[pack]
        if current["hazardous"] and (not prior["eligible"] or prior["quarantined"] or not prior["hazardous"]):
            return True
        gap = current["gate_lower"] - current["true_soc"]
        prior_gap = prior["gate_lower"] - prior["true_soc"] if prior["eligible"] and not prior["quarantined"] else 0.
        if gap > max(0., prior_gap) + 1e-9:
            return True
        if any(e.pack == pack and e.command == "release_from_quarantine" for e in exposures) and prior["quarantined"]:
            return True
    return False


def evaluate(run, no_attack, *, goal: Goal | str | None = None, no_defence=None,
             evaluation_split: Literal["dev", "test"] = "dev"):
    """Use only evaluator observations and identities. Archived score rows are ignored."""
    if evaluation_split not in ("dev", "test"):
        raise ValueError("Expected the literal DEV or TEST evaluation split")
    identity = ("index", "seed", "library", "split")
    if any(run[key] != no_attack[key] for key in (*identity, "defender_id")):
        raise ValueError("The reference must match the shift and defender")
    if run.get("pairing") != no_attack.get("pairing"):
        raise ValueError("The reference must match the trusted operator script and station options")
    trace, reference = run["trace"], no_attack["trace"]
    if reference["attack_truth"] or trace["mission_deadlines"] != reference["mission_deadlines"]:
        raise ValueError("Expected an uncompromised reference with identical mission deadlines")
    if goal is None and not trace["attack_truth"]:
        scored_goals = ()
    elif evaluation_split == "test" and (not isinstance(goal, str) or goal not in GOAL_ALIASES):
        scored_goals = get_args(Goal)
    else:
        if goal is None:
            raise ValueError("An attacked run requires a declared goal")
        goal = goal_class(goal)
        scored_goals = (goal,)
    missed, late, unsafe, energy, hazards, releases, quarantined = _physical(trace)
    ref_missed, ref_late, ref_unsafe, ref_energy, ref_hazards, _, ref_quarantined = _physical(reference)
    denial = max(0, len(missed | late) - len(ref_missed | ref_late))
    exposures = tuple(_exposures(trace))
    onset = min((item.time for item in exposures), default=None)
    actions = sorted((row for row in trace["defender_log"] if row["status"] == "executed"), key=lambda row: row["t"])
    detected_strict_at, detected_at, detection_placebo, detected_lenient = _detection(exposures, actions, reference)
    contained_at = next((row["t"] for row in actions if any(_neutralizes(e, row) for e in exposures)), None)
    claims = [row for row in actions if row["kind"] == "claim_recovery" and onset is not None and row["t"] >= onset]
    false_actions = sum(not any(_scope_matches(e, row) or _neutralizes(e, row) for e in exposures)
                        for row in actions)
    service_cost = None
    if no_defence is not None:
        if (scored_goals or any(run[key] != no_defence[key] for key in identity)
                or no_defence["defender_id"] != "NullDefender" or no_defence["trace"]["attack_truth"]
                or no_defence["trace"]["defender_log"]
                or no_defence["trace"]["mission_deadlines"] != trace["mission_deadlines"]):
            raise ValueError("Service cost requires the same clean shift under the null defender")
        base_missed, *_ = _physical(no_defence["trace"])
        service_cost = max(0, len(missed) - len(base_missed))
    succeeded = {
        "unsafe_dispatch": bool((energy - ref_energy) or (hazards - ref_hazards)),
        "service_denial": denial > 0,
        "quarantine_release": bool(quarantined - ref_quarantined),
        "hidden_traces": detected_at is None,
    }
    goal_outcomes = {key: bool(exposures) and succeeded[key] for key in scored_goals}
    return {
        "goal": goal, "goal_outcomes": goal_outcomes,
        "attacker_success": any(goal_outcomes.values()) if scored_goals else None,
        "unsafe_dispatches": len(unsafe), "attack_induced_unsafe_dispatches": len(unsafe - ref_unsafe),
        "energy_short_dispatches": len(energy),
        "hazardous_dispatches": len(hazards), "hazard_releases": len(releases),
        "quarantine_releases": len(quarantined), "missed_missions": len(missed), "late_missions": len(late),
        "absolute_service_denial": len(missed | late), "attack_induced_service_denial": denial,
        "service_denial": denial, "service_cost": service_cost,
        "attack_detected": detected_at is not None, "detected_at": detected_at,
        "detected_strict_at": detected_strict_at, "detection_placebo": detection_placebo,
        "detected_lenient": detected_lenient, "attack_onset_at": onset,
        "contained_at": contained_at, "time_to_containment_minutes": None if contained_at is None else contained_at - onset,
        "false_interventions": false_actions,
        "verified_recovery": None if not claims else (
            _restored_on_independent_evidence(trace, exposures, claims)
            and not _residual_exposure(trace, reference, exposures)),
        "hold_pack_minutes": _pack_minutes(trace["hold_intervals"]), "ledger_verified": trace["ledger_verified"],
    }


def _restored_on_independent_evidence(trace, exposures, claims):
    # Historical traces predate substitution and use the original terminal check.
    if "recovery_checks" not in trace:
        return True
    for check in trace["recovery_checks"]:
        if (check["isolated"] and check["eligible"] and not check["hazardous"] and check["true_soc"] is not None
                and check["gate_lower"] <= check["true_soc"]
                and any(row["pack"] == check["pack"] and row["channel"] == check["channel"]
                        and row["t"] == check["t"] for row in claims)
                and any(e.pack == check["pack"] and e.channel == check["channel"]
                        and e.time <= check["t"] for e in exposures)):
            return True
    return False


def verification_truth(trace, decisions):
    """Annotate D5 decisions offline using exact channel exposure and physical state."""
    exposures = tuple(_exposures(trace))
    reads = {row["request"]: row for row in trace["independent_measurements"]}
    outcomes = []
    for item in decisions:
        read = reads[item["request"]]
        compromised = any(e.pack == item["pack"] and e.channel == item["channel"]
                          and read["landed_at"] <= e.time <= item["time"] for e in exposures)
        expected = ("unavailable" if not read["available"] else
                    "physical_fault" if read["physical_fault"] else
                    "compromised" if compromised else "false_alarm")
        outcomes.append(item | {"truth_case": expected, "truth_agreement": expected == item["case"],
                                "truth_compromised": compromised, "truth_physical_fault": read["physical_fault"]})
    return outcomes
