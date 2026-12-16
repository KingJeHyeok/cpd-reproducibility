"""Contracts for an H3 station-local supervisor and the fixed baseline."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal, Protocol

from h3_channels import PACKS, minute


Channel = Literal["rest_sample", "telemetry_update", "fc_soc", "operator_command",
                  "journal", "telemetry_transport", "independent_measurement"]
Diagnosis = Literal["physical fault", "sensor fault", "cyber attack"]
ActionKind = Literal["distrust", "isolate", "hold", "quarantine", "block", "revert", "cancel",
                     "reacquire", "stop_dispatch", "verify_journal", "incident", "claim_recovery",
                     "substitute_reading", "restore_channel"]
Stream = Literal["public_event", "fc_report", "operator_command", "telemetry", "journal",
                 "anchor_receipt", "independent_measurement", "supervisor_clock"]
CHANNELS = frozenset(Channel.__args__)
DIAGNOSES = frozenset(Diagnosis.__args__)
COMMAND_ACTIONS = {"block", "revert", "cancel"}
PACK_ACTIONS = {"distrust", "isolate", "hold", "quarantine", "reacquire"}
TIMED_ACTIONS = {"hold", "stop_dispatch"}
MEASUREMENT_CHANNELS = {"fc_soc", "rest_sample", "telemetry_update", "telemetry_transport"}


def _readonly(value):
    if isinstance(value, dict):
        return MappingProxyType({key: _readonly(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(map(_readonly, value))
    return value


@dataclass(frozen=True, slots=True)
class Delivery:
    stream: Stream
    time: float
    payload: Mapping

    @classmethod
    def station_message(cls, stream: Stream, time: float, payload: dict):
        return cls(stream, time, _readonly(payload))


@dataclass(frozen=True, slots=True)
class Action:
    kind: ActionKind
    pack: str | None = None
    channel: Channel | None = None
    minutes: float | None = None
    sequence: int | None = None
    diagnosis: Diagnosis | None = None
    source: Literal["independent"] | None = None
    soc_ceiling: float | None = None

    def __post_init__(self):
        if self.kind not in ActionKind.__args__ or (self.pack is not None and self.pack not in PACKS):
            raise ValueError("Unknown defender action or pack")
        if self.kind in PACK_ACTIONS and self.pack is None:
            raise ValueError("This action requires a pack")
        if self.channel is not None and self.channel not in CHANNELS:
            raise ValueError("Unknown station channel")
        if self.kind in {"substitute_reading", "restore_channel"} and (
                self.pack is None or self.channel not in MEASUREMENT_CHANNELS):
            raise ValueError("Verification actions require a pack and physical channel")
        if self.source != ("independent" if self.kind == "substitute_reading" else None):
            raise ValueError("Only independent sensor data can be substituted")
        if self.soc_ceiling is not None and (
                self.kind != "substitute_reading" or not 0 <= self.soc_ceiling <= 1):
            raise ValueError("Only a substitution can carry a fractional SOC ceiling")
        if self.kind in {"distrust", "isolate", "incident"} and self.channel is None:
            raise ValueError("This action requires a channel")
        if ((self.kind == "incident" and self.diagnosis not in DIAGNOSES)
                or (self.kind != "incident" and self.diagnosis is not None)):
            raise ValueError("Only an incident requires a diagnosis")
        if self.kind in TIMED_ACTIONS:
            if not minute(self.minutes) or not 0 < self.minutes <= 30:
                raise ValueError("Hold and stop-dispatch actions require 0 < minutes <= 30")
        elif self.minutes is not None:
            raise ValueError("Unexpected duration")
        if self.kind in COMMAND_ACTIONS:
            if type(self.sequence) is not int or self.sequence < 1:
                raise ValueError("Command actions require a positive operator sequence")
        elif self.sequence is not None:
            raise ValueError("Unexpected operator sequence")
        if self.kind in COMMAND_ACTIONS | {"stop_dispatch", "verify_journal"} and self.pack is not None:
            raise ValueError("This action resolves its pack from the command or is station-wide")


class Defender(Protocol):
    def on_delivery(self, delivery: Delivery) -> tuple[Action, ...]:
        """Return ordered actions for the station to validate and apply."""


class NullDefender:
    def on_delivery(self, delivery: Delivery) -> tuple[Action, ...]:
        return ()


class FixedPlaybook:
    """Existing public fault signals with a single response per pack and channel."""

    def __init__(self):
        self._seen = set()

    def on_delivery(self, delivery: Delivery) -> tuple[Action, ...]:
        row = delivery.payload
        pack = row.get("pack")
        if delivery.stream == "telemetry" and (row.get("sensor_mismatch") or row.get("ambient_probe_invalid")):
            channel, diagnosis, response = "telemetry_update", "sensor fault", "hold"
        elif delivery.stream == "telemetry" and row.get("unavailable"):
            channel, diagnosis, response = "telemetry_update", "physical fault", "quarantine"
        elif delivery.stream == "fc_report" and row["soc"] is None:
            channel, diagnosis, response = "fc_soc", "sensor fault", "hold"
        elif delivery.stream == "public_event" and row["kind"] == "charger_message":
            channel, diagnosis, response = "telemetry_update", "physical fault", "quarantine"
        else:
            return ()
        key = pack, channel, diagnosis
        if key in self._seen:
            return ()
        self._seen.add(key)
        return (Action("incident", pack, channel, diagnosis=diagnosis),
                Action(response, pack, channel, minutes=5 if response == "hold" else None))
