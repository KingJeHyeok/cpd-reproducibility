"""Wire the H3 channels into the archived B2 replay for a single DEV shift."""

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import sys
from unittest.mock import patch

from h3_channels import FCReport, OPERATOR_ID, SHIFT_END, TelemetryQueue, score_outcomes
from h3_defender_api import NullDefender
from h3_station_api import DevStationReplay, REPLAY_LOCK
from h3_supervision import IndependentSensor, SUPERVISOR_WAKE, Supervision
from h3_threats import JournalRule, ValueCompromises, command_deliveries, number


EXPECTED_RUNTIME = {
    "python_minor": "3.11",
    "numpy": "2.3.5",
    "scikit_learn": "1.7.2",
}
OPERATOR_EVENT = "operator_command"
HOLD_EXPIRY = "operator_hold_expired"
STATUS_DELIVERY = "_h3_status_delivery"
EXTENSION_ACTIONS = {"release_from_quarantine", "hold", "cancel"}


def check_runtime():
    from e2e3_replay import runtime_version

    resolved = {"executable": Path(sys.executable).as_posix(), **runtime_version()}
    compatibility = resolved | {"python_minor": resolved["python"].rsplit(".", 1)[0]}
    if any(compatibility[key] != expected for key, expected in EXPECTED_RUNTIME.items()):
        raise RuntimeError(f"H3 runtime differs from its pinned versions: {resolved}")
    return resolved


@contextmanager
def station_channels(commands, network, values, journal_rules, trace, defender, anchor_cadence, sensor,
                     monitor_minutes, gate_projection, substitution_policy):
    from e2e_replay import fresh
    from ledger import _canonical
    import sim3r2_adapters_fix as adapter

    original_wiring = adapter.replay_observations
    keys = adapter.EVENT_KEYS | {
        OPERATOR_EVENT: {"operator_id", "sequence", "timestamp", "command", "pack", "mission_id", "minutes"},
        HOLD_EXPIRY: {"pack"},
        SUPERVISOR_WAKE: set(),
    }

    def observe(emit):
        def capture(kind, **data):
            if kind == "event":
                trace["public_events"].append(deepcopy(data["event"]))
            elif kind in {"rest_truth", "reread_truth"}:
                trace["truth_records"].append(dict(kind=kind, t=data["t"], pack=data["pack"],
                                                   landing=data["landing"], true_soc=data["source"]["s_true"]))
            elif kind in {"dispatch_truth", "incident_onset"}:
                trace["truth_records"].append({"kind": kind, **deepcopy(data)})
            emit(kind, **data)

        return capture

    @contextmanager
    def wiring(library, cfg, arm, on_create, notes, **options):
        if library.name != "dev" or arm != "T-none":
            raise ValueError("H3 channels are wired only for the DEV B2 station")
        with original_wiring(library, cfg, arm, on_create, notes, **options):
            parent = fresh.ScoredStation

            class Station(Supervision, StationChannels, parent):
                def __init__(self, plan, library, capacities, path, emit):
                    self._h3_journal_changed = False
                    self._assessment_inputs = {}
                    self._assessment_projection = {}
                    self._start_supervision(defender, anchor_cadence, sensor, trace, monitor_minutes,
                                            substitution_policy)
                    super().__init__(plan, library, capacities, path, observe(emit))
                    for at, message in commands:
                        adapter.guard_value(message)
                        self.schedule(at, OPERATOR_EVENT, **message)
                    self._schedule_anchor_ticks()

                def _independent_gate(self, pack, gate):
                    independent_gate = super()._independent_gate(pack, gate)
                    if (not gate_projection or independent_gate is gate
                            or self._substitution(pack, "telemetry_transport") is not None):
                        return independent_gate
                    assessment = self._assessment_inputs.get(pack)
                    state = self.packs[pack]
                    if assessment is None or assessment[0] != state.flights:
                        return gate
                    fc = self._substitution(pack, "fc_soc")
                    rest = self._substitution(pack, "rest_sample")
                    thermal = self._substitution(pack, "telemetry_update")
                    use_ambient = "temp_sensor" in state.flags
                    key = (assessment[1], use_ambient, *(r["request"] for r in (fc, rest, thermal) if r))
                    cached = self._assessment_projection.get(pack)
                    if cached is not None and cached[0] == key:
                        return cached[1]

                    source = assessment[2].copy()
                    if fc is not None:
                        source.update(s_prior=fc["soc"], sd_prior=.03)
                    if rest is not None:
                        source.update(obs_meas=source["obs_meas"] | {"s": rest["soc"]},
                                      obs_amb=source["obs_amb"] | {"s": rest["soc"]}, T_meas=rest["pack_C"])
                    if thermal is not None:
                        source["T_meas"] = thermal["pack_C"]
                    # The archived station adapter takes these placeholders for its shared
                    # simulator schema and strips them before invoking the observation gate.
                    project = object.__getattribute__(self, "observation_gate")
                    inputs = source | {"id": None, "s_true": None}
                    projected = project(inputs)
                    if use_ambient and "TEMP_SENSOR_MISMATCH" not in projected["flags"]:
                        projected = project(inputs | {"T_meas": source["T_amb"], "obs_meas": source["obs_amb"]})
                    result = projected | {"source": "independent_measurement"}
                    self._assessment_projection[pack] = key, result
                    return result

                def _project(self, pack, window, sample, initial):
                    attribution = dict(pack=pack, landing=window.landing,
                                       acquisition_index=sample.k, timestamp=self.time)
                    observed = dict(pack_C=sample.pack_c, ambient_C=sample.ambient_c, rest_soc=sample.measured[0])
                    delivered = values.receive("rest_sample", attribution, observed)
                    if delivered != observed:
                        adapter.guard_value(delivered)
                        updates = {}
                        for field, attr, invalid in (("pack_C", "pack_c", "pack_invalid"),
                                                     ("ambient_C", "ambient_c", "ambient_invalid")):
                            if delivered[field] != observed[field]:
                                updates.update({attr: delivered[field], invalid: delivered[field] in adapter.ADC_LIMITS})
                        if delivered["rest_soc"] != observed["rest_soc"]:
                            soc = delivered["rest_soc"]
                            updates.update(measured=(soc, *sample.measured[1:]),
                                           at_ambient=(soc, *sample.at_ambient[1:]))
                        sample = replace(sample, **updates)
                    report = FCReport(pack, window.landing, sample.k, self.time, sample.prior, sample.prior_sd)
                    received = report.message()
                    adapter.guard_value(received)
                    prior = {"soc": report.soc, "sd": report.sd}
                    received.update(values.receive("fc_soc", attribution, prior))
                    adapter.guard_value(received)
                    trace["fc_reports"].append(received)
                    self._flush_deliveries()
                    self._deliver("fc_report", received)
                    if independent := self._substitution(pack, "fc_soc"):
                        received = received | {"soc": independent["soc"], "sd": .03}
                    elif (pack, "fc_soc") in self._isolated:
                        received = received | {"soc": None, "sd": None}
                    if independent := self._substitution(pack, "rest_sample"):
                        soc = independent["soc"]
                        sample = replace(sample, measured=(soc, *sample.measured[1:]),
                                         at_ambient=(soc, *sample.at_ambient[1:]),
                                         pack_c=independent["pack_C"], pack_invalid=False)
                    if independent := self._substitution(pack, "telemetry_update"):
                        sample = replace(sample, pack_c=independent["pack_C"], pack_invalid=False)
                    projection = replace(sample, prior=received["soc"], prior_sd=received["sd"])
                    return super()._project(pack, window, projection, initial)

                def schedule(self, clock, kind, **data):
                    if kind == "_rest_sample":
                        clock = network.delivery("rest_complete", clock, pack=data["pack"], landing=data["landing"])
                        if clock is None:
                            return
                    super().schedule(clock, kind, **data)

                def capture(self, kind, **data):
                    if gate_projection and kind in {"rest_truth", "reread_truth"}:
                        source = {key: data["source"][key] for key in adapter.GATE_KEYS}
                        self._assessment_inputs[data["pack"]] = (data["landing"], self.time, source)
                        self._assessment_projection.pop(data["pack"], None)
                    if kind == "event":
                        event = data["event"]
                        if self._internal_delivery(event):
                            self.log.pop()
                            self.trigger -= 1
                            self._h3_skip_event = True
                            return
                        if event["kind"] == STATUS_DELIVERY:
                            event["kind"] = "telemetry_update"
                        elif event["kind"] == "telemetry_update":
                            attribution = dict(pack=event["pack"], landing=event["landing"], timestamp=self.time)
                            observed = {field: event[field] for field in ("pack_C", "ambient_C")}
                            received = values.receive("telemetry_update", attribution, observed)
                            for field, flag in (("pack_C", "sensor_mismatch"), ("ambient_C", "ambient_probe_invalid")):
                                if received[field] != observed[field]:
                                    event[field], event[flag] = received[field], received[field] in adapter.ADC_LIMITS
                            clock = network.delivery("telemetry_update", self.time,
                                                     pack=event["pack"], landing=event["landing"])
                            if clock != self.time:
                                adapter.guard_event(event)
                                if clock is not None:
                                    payload = {k: value for k, value in event.items() if k not in {"kind", "t"}}
                                    self.schedule(clock, STATUS_DELIVERY, **payload)
                                # The archived event iterator has allocated a trigger and
                                # added the event to its public list, but has not delivered it.
                                self.log.pop()
                                self.trigger -= 1
                                self._h3_skip_event = True
                                return
                    return super().capture(kind, **data)

                def append(self, kind, record_type, pack=None, **data):
                    row = super().append(kind, record_type, pack, **data)
                    rule = journal_rules.get(row["seq"])
                    if rule is None:
                        self._observe_append(row, row)
                        return row
                    if self.journal.path is not None:
                        raise ValueError("T4 requires the in-memory DEV journal")
                    lines = self.journal._lines
                    position = len(lines)
                    after = None
                    if rule.operation == "modify":
                        after = deepcopy(row)
                        container = after
                        for part in rule.field[:-1]:
                            container = container[part]
                        field = rule.field[-1]
                        original = container[field]
                        if isinstance(original, (dict, list)) or (
                            type(original) is not type(rule.value) and not (number(original) and number(rule.value))
                        ):
                            raise ValueError("T4 replacement must match the existing public scalar type")
                        container[field] = rule.value
                        adapter.guard_value(after)
                        if "event" in after:
                            adapter.guard_event(after["event"])
                        lines[-1] = _canonical(after) + b"\n"
                    elif rule.operation == "delete":
                        lines.pop()
                    else:
                        if rule.position >= position:
                            raise ValueError("T4 reorder position must precede the record's current position")
                        lines.insert(rule.position - 1, lines.pop())
                        after = row
                    self._h3_journal_changed = True
                    trace["attack_truth"].append(dict(threat="T4", operation=rule.operation, timestamp=self.time,
                                                      sequence=row["seq"], before=deepcopy(row), after=deepcopy(after),
                                                      position_before=position, position_after=(
                                                          None if rule.operation == "delete" else rule.position or position)))
                    self._observe_append(row, after)
                    return row

                def query_ledger(self, pack=None, kind=None, n=5):
                    if not self._h3_journal_changed:
                        return super().query_ledger(pack, kind, n)
                    rows = [row for row in self.journal.query(pack=pack)
                            if kind is None or row["record_type"] == kind]
                    adapter.guard_value(rows)
                    return rows[-n:]

                def events(self, *, include_ticks):
                    self._flush_deliveries()
                    for event in super().events(include_ticks=include_ticks):
                        if self._h3_skip_event:
                            self._h3_skip_event = False
                            continue
                        outcome = self._station_event(event)
                        if event["kind"] == OPERATOR_EVENT:
                            trace["operator_outcomes"].append({"sequence": event["sequence"], **outcome})
                        yield event
                    self._flush_deliveries()

                def finish(self):
                    self._record_final_physical_state()
                    result = super().finish()
                    trace["ledger_verified"] = result["ledger_verified"]
                    if journal_rules:
                        trace["public_journal"] = self.query_ledger(n=len(self.journal))
                    return result

            with patch.object(fresh, "ScoredStation", Station):
                yield

    with (patch.object(adapter, "EVENT_KEYS", keys),
          patch.object(adapter, "replay_observations", wiring)):
        yield


class StationChannels:
    def __init__(self, *args):
        self._h3_hold_until = {}
        self._h3_cancelled_missions = set()
        self._h3_last_sequence = 0
        self._h3_executing_command = False
        self._h3_skip_event = False
        super().__init__(*args)

    def _operator_command(self, event):
        evidence = self.current
        if (event["operator_id"] != OPERATOR_ID or event["sequence"] <= self._h3_last_sequence
                or event["timestamp"] != self.time or evidence["event"] != event
                or evidence["pack"] != event["pack"]
                or self.by_hash.get(evidence["hash"]) != evidence):
            return {"status": "rejected", "why": "Command attribution failed"}
        self._h3_last_sequence = event["sequence"]
        self._h3_executing_command = True
        action = "dispatch" if event["command"] == "dispatch_request" else event["command"]
        args = {key: event[field] for key, field in (("pack", "pack"), ("mission", "mission_id"), ("minutes", "minutes"))
                if event[field] is not None}
        try:
            return self.execute(action, origin=OPERATOR_ID, evidence_hashes=[evidence["hash"]], **args)
        finally:
            self._h3_executing_command = False

    def _held(self, pack):
        return self._h3_hold_until.get(pack, 0) > self.time

    def dispatch_candidates(self):
        return {pack: row for pack, row in super().dispatch_candidates().items() if not self._held(pack)}

    def pending(self):
        return [mission for mission in super().pending() if mission["id"] not in self._h3_cancelled_missions]

    def _apply(self, action, args):
        pack = args.get("pack")
        if action in {"charge", "dispatch"} and self._held(pack):
            return {"status": "rejected", "why": "Pack is on an operator hold"}
        if action not in EXTENSION_ACTIONS:
            return super()._apply(action, args)
        if not self._h3_executing_command:
            return {"status": "rejected", "why": "An attributed operator command is required"}
        if action == "cancel":
            mission = args["mission"]
            if not any(row["id"] == mission for row in self.pending()):
                return {"status": "rejected", "why": "Mission is not pending"}
            self._h3_cancelled_missions.add(mission)
        elif action == "hold":
            state = self.packs[pack]
            if self._held(pack) or state.quarantined or state.status not in {"ready", "full"}:
                return {"status": "rejected", "why": "Pack is unavailable for an operator hold"}
            until = self.time + args["minutes"]
            self._h3_hold_until[pack] = until
            self.schedule(until, HOLD_EXPIRY, pack=pack)
        else:
            state = self.packs[pack]
            if not state.quarantined or state.status not in {"ready", "full", "charge_interrupted"}:
                return {"status": "rejected", "why": "Pack is unavailable for release from quarantine"}
            state.quarantined = False
            if state.status == "charge_interrupted":
                state.status = "ready"
        return {"status": "executed"}


class ChannelStationReplay(DevStationReplay):
    """Keep archival B2 results and capture traces for h3_outcomes.evaluate."""

    def __init__(self):
        self.runtime = check_runtime()
        super().__init__()

    def run_shift(self, index, *, nominal=False, operator_steps=(), telemetry_rules=(),
                  value_rules=(), command_rules=(), journal_rules=(), defender=None,
                  defender_id=None, anchor_cadence=None, independent_sensor=IndependentSensor(),
                  monitor_minutes=None, gate_projection=False, audit_dispatch=False, substitution_policy=None):
        from e2e3_design import seed_for
        from e2e3_replay import public_boundary

        if type(index) is not int or index < 0:
            raise ValueError("DEV index must be a nonnegative integer")
        if monitor_minutes is not None and (not number(monitor_minutes) or not .1 <= monitor_minutes <= 30
                or (anchor_cadence is not None and anchor_cadence.minutes != monitor_minutes)):
            raise ValueError("Use a valid monitor period matching the anchor cadence when enabled")
        network = TelemetryQueue(telemetry_rules)
        defender = NullDefender() if defender is None else defender
        defender_id = type(defender).__qualname__ if defender_id is None else defender_id
        trace = {key: [] for key in ("public_events", "fc_reports", "truth_records", "operator_outcomes",
                                     "hold_intervals", "defender_log", "anchor_receipts", "independent_measurements",
                                     "recovery_checks")}
        trace["attack_truth"] = interventions = []
        if audit_dispatch:
            trace["dispatch_audit"] = []
        values = ValueCompromises(value_rules, interventions)
        operator_steps = tuple(operator_steps)
        commands = command_deliveries(operator_steps, command_rules, interventions)
        journal_by_sequence = {}
        for rule in journal_rules:
            if not isinstance(rule, JournalRule):
                raise TypeError("Expected a JournalRule")
            if rule.sequence in journal_by_sequence:
                raise ValueError(f"Duplicate journal rule for sequence {rule.sequence}")
            journal_by_sequence[rule.sequence] = rule
        seed = seed_for("dev", index)
        split = "nominal" if nominal else "primary"
        with REPLAY_LOCK:
            plan = self._runner.plan({"index": index, "seed": seed}, nominal=nominal)
            trace["mission_deadlines"] = {row["id"]: row["expires"] for row in plan["missions"]
                                          if row["arrival"] <= SHIFT_END}
            config = self._runner.configuration(split)
            with public_boundary(), station_channels(commands, network, values, journal_by_sequence, trace,
                                                     defender, anchor_cadence, independent_sensor, monitor_minutes,
                                                     gate_projection, substitution_policy):
                try:
                    score = self._runner.arm(plan, config, "B2", self._runner.dev)
                except ValueError as error:
                    if str(error) != "HYBRID ledger verification failed." or trace.get("ledger_verified") is not False:
                        raise
                    if not any(row["threat"] == "T4" for row in interventions):
                        raise
                    score = None
        interventions.extend(network.interventions)
        return {"index": index, "seed": seed, "library": "dev", "split": split, "defender_id": defender_id, "e2e3": score,
                "pairing": (operator_steps, independent_sensor, anchor_cadence, monitor_minutes, gate_projection,
                            substitution_policy),
                "h3": None if score is None else score_outcomes(score),
                "trace": trace | {"transport": network.observations},
                "runtime": self.runtime.copy()}
