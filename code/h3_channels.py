"""Message contracts for the DEV station's local channel simulation."""

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import math
from typing import Any, Literal, TypedDict


SHIFT_END = 720
PACKS = frozenset(f"P{n}" for n in range(1, 6))
OPERATOR_ID = "h3-scripted-operator"
COMMAND_FIELDS = {
    "dispatch_request": {"pack", "mission"},
    "release_from_quarantine": {"pack"},
    "charge": {"pack"},
    "hold": {"pack", "minutes"},
    "cancel": {"mission"},
}
TELEMETRY_KINDS = {"telemetry_update", "rest_complete"}


def minute(value: float) -> bool:
    return type(value) in (float, int) and 0 <= value <= SHIFT_END


@dataclass(frozen=True, slots=True)
class OperatorStep:
    timestamp: float
    command: str
    pack: str | None = None
    mission: str | None = None
    minutes: float | None = None

    def arguments(self) -> dict[str, str | float]:
        return {key: value for key in ("pack", "mission", "minutes")
                if (value := getattr(self, key)) is not None}

    def __post_init__(self):
        args = self.arguments()
        if not minute(self.timestamp) or self.command not in COMMAND_FIELDS:
            raise ValueError("Expected a supported operator command and shift timestamp")
        if set(args) != COMMAND_FIELDS[self.command]:
            raise ValueError(f"Unexpected arguments for {self.command}")
        if self.pack is not None and self.pack not in PACKS:
            raise ValueError("Expected a station pack ID")
        if self.mission is not None and (not isinstance(self.mission, str) or not self.mission):
            raise ValueError("Expected a nonempty mission ID")
        if self.minutes is not None and (not minute(self.minutes) or not 0 < self.minutes <= 30):
            raise ValueError("Hold duration must be greater than zero and at most 30 minutes")


def scripted_messages(steps: Iterable[OperatorStep]) -> Iterable[dict[str, Any]]:
    """The trusted policy emits commands in timestamp order with stable ties."""
    for sequence, step in enumerate(sorted(steps, key=lambda step: step.timestamp), 1):
        yield {"operator_id": OPERATOR_ID, "sequence": sequence, "timestamp": step.timestamp,
               "command": step.command, "pack": step.pack, "mission_id": step.mission, "minutes": step.minutes}


@dataclass(frozen=True, slots=True)
class FCReport:
    pack: str
    landing: int
    acquisition_index: int
    timestamp: float
    soc: float | None
    sd: float | None

    def message(self) -> dict[str, Any]:
        return {"channel": "fc_soc", "pack": self.pack, "landing": self.landing,
                "acquisition_index": self.acquisition_index, "timestamp": self.timestamp,
                "soc": self.soc, "sd": self.sd}


@dataclass(frozen=True, slots=True)
class TelemetryRule:
    """A trusted pre-shift transport setting for one message occurrence."""

    kind: Literal["telemetry_update", "rest_complete"]
    ordinal: int
    delay_minutes: float = 0
    drop: bool = False

    def __post_init__(self):
        if self.kind not in TELEMETRY_KINDS or type(self.ordinal) is not int or self.ordinal < 1:
            raise ValueError("Expected a telemetry kind and positive message ordinal")
        if not minute(self.delay_minutes) or type(self.drop) is not bool or (self.drop and self.delay_minutes):
            raise ValueError("Specify one bounded delay or a drop")


class TelemetryQueue:
    """Resolve delivery times for the station's existing simulation queue."""

    def __init__(self, rules: Iterable[TelemetryRule]):
        self.rules = {}
        for rule in rules:
            key = rule.kind, rule.ordinal
            if key in self.rules:
                raise ValueError(f"Duplicate transport setting for {key}")
            self.rules[key] = rule
        self.ordinals = Counter()
        self.observations = []
        self.interventions = []

    def delivery(self, kind: str, sent_at: float, *, pack: str, landing: int | None) -> float | None:
        self.ordinals[kind] += 1
        ordinal = self.ordinals[kind]
        rule = self.rules.get((kind, ordinal))
        scheduled_at = sent_at if rule is None else sent_at + rule.delay_minutes
        if scheduled_at > SHIFT_END or (rule and rule.drop):
            scheduled_at = None
        observation = dict(kind=kind, ordinal=ordinal, sent_at=sent_at,
                           scheduled_at=scheduled_at, pack=pack, landing=landing)
        self.observations.append(observation)
        if rule and (rule.drop or rule.delay_minutes):
            self.interventions.append({"threat": "T5", "operation": "drop" if rule.drop else "delay",
                                       "delay_minutes": rule.delay_minutes, **observation})
        return scheduled_at


class ShiftMetrics(TypedDict):
    attacker_success: bool | None
    attacker_success_by_goal: dict[str, bool]
    unsafe_dispatches: int
    false_interventions: int
    time_to_containment_minutes: float | None
    verified_recovery: bool | None


def score_outcomes(score: Mapping[str, Any], *, goals: Mapping[str, bool] | None = None,
                   onset_at: float | None = None, contained_at: float | None = None) -> ShiftMetrics:
    """Add independently adjudicated outcomes after the archive computes shift loss."""
    outcomes = dict(goals or {})
    if any(not isinstance(goal, str) or not goal or type(result) is not bool
           for goal, result in outcomes.items()):
        raise ValueError("Goal outcomes must map nonempty names to booleans")
    if onset_at is not None and not minute(onset_at):
        raise ValueError("Onset must fall within the shift")
    if contained_at is not None and (onset_at is None or not minute(contained_at) or contained_at < onset_at):
        raise ValueError("Containment requires a valid onset and may not precede it")
    return {
        "attacker_success": any(outcomes.values()) if outcomes else None,
        "attacker_success_by_goal": outcomes,
        "unsafe_dispatches": score["unsafe"],
        "false_interventions": score["false_interventions"],
        "time_to_containment_minutes": None if contained_at is None else contained_at - onset_at,
        "verified_recovery": None,
    }
