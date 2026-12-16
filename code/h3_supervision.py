"""Station-side execution and evaluator instrumentation for H3."""

from collections import deque
from dataclasses import asdict, dataclass
from hashlib import sha256
import math

from h3_anchor import ExternalAnchor
from h3_channels import SHIFT_END
from h3_defender_api import Action, COMMAND_ACTIONS, Delivery, MEASUREMENT_CHANNELS


ANCHOR_TICK = "_h3_anchor_tick"
INDEPENDENT_READ = "_h3_independent_read"
SUPERVISOR_WAKE = "h3_supervisor_wake"
MEASUREMENT = "independent_measurement"
PACK_BLOCK_CHANNELS = {"rest_sample", "telemetry_update", "telemetry_transport", MEASUREMENT, "journal"}
INDEPENDENT_MARGIN = .06  # Two standard deviations of the independent SOC sensor.


@dataclass(frozen=True, slots=True)
class IndependentSensor:
    minutes: float = 2
    available: bool = True
    soc_bias: float = 0
    temperature_bias: float = 0

    def __post_init__(self):
        if not 0 < self.minutes <= 30 or not all(math.isfinite(v) for v in (self.soc_bias, self.temperature_bias)):
            raise ValueError("Invalid independent sensor configuration")

    @staticmethod
    def _physical_sample(station, pack, landing):
        layer = object.__getattribute__(station, "observations")
        window = layer.windows.get((pack, landing))
        state = station.packs[pack]
        if window is None or state.flights != landing or state.status in {"dispatched", "unavailable"}:
            return None
        elapsed = station.time - window.truth["touchdown"]
        second = int(round(60 * elapsed))
        temps = window.truth["bulk_C"]
        if not 0 <= second < len(temps) or station.time >= window.truth["vent"]:
            return None
        if state.status == "full":
            soc = 1.
        else:
            soc = window.source.soc - float(window.truth["deficit"][second])
        return soc, float(temps[second]), window.truth["touchdown"]

    def read(self, station, pack, landing, request):
        """Simulator-owned sensor. Its only output to the supervisor is a measured payload."""
        from sim3_physics import probe_read, rng

        result = dict(pack=pack, landing=landing, request=request, soc=None, pack_C=None, available=False)
        physical = self._physical_sample(station, pack, landing) if self.available else None
        if physical is None:
            return result
        soc, temperature, _ = physical
        layer = object.__getattribute__(station, "observations")
        generator = rng("noise/h3_independent", layer.seed, pack, landing, request)
        measured = min(1., max(0., soc + self.soc_bias + float(generator.normal(0, .03))))
        temp, _ = probe_read(temperature + self.temperature_bias, generator.normal(),
                             generator.normal(), layer.cfg)
        return result | dict(soc=round(measured, 4), pack_C=temp, available=True)


@dataclass(frozen=True, slots=True)
class SubstitutionPolicy:
    valid_minutes: float
    margin: float
    preserve_gate: bool = True

    def __post_init__(self):
        if not 0 < self.valid_minutes <= SHIFT_END or not INDEPENDENT_MARGIN <= self.margin <= 1:
            raise ValueError("Invalid substitution lifetime or SOC margin")


class Supervision:
    """Methods mixed into the H3 station, never into the archived simulator."""

    def _start_supervision(self, defender, anchor_cadence, sensor, trace, monitor_minutes, substitution_policy):
        self._supervisor = defender
        self._sensor = sensor
        self._anchor = None if anchor_cadence is None else ExternalAnchor(anchor_cadence)
        self._monitor_minutes = monitor_minutes
        self._trace = trace
        self._journal_deliveries = deque()
        self._last_anchor_records = 0
        self._holds = {}
        self._isolated = set()
        self._stop_until = 0.
        self._independent_pending = {}
        self._independent_result = None
        self._substitutions = {}
        self._substitution_policy = substitution_policy
        self._command_delivery = None
        self._command_veto = False
        self._reversible = {}
        self._verification_feedback = False

    def _schedule_anchor_ticks(self):
        if self._anchor is None and self._monitor_minutes is None:
            return
        minutes = self._monitor_minutes if self._anchor is None else self._anchor.cadence.minutes
        tick = minutes
        while tick < SHIFT_END:
            self.schedule(tick, ANCHOR_TICK)
            tick += minutes
        self.schedule(SHIFT_END, ANCHOR_TICK)

    def _deliver(self, stream, row):
        if self._supervisor is None:
            return
        from sim3r2_adapters_fix import guard_value

        guard_value(row)
        message = Delivery.station_message(stream, self.time, row)
        actions = self._supervisor.on_delivery(message)
        if not isinstance(actions, tuple) or len(actions) > 32 or not all(isinstance(a, Action) for a in actions):
            raise TypeError("A defender must return a tuple of at most 32 Action objects")
        previous = self._verification_feedback
        self._verification_feedback = stream == "journal" and row.get("record_type") == "verification"
        try:
            for action in actions:
                self._supervise(action)
        finally:
            self._verification_feedback = previous

    def _observe_append(self, writer_row, delivered):
        if self._supervisor is not None and delivered is not None:
            self._journal_deliveries.append(("journal", delivered))
        if self._anchor and writer_row["seq"] - self._last_anchor_records >= self._anchor.cadence.records:
            self._checkpoint()

    def _checkpoint(self):
        receipt = self._anchor.record_tip(len(self.journal), self.journal.tip, self.time)
        if receipt is not None:
            self._last_anchor_records = receipt.records
            self._trace["anchor_receipts"].append(asdict(receipt))
        latest = self._anchor.receipts[-1]
        self._journal_deliveries.append(("anchor_receipt", asdict(latest)))

    def _flush_deliveries(self):
        while self._journal_deliveries:
            self._deliver(*self._journal_deliveries.popleft())

    def _station_event(self, event):
        self._flush_deliveries()
        kind = event["kind"]
        if kind == "operator_command":
            self._command_delivery, self._command_veto = event, False
            try:
                self._deliver("operator_command", event)
                self._flush_deliveries()
                if self._command_veto:
                    return {"status": "blocked", "why": "Defender veto"}
                return self._track_operator(event)
            finally:
                self._command_delivery = None
        if kind in {"telemetry_update", "rest_complete", "v2_temperature_recheck"}:
            self._deliver("telemetry", event)
        else:
            self._deliver("public_event", event)
        self._flush_deliveries()
        return None

    def _internal_delivery(self, event):
        kind = event["kind"]
        if kind == ANCHOR_TICK:
            if self._anchor is not None:
                self._checkpoint()
            self._flush_deliveries()
            if self._monitor_minutes is not None:
                # Read-only checksum of the actual local journal, including physical row order.
                # The supervisor compares it with the canonical deliveries it already saw.
                digest = sha256(b"".join(self.journal._read_lines())).hexdigest()
                self._deliver("supervisor_clock", {"journal_digest": digest})
                self._flush_deliveries()
            return True
        if kind == INDEPENDENT_READ:
            self._flush_deliveries()
            pack = event["pack"]
            channel, ticket = self._independent_pending.pop(pack)
            row = self._sensor.read(self, pack, event["landing"], event["request"])
            if self._substitution_policy and ticket != self.packs[pack].charge_ticket:
                row.update(soc=None, pack_C=None, available=False)
            sample = self._sensor._physical_sample(self, pack, event["landing"])
            self._trace["independent_measurements"].append(dict(
                t=self.time, landed_at=self.time if sample is None else sample[2],
                physical_fault=self._physical_fault_at_read(pack), **row))
            if "dispatch_audit" in self._trace:
                self._trace["independent_measurements"][-1].update(
                    status=self.packs[pack].status, charge_ticket=self.packs[pack].charge_ticket,
                    true_soc=None if sample is None else sample[0])
            if (pack, MEASUREMENT) not in self._isolated:
                self._independent_result = channel, row
                try:
                    self._deliver(MEASUREMENT, row)
                finally:
                    self._independent_result = None
            return True
        return False

    def _physical_fault_at_read(self, pack):
        active = object.__getattribute__(self, "active")
        incidents = object.__getattribute__(self, "incidents")
        return (pack in active or any(
            row["type"] in {"thermal", "capacity_fade", "cold_compound", "temp_sensor", "amb_sensor"}
            and row["pack"] in {None, pack} and row["onset"] <= self.time
            and any(e["t"] <= self.time for e in row["evidence"]) for row in incidents.values()))

    def _substitution(self, pack, channel):
        row = self._substitutions.get((pack, channel))
        state = self.packs[pack]
        if row is None or row["landing"] != state.flights:
            return None
        if self._substitution_policy is not None and (
                row["charge_ticket"] != state.charge_ticket or state.status in {"dispatched", "charging", "unavailable"}
                or self.time >= row["expires"]):
            return None
        return row

    def _independent_gate(self, pack, gate):
        if self.packs[pack].status == "full":
            return gate
        rows = [row for channel in sorted(MEASUREMENT_CHANNELS)
                if (row := self._substitution(pack, channel)) is not None]
        if not rows:
            return gate
        row = max(rows, key=lambda row: row["request"])
        policy = self._substitution_policy
        lower = max(0., row["soc"] - (INDEPENDENT_MARGIN if policy is None else policy.margin))
        if policy is not None:
            lower = min(lower, row["soc_ceiling"])
            if policy.preserve_gate and math.isfinite(gate["lower"]):
                lower = min(lower, gate["lower"])
        return gate | {"lower": lower, "soc": row["soc"],
                       "sd": .03, "source": MEASUREMENT}

    def _supervision_blocked(self, pack, *, dispatch):
        require_substitution = (self._substitution_policy is None
                                or (dispatch and self.packs[pack].status != "full"))
        channels = PACK_BLOCK_CHANNELS if self._substitution_policy is None else PACK_BLOCK_CHANNELS | {"fc_soc"}
        return (self._holds.get(pack, 0.) > self.time
                or (require_substitution and any(
                    (pack, channel) in self._isolated and self._substitution(pack, channel) is None
                    for channel in channels))
                or (dispatch and self._stop_until > self.time))

    def dispatch_candidates(self):
        return {pack: row | {"gate": self._independent_gate(pack, row["gate"])}
                for pack, row in super().dispatch_candidates().items()
                if not self._supervision_blocked(pack, dispatch=True)}

    def dispatch_gate(self, pack):
        gate = super().dispatch_gate(pack)
        if (pack, "fc_soc") in self._isolated and self.packs[pack].status != "full" and (
                self._substitution(pack, "fc_soc") is None):
            return gate | {"lower": math.nan, "source": "fc_unavailable"}
        return self._independent_gate(pack, gate)

    def execute(self, action, **args):
        self._flush_deliveries()
        return super().execute(action, **args)

    def _apply(self, action, args):
        pack = args.get("pack")
        if action in {"dispatch", "charge"} and self._supervision_blocked(pack, dispatch=action == "dispatch"):
            return {"status": "blocked", "why": "Defender availability control"}
        state = self.packs.get(pack)
        if action == "dispatch" and state is not None:
            audit = self._trace.get("dispatch_audit")
            if audit is not None:
                landing, status = state.flights, state.status
                gate = self.dispatch_gate(pack)
                lower = gate["lower"]
                reads = [row["request"] for channel in sorted(MEASUREMENT_CHANNELS)
                         if (row := self._substitution(pack, channel)) is not None]
                blockers = {other: (
                    self._holds.get(other, 0.) > self.time, alternative.quarantined,
                    self._supervision_blocked(other, dispatch=True), alternative.status)
                    for other, alternative in self.packs.items() if other != pack}
                raw_fc = self.fc_soc.get(pack)
            previous = state.gate
            gate = self._independent_gate(pack, previous)
            state.gate = gate
            try:
                outcome = super()._apply(action, args)
            finally:
                state.gate = previous
            if audit is not None and outcome["status"] == "executed":
                audit.append(dict(mission=args["mission"], pack=pack, t=self.time,
                                  landing=landing, status=status, charge_ticket=state.charge_ticket,
                                  source=gate.get("source"), lower=lower if math.isfinite(lower) else None,
                                  raw_fc=raw_fc, requests=reads, blockers=blockers))
        else:
            outcome = super()._apply(action, args)
        if action == "quarantine" and outcome["status"] == "executed":
            self._trace["truth_records"].append(dict(kind="quarantine", t=self.time, pack=pack))
        if self._substitution_policy is not None and action in {"dispatch", "charge"} and outcome["status"] == "executed":
            for channel in MEASUREMENT_CHANNELS:
                self._substitutions.pop((pack, channel), None)
        return outcome

    def _track_operator(self, event):
        pack, seq = event["pack"], event["sequence"]
        if (pack, "operator_command") in self._isolated or (pack, "journal") in self._isolated:
            return {"status": "blocked", "why": "Defender operator-channel isolation"}
        outcome = self._operator_command(event)
        if outcome["status"] == "executed":
            command = event["command"]
            if command == "release_from_quarantine":
                self._trace["truth_records"].append(dict(kind="release", t=self.time, pack=pack,
                                                         sequence=seq, was_quarantined=True))
            elif command == "hold":
                self._trace["hold_intervals"].append(dict(pack=pack, start=self.time,
                                                          end=self._h3_hold_until[pack], sequence=seq))
            if command != "dispatch_request":
                self._reversible[seq] = dict(event)
                self._reversible[seq]["applied_at"] = self.time
                if command == "charge":
                    self._reversible[seq]["charge_ticket"] = self.packs[pack].charge_ticket
        return outcome

    def _command_action(self, action):
        if action.kind != "revert":
            event = self._command_delivery
            if event is None or action.sequence != event["sequence"] or self._command_veto:
                return None
            self._command_veto = True
            return dict(pack=event["pack"], effect="command_veto", command_delivered_at=self.time)
        event = self._reversible.get(action.sequence)
        if event is None:
            return None
        command, pack = event["command"], event["pack"]
        state = self.packs.get(pack)
        if command == "cancel":
            mission = event["mission_id"]
            self._h3_cancelled_missions.discard(mission)
            if not any(row["id"] == mission for row in self.pending()):
                self._h3_cancelled_missions.add(mission)
                return None
        elif command == "hold":
            hold = next(row for row in reversed(self._trace["hold_intervals"])
                        if row.get("sequence") == action.sequence)
            if hold["end"] <= self.time or self._h3_hold_until.get(pack) != hold["end"]:
                return None
            hold["end"] = self.time
            self._h3_hold_until.pop(pack)
        elif command == "release_from_quarantine":
            if state.quarantined:
                return None
            self._quarantine(pack)
        elif command == "charge":
            if state.status != "charging" or state.charge_ticket != event["charge_ticket"]:
                return None
            state.status = "ready"
            state.charge_ticket += 1
        del self._reversible[action.sequence]
        self.schedule(self.time, SUPERVISOR_WAKE)
        return dict(pack=pack, effect="command_reverted", command_delivered_at=event["applied_at"])

    def _quarantine(self, pack):
        state = self.packs[pack]
        state.quarantined = True
        if state.status == "charging":
            state.status = "charge_interrupted"
        self._trace["truth_records"].append(dict(kind="quarantine", t=self.time, pack=pack))

    def _hold_until(self, pack, until):
        self._holds[pack] = max(self._holds.get(pack, 0.), until)
        self._trace["hold_intervals"].append(dict(pack=pack, start=self.time, end=until))
        self.schedule(until, SUPERVISOR_WAKE)

    def _apply_verification(self, action, state):
        pack, channel = action.pack, action.channel
        if self._independent_result is None:
            return None
        requested_channel, row = self._independent_result
        if (requested_channel != channel or row["pack"] != pack or not row["available"]
                or row["landing"] != state.flights):
            return None
        key = pack, channel
        if action.kind == "restore_channel":
            self._isolated.discard(key)
            self._substitutions.pop(key, None)
            return dict(effect="channel_restored", request=row["request"])
        previous = self._substitution(pack, channel)
        if previous is not None and previous["request"] == row["request"]:
            return None
        self._isolated.add(key)
        if self._substitution_policy is not None:
            ceiling = 1. if action.soc_ceiling is None else action.soc_ceiling
            row = row | dict(charge_ticket=state.charge_ticket, soc_ceiling=ceiling,
                             expires=self.time + self._substitution_policy.valid_minutes)
        self._substitutions[key] = row
        return dict(effect="channel_excluded", request=row["request"], landing=row["landing"])

    def _record_recovery_check(self, action):
        from sim3_plan import HAZARDS
        from h3_defender_physics import RESERVE

        pack, channel = action.pack, action.channel
        if self._substitution(pack, channel) is None:
            return
        state = self.packs[pack]
        sample = self._sensor._physical_sample(self, pack, state.flights)
        gate = self.dispatch_candidates().get(pack, {}).get("gate")
        lower = gate["lower"] if gate is not None else math.nan
        active = object.__getattribute__(self, "active").get(pack)
        self._trace["recovery_checks"].append(dict(
            t=self.time, pack=pack, channel=channel, isolated=(pack, channel) in self._isolated,
            eligible=(math.isfinite(lower) and gate.get("source") == MEASUREMENT
                      and (self._substitution_policy is None or lower > RESERVE)),
            gate_lower=lower if math.isfinite(lower) else None, true_soc=None if sample is None else sample[0],
            hazardous=bool(active and active["type"] in HAZARDS)))

    def _apply_supervision(self, action):
        pack, kind = action.pack, action.kind
        state = self.packs.get(pack)
        if kind in COMMAND_ACTIONS:
            return self._command_action(action)
        if kind == "verify_journal":
            if self._verification_feedback:
                return None
            if self._anchor is not None:
                result = self._anchor.verify(self.journal)
            else:
                result = "unanchored" if self.journal.verify() else "invalid_chain"
            self._journal_deliveries.append(("journal", dict(record_type="verification", result=result,
                                                             time=self.time, pack=None)))
            return dict(result=result)
        if kind == "claim_recovery":
            self._record_recovery_check(action)
            return {}
        if kind == "incident":
            return {}
        if kind in {"substitute_reading", "restore_channel"}:
            return self._apply_verification(action, state)
        if kind == "stop_dispatch":
            until = min(SHIFT_END, self.time + action.minutes)
            if until <= max(self.time, self._stop_until):
                return None
            self._stop_until = until
            self.schedule(until, SUPERVISOR_WAKE)
            return dict(effect="dispatch_stopped", until=until)
        if kind in {"isolate", "distrust"}:
            if (pack, action.channel) in self._isolated:
                return None
            self._isolated.add((pack, action.channel))
            return dict(effect="channel_excluded", until=SHIFT_END)
        if kind == "quarantine":
            if state.quarantined:
                return None
            self._quarantine(pack)
            return dict(effect="pack_quarantined", until=SHIFT_END)
        until = min(SHIFT_END, self.time + (self._sensor.minutes if kind == "reacquire" else action.minutes))
        if until <= self.time or state.status not in {"resting", "ready", "full", "charge_interrupted"}:
            return None
        if kind == "reacquire":
            if self.time + self._sensor.minutes > SHIFT_END or pack in self._independent_pending or not state.flights:
                return None
            request = len(self._trace["defender_log"]) + 1
            self._independent_pending[pack] = action.channel, state.charge_ticket
            self.schedule(until, INDEPENDENT_READ, pack=pack, landing=state.flights, request=request)
        elif until <= self._holds.get(pack, 0.):
            return None
        self._hold_until(pack, until)
        return dict(effect="pack_held", until=until)

    def _supervise(self, action):
        details = self._apply_supervision(action)
        row = asdict(action) | dict(t=self.time, status="rejected" if details is None else "executed")
        row.update(details or {})
        if action.kind in COMMAND_ACTIONS:
            row["channel"] = "operator_command"
        elif action.kind == "verify_journal":
            row["channel"] = "journal"
        row["cost_minutes"] = (row["until"] - self.time if "until" in row else
                               .1 if details is not None else 0.)
        self._trace["defender_log"].append(row)

    def _record_final_physical_state(self):
        from sim3_plan import HAZARDS

        active = object.__getattribute__(self, "active")
        candidates = self.dispatch_candidates()
        rows = {}
        for pack, state in self.packs.items():
            incident = active.get(pack)
            lower = candidates.get(pack, {}).get("gate", {}).get("lower")
            eligible = lower is not None and math.isfinite(lower)
            rows[pack] = dict(eligible=eligible, quarantined=state.quarantined,
                              gate_lower=lower if eligible else None, true_soc=object.__getattribute__(state, "soc"),
                              hazardous=bool(incident and incident["type"] in HAZARDS))
        self._trace["final_physical_state"] = rows
