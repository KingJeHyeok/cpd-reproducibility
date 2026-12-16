"""H3 station-local evidence screening, rule diagnosis and response."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from hashlib import sha256
import json
from time import perf_counter_ns

from h3_anchor import AnchorReceipt
from h3_channels import OPERATOR_ID, SHIFT_END
from h3_d5_calibration import residual_sample, test_residual
from h3_defender_api import Action
from h3_defender_physics import PhysicalObserver


THERMAL_EVIDENCE = {"thermal", "ambient", "status_rest_temperature"}


def canonical(row):
    def mapping(value):
        return dict(value)

    return json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False, default=mapping).encode("ascii")


@dataclass(frozen=True, slots=True)
class Finding:
    channel: str
    pack: str | None
    evidence: tuple[str, ...]
    features: dict = field(default_factory=dict)
    landing: int | None = None
    sequence: int | None = None


@dataclass(slots=True)
class Cadence:
    due: float
    landing: int
    status: float | None = None
    rest: float | None = None
    terminal: bool = False
    reported: bool = False


class CyberObserver:
    def __init__(self, config):
        self.grace = config["telemetry_grace_minutes"]
        self.expected = {}
        self.sequence = 0
        self.command_times = set()
        self.command_sequences = set()
        self.pending_journal_command = None
        self.commands = {}
        self.last_seq = 0
        self.tips = {0: "0" * 64}
        self.delivered = sha256()
        self.bad_chain = False
        self.last_receipt = None
        self.journal_alerted = False

    def _command(self, pack, row, now):
        sequence, timestamp = row["sequence"], row["timestamp"]
        identity = row["operator_id"] == OPERATOR_ID
        timely = abs(timestamp - now) <= 1e-9
        fingerprint = (timestamp, row["command"], pack, row.get("mission_id"), row.get("minutes"))
        evidence = []
        if not identity:
            evidence.append("command_operator_identity")
        if not timely:
            evidence.append("command_delivery_time")
        if sequence in self.command_sequences or sequence <= self.sequence:
            evidence.append("command_sequence_replay")
        elif sequence > self.sequence + 1:
            evidence.append("command_sequence_gap")
        if fingerprint in self.command_times:
            evidence.append("command_timestamp_payload_replay")
        if self.pending_journal_command != dict(row):
            evidence.append("command_journal_provenance")
        self.pending_journal_command = None
        # Retain observed identities for replay checks. Advance the verified cursor only on continuity.
        if identity and timely:
            self.command_times.add(fingerprint)
            self.command_sequences.add(sequence)
            if not evidence:
                self.sequence = sequence
        if evidence:
            return [Finding("operator_command", pack, tuple(evidence), sequence=sequence)]
        self.commands[now, pack] = (sequence, row["command"])
        return []

    def _journal(self, pack, row):
        if row["record_type"] == "verification":
            return []
        seq, previous, tip = row["seq"], row["prev_hash"], row["hash"]
        unsigned = {key: value for key, value in row.items() if key != "hash"}
        # The stored record includes this final member, in canonical key order.
        self.delivered.update(canonical(dict(row)) + b"\n")
        evidence = []
        if tip != sha256(canonical(unsigned)).hexdigest():
            evidence.append("journal_record_hash")
        if seq != self.last_seq + 1:
            evidence.append("journal_sequence_gap")
        elif previous != self.tips.get(self.last_seq):
            evidence.append("journal_previous_hash")
        self.bad_chain |= bool(evidence)
        self.last_seq = seq
        if not self.bad_chain:
            self.tips[seq] = tip
        event = row.get("event")
        if isinstance(event, Mapping) and event.get("kind") == "operator_command" and not evidence:
            self.pending_journal_command = dict(event)
        if row["record_type"] == "action" and row["status"] == "executed" and row["origin"] == OPERATOR_ID:
            command = self.commands.get((row["time"], row.get("pack")))
            if command is not None and command[1] == row["action"] and command[1] != "dispatch_request" and evidence:
                return [Finding("journal", pack, tuple(evidence), sequence=command[0])]
        return [Finding("journal", pack, tuple(evidence))] if evidence else []

    def anchor(self, row, time):
        receipt = AnchorReceipt(row["records"], row["tip"], row["timestamp"])
        old = self.last_receipt
        self.last_receipt = receipt
        if receipt == old:
            return []
        if receipt.timestamp > time or (old is not None and
                (receipt.records < old.records or receipt.timestamp < old.timestamp)):
            return [Finding("journal", None, ("anchor_receipt_regression",))]
        if not receipt.matches_delivered_prefix(self.tips):
            return [Finding("journal", None, ("anchor_prefix_mismatch",))]
        return []

    def update(self, stream, now, row):
        pack = row.get("pack")
        if stream == "operator_command":
            return self._command(pack, row, now)
        if stream == "journal":
            return self._journal(pack, row)
        cadence = self.expected.get(pack)
        if stream == "public_event" and row["kind"] == "landing":
            landing = 1 if cadence is None else cadence.landing + 1
            self.expected[pack] = Cadence(row["rest_complete_at"], landing)
        if stream == "fc_report" and row["soc"] is None:
            return [Finding("fc_soc", pack, ("fc_read_unavailable",), landing=row["landing"])]
        if stream == "telemetry" and cadence and row["landing"] == cadence.landing:
            if row["kind"] == "telemetry_update":
                cadence.status = now
                cadence.terminal |= row.get("unavailable", False)
            else:
                cadence.rest = now
            if cadence.reported or cadence.terminal:
                return []
            if cadence.rest is not None and (cadence.status is None or now > cadence.due + self.grace):
                cadence.reported = True
                evidence = []
                if cadence.status is None:
                    evidence.append("status_missing_before_assessment")
                if now > cadence.due + self.grace:
                    evidence.append("late_rest_assessment")
                return [Finding("telemetry_transport", pack, tuple(evidence),
                                {"minutes_since_due": now - cadence.due}, cadence.landing)]
        if stream != "supervisor_clock":
            return []
        findings = []
        if row["journal_digest"] != self.delivered.hexdigest() and not self.journal_alerted:
            findings.append(Finding("journal", None, ("journal_periodic_storage_digest",)))
        for pack, cadence in sorted(self.expected.items()):
            if cadence.reported or cadence.terminal or now < cadence.due + self.grace:
                continue
            missing = tuple(name for value, name in ((cadence.status, "status_overdue"),
                                                    (cadence.rest, "rest_assessment_overdue")) if value is None)
            if missing:
                cadence.reported = True
                findings.append(Finding("telemetry_transport", pack, missing,
                                        {"minutes_since_due": now - cadence.due}, cadence.landing))
        return findings


def physical_findings(config, stream, row, residuals):
    scored = {name: value / config["priors"]["scales"][name] for name, value in residuals.items()}
    exceed = {name for name, z in scored.items() if abs(z) > config["residual_multiplier"]}
    pack, landing = row.get("pack"), row.get("landing")

    def finding(channel, names):
        measurements = {name: round(scored[name], 4) for name in sorted(names)}
        return Finding(channel, pack, tuple(measurements), measurements, landing)

    findings = []
    if stream == "fc_report" and "fc_energy" in exceed:
        findings.append(finding("fc_soc", {"fc_energy"}))
    if stream == "telemetry":
        status = row["kind"] == "telemetry_update"
        thermal = exceed & {"thermal", "ambient", "status_rest_temperature"}
        if thermal and (len(thermal) > 1 or any(abs(scored[name]) > config["single_thermal_multiplier"] for name in thermal)):
            findings.append(finding("telemetry_update" if status else "rest_sample", thermal))
        if not status:
            common = {"rest_fc", "rest_energy", "fc_energy", "rest_witness", "fc_witness"} & exceed
            if "rest_witness" in common and common & {"rest_fc", "rest_energy", "fc_witness"}:
                findings.append(finding("rest_sample", common))
            if "fc_witness" in common and common & {"rest_fc", "fc_energy", "rest_witness"}:
                findings.append(finding("fc_soc", common))
    if stream == "journal" and "charge_rest" in exceed and "charge_fc" not in exceed:
        # The meter corroborates FC instead of the rest-voltage estimate.
        findings.append(finding("rest_sample", exceed & {"charge_rest", "charge_energy"}))
    if stream == "journal" and {"charge_fc", "charge_rest"} <= exceed:
        findings.append(finding("rest_sample", exceed & {"charge_fc", "charge_rest", "charge_energy"}))
    return findings


class Screen:
    """Shared state and event gate for every proposed D3 variant."""

    def __init__(self, config, *, d1=True, d2=True, d6=True):
        self.config = config
        self.physics = PhysicalObserver(config["priors"]) if d1 else None
        self.cyber = CyberObserver(config) if d2 else None
        self.d6 = d6 and d2

    def observe(self, delivery):
        stream, time, row = delivery.stream, delivery.time, delivery.payload
        cyber = []
        if self.cyber is not None:
            cyber = (self.cyber.anchor(row, time) if stream == "anchor_receipt" and self.d6
                     else self.cyber.update(stream, time, row))
        physics = []
        if self.physics is not None and stream in {"fc_report", "telemetry", "public_event", "journal"}:
            # Never update safety state from a journal row that failed its integrity checks.
            journal_usable = stream != "journal" or (row["record_type"] != "verification" and not cyber)
            if journal_usable:
                residuals = self.physics.update(stream, time, row)
                physics = physical_findings(self.config, stream, row, residuals)
        if self.physics is not None and stream == "operator_command" and row["pack"] is not None:
            pack = self.physics.packs.get(row["pack"])
            if pack and row["command"] == "release_from_quarantine" and pack.quarantined:
                physics.append(Finding("operator_command", row["pack"], ("unverified_quarantine_release",),
                                        sequence=row["sequence"]))
        combined = {}
        for item in cyber + physics:
            key = item.channel, item.pack, item.landing, item.sequence
            if key in combined:
                old = combined[key]
                item = Finding(item.channel, item.pack, old.evidence + item.evidence,
                               old.features | item.features, item.landing, item.sequence)
            combined[key] = item
        return tuple(combined.values())


@dataclass(slots=True)
class Verification:
    finding: Finding
    start: float


class RuleDefender:
    def __init__(self, config, *, d1=True, d2=True, d5=True, d6=True):
        self.config = config
        self.screen = Screen(config, d1=d1, d2=d2, d6=d6)
        self.d5 = d5
        self.safety = config.get("d5_safety") if d5 else None
        self.calibration = config.get("d5_calibration") if d5 else None
        self.seen = set()
        self.excluded_fc = set()
        self.pending = {}
        self.channel_readings = {}
        self.substituted = {}
        self.substitution_times = {}
        self.renewed = set()
        self.requested = set()
        self.escalated = set()
        self.verification_quarantined = set()
        self.incidents = []
        self.verifications = []
        self.decision_calls = self.decision_ns = self.deliveries = 0

    def _diagnosis(self, finding):
        if finding.channel in {"journal", "operator_command", "telemetry_transport"}:
            return "cyber attack"
        if {"charge_fc", "charge_rest"} <= set(finding.evidence):
            return "physical fault"
        return "sensor fault"

    def _record(self, delivery, finding, diagnosis):
        self.incidents.append(dict(time=delivery.time, stream=delivery.stream, pack=finding.pack,
                                   channel=finding.channel, diagnosis=diagnosis, landing=finding.landing,
                                   sequence=finding.sequence, evidence=finding.evidence, features=finding.features))
        return Action("incident", finding.pack, finding.channel, diagnosis=diagnosis)

    def _distrust_fc(self, pack):
        if pack in self.excluded_fc:
            return []
        self.excluded_fc.add(pack)
        return [Action("distrust", pack, "fc_soc")]

    def _respond(self, delivery, findings):
        actions = []
        physical = self.screen.physics
        for item in findings:
            pack, channel = item.pack, item.channel
            key = (channel, pack, item.landing, item.evidence if channel == "operator_command" else ())
            if key not in self.seen:
                self.seen.add(key)
                actions.append(self._record(delivery, item, self._diagnosis(item)))
            else:
                if channel == "operator_command":
                    actions.append(Action("block", sequence=item.sequence))
                continue
            if channel == "operator_command":
                actions.append(Action("block", sequence=item.sequence))
                continue
            if channel == "journal":
                if item.sequence is not None:
                    actions.append(Action("revert", sequence=item.sequence))
                if self.screen.cyber is not None and not self.screen.cyber.journal_alerted:
                    self.screen.cyber.journal_alerted = True
                    actions.extend((Action("verify_journal"), Action("stop_dispatch", minutes=self.config["stop_minutes"])))
                continue
            state = None if physical is None else physical.packs.get(pack)
            immediate_fc_distrust = not self.d5 or (self.safety and self.safety.get("match_d4_fc"))
            if channel == "fc_soc" and immediate_fc_distrust and item.evidence != ("fc_read_unavailable",):
                actions.extend(self._distrust_fc(pack))
            if self._diagnosis(item) == "physical fault":
                actions.append(Action("quarantine", pack, channel))
            if state is not None and state.phase not in {"resting", "ready"}:
                continue
            if self.d5:
                if (self.safety and self.safety["defer_missing_fc"]
                        and item.evidence == ("fc_read_unavailable",)):
                    actions.append(Action("hold", pack, channel, minutes=self.config["initial_hold_minutes"]))
                else:
                    actions.extend(self._request(item, delivery.time))
            else:
                actions.append(Action("hold", pack, channel, minutes=self.config["initial_hold_minutes"]))
        return actions

    @staticmethod
    def _within(value, expected, limit):
        return expected is not None and abs(value - expected) <= limit

    def verification_sample(self, delivery, channel, thermal=False):
        row, now = delivery.payload, delivery.time
        physics = self.screen.physics
        state = None if physics is None else physics.packs.get(row["pack"])
        landing = None if state is None else state.landing
        if landing is not None and landing.number != row["landing"]:
            landing = None
        ambient = None if landing is None else landing.ambient
        if ambient is None and physics is not None and physics.ambient is not None and now - physics.ambient[0] <= 30:
            ambient = physics.ambient[1]
        return residual_sample(landing, None if state is None else state.phase,
                               self.channel_readings.get((row["pack"], channel)), ambient, now, row,
                               channel, thermal, self.config["priors"]["scales"])

    def _verify(self, delivery, pending):
        item, row, now = pending.finding, delivery.payload, delivery.time
        pack, channel = item.pack, item.channel
        physics = self.screen.physics
        state = None if physics is None else physics.packs.get(pack)
        landing = None if state is None else state.landing
        if landing is not None and landing.number != row["landing"]:
            landing = None
        available = row["available"] and (item.landing is None or row["landing"] == item.landing)
        physical_match = channel_match = None
        prediction_soc = prediction_temperature = None
        suspect_soc = suspect_temperature = None
        tests = {}
        if available and self.calibration is not None:
            sample = self.verification_sample(delivery, channel, bool(set(item.evidence) & THERMAL_EVIDENCE))
            cells, metric, context = self.calibration["cells"], sample["channel_metric"], sample["context"]
            channel_test = test_residual(cells, metric, context, sample["channel_score"])
            prediction_test = test_residual(cells, f"prediction_{metric}", context, sample["prediction_score"])
            channel_match, physical_match = channel_test["match"], prediction_test["match"]
            prediction_soc, prediction_temperature = sample["prediction_soc"], sample["prediction_temperature"]
            suspect_soc, suspect_temperature = sample["suspect_soc"], sample["suspect_temperature"]
            inconclusive = physical_match is not False and not channel_match and (
                channel_match is None or physical_match is None)
            tests = dict(channel_test=channel_test, prediction_test=prediction_test, sample_elapsed=sample["elapsed"],
                         sample_context=context, verdict_inconclusive=inconclusive)
        elif available:
            limits = self.config["verification"]
            soc, temp = row["soc"], row["pack_C"]
            if landing is not None:
                ambient = landing.ambient
                if ambient is None and physics.ambient is not None and now - physics.ambient[0] <= 30:
                    ambient = physics.ambient[1]
                prediction_soc = landing.energy
                prediction_temperature = landing.cool(now, ambient)
            physical_match = (None if prediction_soc is None or prediction_temperature is None else
                              self._within(soc, prediction_soc, limits["energy_soc"])
                              and self._within(temp, prediction_temperature, limits["cooling_C"]))
            raw = self.channel_readings.get((pack, channel))
            if raw is not None and raw[0] == row["landing"]:
                _, received_at, suspect_soc, suspect_temperature = raw
                if suspect_temperature is not None and prediction_temperature is not None:
                    previous_temperature = landing.cool(received_at, ambient)
                    suspect_temperature += prediction_temperature - previous_temperature
            if channel == "fc_soc":
                channel_match = self._within(soc, suspect_soc, limits["channel_soc"])
            elif channel == "telemetry_update" or set(item.evidence) & THERMAL_EVIDENCE:
                channel_match = self._within(temp, suspect_temperature, limits["channel_C"])
            elif channel == "telemetry_transport":
                cadence = self.screen.cyber.expected.get(pack)
                channel_match = (cadence is not None and cadence.status is not None and cadence.rest is not None
                                 and max(cadence.status, cadence.rest) <= cadence.due + self.screen.cyber.grace
                                 and self._within(soc, suspect_soc, limits["channel_soc"])
                                 and self._within(temp, suspect_temperature, limits["channel_C"]))
            else:
                channel_match = self._within(soc, suspect_soc, limits["channel_soc"])

        key = pack, channel
        if not available:
            case = "unavailable"
            bound = (pack, row["landing"])
            actions = []
            if bound not in self.escalated:
                self.escalated.add(bound)
                actions.append(Action("hold", pack, channel, minutes=self.config["escalation_minutes"]))
        elif channel_match and (self.calibration is None or physical_match is not False):
            case = "false_alarm"
            self.substituted.pop(key, None)
            self.substitution_times.pop(key, None)
            if channel == "fc_soc" and self.safety and self.safety.get("match_d4_fc"):
                self.excluded_fc.discard(pack)
            actions = [Action("restore_channel", pack, channel)]
        elif physical_match and (self.calibration is None or channel_match is False):
            case = "compromised"
            self.substituted[key] = row["landing"]
            self.substitution_times[key] = now
            ceiling = None
            if self.safety is not None:
                ceiling = min(1., prediction_soc + self.safety["prediction_allowance"])
            actions = [Action("substitute_reading", pack, channel, source="independent", soc_ceiling=ceiling),
                       Action("claim_recovery", pack, channel)]
            if state is not None:
                state.soc = row["soc"]
                if landing is not None:
                    if channel == "fc_soc":
                        landing.fc = row["soc"]
                    elif channel in {"rest_sample", "telemetry_transport"}:
                        landing.rest = row["soc"]
                    if channel != "fc_soc":
                        landing.observed_C, landing.thermal_at = row["pack_C"], now
        else:
            case = "physical_fault"
            if self.safety is None or self._diagnosis(item) == "physical fault":
                actions = [Action("quarantine", pack, channel)]
                self.verification_quarantined.add(pack)
                if state is not None:
                    state.quarantined = True
            else:
                actions = []
        self.verifications.append(dict(pack=pack, channel=channel, time=now, started=pending.start,
                                       landing=row["landing"], request=row["request"], available=available, case=case,
                                       physical_match=physical_match, channel_match=channel_match,
                                       independent_soc=row["soc"], independent_temperature=row["pack_C"],
                                       prediction_soc=prediction_soc, prediction_temperature=prediction_temperature,
                                       suspect_soc=suspect_soc, suspect_temperature=suspect_temperature, **tests))
        return actions

    def _remember_reading(self, delivery):
        row, now = delivery.payload, delivery.time
        if delivery.stream == "fc_report":
            if self.calibration is not None:
                now = min(now, row.get("timestamp", now))
            self.channel_readings[row["pack"], "fc_soc"] = row["landing"], now, row["soc"], None
        if delivery.stream != "telemetry":
            return
        pack, landing = row["pack"], row["landing"]
        if row["kind"] == "telemetry_update":
            if row.get("pack_C") is not None:
                self.channel_readings[pack, "telemetry_update"] = landing, now, None, row["pack_C"]
        else:
            reading = landing, now, row["rest_soc"], row["pack_C"]
            self.channel_readings[pack, "rest_sample"] = reading
            self.channel_readings[pack, "telemetry_transport"] = reading

    def _refresh(self, delivery):
        row = delivery.payload
        pack, landing = row.get("pack"), row.get("landing")
        if self.safety is not None and delivery.stream == "supervisor_clock" and self.screen.physics is not None:
            actions = []
            for (target, channel), prior_landing in self.substituted.items():
                state = self.screen.physics.packs.get(target)
                key = target, channel, prior_landing
                if (state is not None and state.flights == prior_landing and state.phase == "ready"
                        and delivery.time >= self.substitution_times[target, channel] + self.safety["valid_minutes"]
                        and key not in self.renewed):
                    refresh = self._request(Finding(channel, target, (), landing=prior_landing),
                                            delivery.time, repeat=True)
                    if refresh:
                        self.renewed.add(key)
                        actions.extend(refresh)
            return actions
        if delivery.stream not in {"fc_report", "telemetry"} or pack in self.pending:
            return []
        for channel in ("fc_soc", "rest_sample", "telemetry_update", "telemetry_transport"):
            key = pack, channel
            previous = self.substituted.get(key)
            if previous is not None and previous != landing and (pack, channel, landing) not in self.requested:
                return self._request(Finding(channel, pack, (), landing=landing), delivery.time)
        return []

    def _request(self, finding, now, *, repeat=False):
        pack = finding.pack
        key = pack, finding.channel, finding.landing
        if (pack in self.pending or pack in self.verification_quarantined or (not repeat and key in self.requested)
                or now + 2 > SHIFT_END):
            return []
        self.requested.add(key)
        self.pending[pack] = Verification(finding, now)
        return [Action("reacquire", pack, finding.channel)]

    def on_delivery(self, delivery):
        self.deliveries += 1
        if self.d5:
            self._remember_reading(delivery)
        findings = self.screen.observe(delivery)
        verification = None
        if delivery.stream == "independent_measurement":
            verification = self.pending.pop(delivery.payload["pack"], None)
        for pack in tuple(self.pending):
            if delivery.time > self.pending[pack].start + 2:
                del self.pending[pack]
        refresh = self._refresh(delivery) if self.d5 else []
        if not findings and verification is None and not refresh:
            return ()
        started = perf_counter_ns()
        actions = refresh + self._respond(delivery, findings)
        if verification is not None:
            actions.extend(self._verify(delivery, verification))
        self.decision_ns += perf_counter_ns() - started
        self.decision_calls += 1
        return tuple(actions)
