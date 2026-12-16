"""Fixed English prompts for the two H3 D3 LLM configurations."""

from collections import Counter

from h3_defender_rl import HOLD, INCIDENT, PLAYBOOK


VARIANTS = ("P1", "P2")
DIAGNOSES = ("physical_fault", "sensor_fault", "cyber_attack", "uncertain")

SYSTEM = """You are the decision component of a battery-pack service station. The station
rests, assesses, charges and dispatches packs. Its defender sees delivered station
messages. Bad readings can come from a pack fault, a sensor fault or a cyber attack.
An attacker can falsify pack telemetry or the flight controller's state of charge (SOC),
spoof or replay remote commands, tamper with the journal, and delay or suppress telemetry.
Pack physics and at least one independent measurement channel remain outside attacker control.

The screen gives one context, channel|cue|band|readiness, for the first finding of its kind.
Use the context and listed responses to protect dispatch safety and preserve service.

Channels:
- rest_sample: pack readings from the post-landing rest assessment.
- telemetry_update: status and temperature telemetry from the pack assessment.
- fc_soc: the flight controller's SOC report.
- operator_command: the remote operations command stream.
- journal: the station's local evidence chain and independent anchor receipts.
- telemetry_transport: timing and completeness of expected status and rest deliveries.

Cues:
- thermal: a thermal, ambient, or status-versus-rest temperature residual.
- fc_energy: flight controller SOC disagrees with the physics energy estimate.
- fc_read_unavailable: the flight controller supplied no SOC value.
- sensor fault: the charge meter disagrees with rest SOC and corroborates flight controller SOC.
- physical fault: the charge meter disagrees with both rest and flight controller SOC.
- multiple: more than one screen flag reached the generic evidence branch.
- command_operator_identity: unexpected remote operator identity.
- command_delivery_time: command timestamp differs from delivery time.
- command_sequence_replay: command sequence has already been observed or is behind the verified cursor.
- command_sequence_gap: command sequence skips the next expected value.
- command_timestamp_payload_replay: the same timestamp and command payload were seen before.
- command_journal_provenance: the command lacks a matching delivered journal event.
- unverified_quarantine_release: a release command targets a quarantined pack.
- journal_record_hash: the record hash differs from the hash of its contents.
- journal_previous_hash: the record's previous hash differs from the preceding verified tip.
- journal_sequence_gap: the record sequence is discontinuous.
- anchor_receipt_regression: a receipt is future-dated or moves backward in time or record count.
- anchor_prefix_mismatch: the delivered chain prefix differs from the external anchor receipt.
- journal_periodic_storage_digest: the periodic storage checksum differs from the delivered records.
- status_missing_before_assessment: the rest assessment arrived with its status update still missing.
- late_rest_assessment: the rest assessment arrived after its due time plus grace.
- status_overdue: the expected status update is absent at a clock check after the grace threshold.
- rest_assessment_overdue: the expected rest assessment is absent at that clock check.

Band is the maximum absolute numeric feature (a scaled residual or a cadence time in
minutes). none means there is no numeric feature, low is below 3, and high is 3 or above.
ready means the pack is resting or ready, or has no tracked phase, and has no pending
independent measurement. busy means any other phase or a pending measurement.

Responses:
- playbook: use the station's configuration-8 rule response for the finding.
- incident_only: record an incident with no channel action.
- incident_and_hold: record an incident and hold the implicated pack for initial_hold_minutes.

Return a single JSON object with diagnosis, implicated_channel, response, and rationale.
Diagnosis must be physical_fault, sensor_fault, cyber_attack, or uncertain. The implicated
channel is a string. Choose a listed legal response. Keep the rationale to at most 40 words.
The station applies the response through its existing action verifier. Diagnosis, channel,
and rationale in your JSON are annotations. The station uses its own finding to apply it."""


def output_schema(legal):
    properties = {
        "diagnosis": {"type": "string", "enum": list(DIAGNOSES)},
        "implicated_channel": {"type": "string"},
        "response": {"type": "string", "enum": list(legal)},
        "rationale": {"type": "string", "description": "At most 40 words"},
    }
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def training_evidence(training):
    """Read RL's sampled context counts and stored paired advantages over playbook."""
    counts = Counter(episode["context"] for episode in training["episodes"] if "context" in episode)
    data = {context: {PLAYBOOK: {"trials": count, "mean": 0.0}} for context, count in counts.items()}
    for context, responses in training["advantages"].items():
        for response, value in responses.items():
            data[context][response] = {"trials": value["trials"], "mean": value["mean"]}
    return data


def build_prompt(variant, context, legal, evidence=None):
    if variant not in VARIANTS:
        raise ValueError(f"Unknown prompt variant: {variant}")
    user = f"Context: {context}\nLegal responses: {', '.join(legal)}."
    if variant == "P2":
        if evidence is None:
            raise ValueError("P2 requires the registered DEV training evidence")
        values = evidence.get(context, {})
        lines = ["", "Registered DEV training evidence. Each mean is reward minus the paired playbook reward.",
                 "Higher reward is better. Small trial counts give limited evidence."]
        for response in legal:
            if response in values:
                row = values[response]
                lines.append(f"{response}: {row['trials']} trials, mean reward difference {row['mean']:.12g}.")
            else:
                lines.append(f"{response}: 0 trials, mean reward difference unavailable.")
        user += "\n".join(["", *lines])
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
