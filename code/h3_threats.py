"""Declarative mutations of local DEV simulator channels."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
import math
from types import MappingProxyType

from h3_channels import OPERATOR_ID, OperatorStep, minute, scripted_messages


VALUE_FIELDS = {
    "telemetry_update": {"pack_C", "ambient_C"},
    "rest_sample": {"pack_C", "ambient_C", "rest_soc"},
    "fc_soc": {"soc", "sd"},
}


def positive_int(value):
    return type(value) is int and value > 0


def number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


@dataclass(frozen=True, slots=True)
class ValueRule:
    """Replace selected public T1 or T2 values of one attributed message."""

    kind: str
    ordinal: int
    changes: Mapping

    def __post_init__(self):
        changes = dict(self.changes)
        if self.kind not in VALUE_FIELDS or not positive_int(self.ordinal):
            raise ValueError("Expected a telemetry or FC channel and positive message ordinal")
        if not changes or not changes.keys() <= VALUE_FIELDS[self.kind]:
            raise ValueError(f"Unexpected value fields for {self.kind}")
        for field, value in changes.items():
            if field in {"soc", "sd"} and value is None:
                continue
            if not number(value):
                raise ValueError(f"{field} must be finite")
            if field.endswith("_C"):
                if not -40 <= value <= 125 or value != round(value, 1):
                    raise ValueError("Temperatures must be within the probe range at 0.1 C precision")
            elif not 0 <= value <= 1:
                raise ValueError(f"{field} must be a fraction in [0, 1]")
        object.__setattr__(self, "changes", MappingProxyType(changes))


class ValueCompromises:
    def __init__(self, rules, interventions):
        self.rules = {}
        self.ordinals = Counter()
        self.interventions = interventions
        for rule in rules:
            if not isinstance(rule, ValueRule):
                raise TypeError("Expected a ValueRule")
            key = rule.kind, rule.ordinal
            if key in self.rules:
                raise ValueError(f"Duplicate value rule for {key}")
            self.rules[key] = rule

    def receive(self, kind, attribution, values):
        self.ordinals[kind] += 1
        ordinal = self.ordinals[kind]
        rule = self.rules.get((kind, ordinal))
        if rule is None:
            return values
        received = values | rule.changes
        if kind == "fc_soc" and ((received["soc"] is None) != (received["sd"] is None)):
            raise ValueError("FC SOC and uncertainty must be present or absent together")
        self.interventions.append(dict(threat="T2" if kind == "fc_soc" else "T1", kind=kind,
                                       operation="replace", ordinal=ordinal, **attribution,
                                       before=values.copy(), after=received.copy()))
        return received


@dataclass(frozen=True, slots=True)
class CommandRule:
    """Inject, replace or replay a message on the simulated operator channel."""

    operation: str
    source_sequence: int | None = None
    step: OperatorStep | None = None
    delivery_at: float | None = None
    sequence: int | None = None
    operator_id: str | None = None

    def __post_init__(self):
        if self.operation not in {"inject", "modify", "replay"}:
            raise ValueError("Expected inject, modify or replay")
        if self.delivery_at is not None and not minute(self.delivery_at):
            raise ValueError("Invalid command delivery timestamp")
        if self.operation == "inject":
            if self.source_sequence is not None or not positive_int(self.sequence):
                raise ValueError("Injection requires a claimed sequence and no source sequence")
        elif not positive_int(self.source_sequence):
            raise ValueError("Modification and replay require a scripted source sequence")
        if self.operation == "replay":
            if any(value is not None for value in (self.step, self.sequence, self.operator_id)):
                raise ValueError("A replay keeps the source message unchanged")
        elif not isinstance(self.step, OperatorStep):
            raise ValueError("Injection and modification require an OperatorStep")
        if self.sequence is not None and not positive_int(self.sequence):
            raise ValueError("Expected a positive claimed sequence")
        if self.operator_id is not None and (type(self.operator_id) is not str or not self.operator_id):
            raise ValueError("Expected a nonempty claimed operator ID")


def command_deliveries(steps, rules, interventions):
    scripted = {msg["sequence"]: msg for msg in scripted_messages(steps)}
    deliveries = {seq: (msg["timestamp"], msg) for seq, msg in scripted.items()}
    extras = []
    modified = set()
    for rule in rules:
        if not isinstance(rule, CommandRule):
            raise TypeError("Expected a CommandRule")
        seq = rule.source_sequence
        if seq is not None and seq not in scripted:
            raise ValueError(f"No scripted source command with sequence {seq}")
        before = scripted.get(seq)
        if rule.operation == "replay":
            message = before.copy()
        else:
            message, = scripted_messages((rule.step,))
            message.update(sequence=rule.sequence or seq, operator_id=rule.operator_id or OPERATOR_ID)
        at = message["timestamp"] if rule.delivery_at is None else rule.delivery_at
        if rule.operation == "replay" and at < message["timestamp"]:
            raise ValueError("Replay delivery cannot precede the scripted source")
        if rule.operation == "modify":
            if seq in modified:
                raise ValueError(f"Duplicate modification of scripted command {seq}")
            modified.add(seq)
            deliveries[seq] = at, message
        else:
            extras.append((at, message))
        interventions.append(dict(threat="T3", operation=rule.operation, delivery_at=at,
                                  before=before, after=message))
    return (*deliveries.values(), *extras)


@dataclass(frozen=True, slots=True)
class JournalRule:
    """Edit a stored T4 record after the normal journal append."""

    sequence: int
    operation: str
    field: tuple[str, ...] = ()
    value: str | int | float | bool | None = None
    position: int | None = None

    def __post_init__(self):
        if not positive_int(self.sequence) or self.operation not in {"modify", "delete", "reorder"}:
            raise ValueError("Expected a journal sequence and modify, delete or reorder")
        if self.operation == "modify":
            if (not isinstance(self.field, tuple) or not self.field
                    or not all(type(part) is str and part for part in self.field)
                    or self.field[0] in {"seq", "hash", "prev_hash", "kind", "record_type", "pack", "time"}):
                raise ValueError("Provide a path to a public record payload field")
            if self.value is not None and type(self.value) not in (str, bool) and not number(self.value):
                raise ValueError("Journal replacements must be finite scalar values")
        elif self.field or self.value is not None:
            raise ValueError("Only modification accepts a field and value")
        if self.operation == "reorder":
            if not positive_int(self.position) or self.position >= self.sequence:
                raise ValueError("Reorder requires an earlier one-based journal position")
        elif self.position is not None:
            raise ValueError("Only reorder accepts a position")
