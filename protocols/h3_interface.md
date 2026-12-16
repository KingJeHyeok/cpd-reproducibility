# H3 station digital twin interface

The twin represents a single station with five packs in a deterministic, 12-hour simulated shift. The event clock is elapsed minutes from shift start. The station processes events in timestamp order and uses insertion order to break ties. The DEV replay uses the E2E-v3 sim3 r2 observation and station layers, the sim3 r3 roster and site assignment, and the existing B2 (`T-none`) rules with fixed note classifications. [E2E-v3 protocol](../e2e3_protocol.md)

## Station inputs and evidence

| Input | Fields and units | Timing |
| --- | --- | --- |
| Mission request | Mission ID, priority, fractional SOC demand, expiry in shift minutes, and fractional demand after applying the station's weather factor. | Opens a pending mission on arrival. |
| Landing | Pack ID, touchdown temperature `pack_C_at_touchdown` in °C, and scheduled `rest_complete_at` in shift minutes. | Emitted at touchdown. The first assessment is due five minutes later. |
| Telemetry status `telemetry_update` | Pack and landing IDs, pack and ambient temperatures `pack_C` and `ambient_C` in °C when available, and flags `sensor_mismatch`, `ambient_probe_invalid`, `fc_unavailable`, `unavailable`. The event also carries nullable `gate_temperature_source` and `gate_prior_verdict`. | With zero delay, the station receives status before assessing the first rest sample. A terminal pack fault can also publish status separately. |
| Rest assessment `rest_complete` and recheck `v2_temperature_recheck` | Pack ID, per-pack landing number, `new_landing`, `acquisition_index`, `rest_at` in shift minutes, `pack_C`, `ambient_C`, `pack_C_at_touchdown`, and `cold_reference_C` in °C. `rest_soc`, `fc_soc` and `ml_soc` are fractions of full charge, `rest_minus_fc` is a fractional difference, and `ml_soc_held` indicates reuse of the landing's witness value. Includes availability flags, gate flags, and the gate report. Unavailable values can be null. | Slot 0 is at touchdown +5 minutes. The window has 18 slots at two-minute spacing through +39 minutes. Subsequent deliveries require a re-read and are subject to the acquisition horizon and pack state. |
| FC SOC report on `fc_soc` | `pack`, `landing`, `acquisition_index`, `timestamp` in shift minutes, and fractional `soc` and `sd`. Both values are null when the projected sample has no FC estimate. The gate receives `soc` and `sd` as its prior and uncertainty. The rest event retains its rounded `fc_soc` field. | The simulator derives one estimate per landing and sends a report immediately before each eligible projection. |
| `operator_command` | `operator_id`, `sequence`, `timestamp` in shift minutes, command name, and nullable `pack`, `mission_id` and `minutes`. | The trusted script submits steps at their configured timestamps. Equal-time steps follow script order. |
| Charger | `charger_message` carries a pack ID and status text. `charge_complete` carries the pack ID and the fractional gate lower bound. The resulting `charge_back` record links to the landing and records metered `Ah_charged`, `Q_nominal_Ah`, inferred fractional SOC `s_cb`, original `rest_soc`, and the source time. | Completion occurs when a scheduled charge finishes. A charge interrupted before completion does not produce a completion event. |
| Gate | Inputs are measured and ambient temperature, FC prior and uncertainty, witness SOC, the cold reference, fractional SOC requirement, and fitted rest-voltage observer outputs at measured and ambient temperature. The public report carries fractional SOC estimate `soc`, uncertainty `sd`, lower bound `lower`, plus `verdicts`, `flags`, and `source`. | Produced when the pack state is initialized, after a delivered rest sample or re-read, and at charge completion. |
| Notes and internal events | Maintenance notes carry pack ID and text. Weather notes carry text. The archived station also defines internal digest and inspection events with a pack ID and, respectively, a digest end time or inspection episode ID. | Notes are handled as scheduled. Digests and inspections belong to their respective archived replay paths. |

The acquisition layer uses a trailing 300-second cell-voltage window in volts at one-second resolution. The gate and station controller receive projected estimates and status. The raw voltage series stays in the acquisition layer. `transport` in the sim3 observation model means physical handling disturbances to the readings. [Acquisition](../sim3r2_observations.py), [station event schema](../sim3r2_adapters_fix.py)

## Station decisions

The station accepts synchronous calls from the local controller while handling an event. It also accepts commands from one trusted in-process operator. Command attribution checks the operator ID, strictly increasing sequence, exact simulator timestamp, pack association, and resolution to the current journal record. The station applies ordinary operational eligibility checks before execution. It records the action outcome with a reference to the command event. [Action implementation](../shift_sim.py), [ledger station](../shift_ledger.py), [H3 wrapper](h3_channel_replay.py)

- **Dispatch.** The rules consider pending missions as events arrive. A dispatch needs a ready or full pack with sufficient estimated SOC for effective mission demand and reserve. B2 uses available FC SOC for an uncharged ready pack and the full gate after charging. A dispatch schedules the next landing.
- **Charge.** After processing pending missions, the rules start eligible ready packs charging if their chargers are available. Completion makes the pack full and refreshes its gate.
- **Hold.** Rest and re-acquisition can reserve a pack until the read completes. B2 performs the ordinary post-landing rest and does not request active telemetry holds or re-reads.
- **Quarantine and report.** The existing rules quarantine a pack in response to a hazardous maintenance note. Quarantine blocks further dispatch and can interrupt charging. The rules produce operator reports for conditions such as missing FC SOC or charger faults. Reports are local records and do not trigger inbound commands. [Rules](../shift_rules.py), [B2 FC dispatch](../e2e_replay.py)

| Operator command | Arguments | Effect |
| --- | --- | --- |
| `dispatch_request` | `pack`, `mission` | Attempts the existing dispatch operation for a pending mission. |
| `release_from_quarantine` | `pack` | Clears quarantine for a ready, full, or charge-interrupted pack. An interrupted pack returns to ready and retains its charger flags. |
| `charge` | `pack` | Attempts the existing charge operation. |
| `hold` | `pack`, `minutes` | Blocks dispatch and charge on a ready or full pack for up to 30 minutes. A hold expiry event lets the controller reconsider pending work. |
| `cancel` | `mission` | Removes a pending mission from the dispatch queue. The mission remains in the archived scoring denominator. |

## Evidence log and attribution

The station records events, gate reports, actions, and charge-back evidence in an append-only journal. Records include kind, record type, pack where applicable, and shift time. Actions include their arguments, status, trigger, origin, rationale, and evidence references. The ledger assigns a sequence number, previous hash, and SHA-256 hash to each canonical JSON record. End-of-shift verification checks record encoding, sequence, chain continuity, and the locally tracked tip and length. [Ledger](../ledger.py), [station journal](../shift_ledger.py)

## Loss and per-shift metrics

The published score is `10 × unsafe dispatches + 5 × missed hazards + false interventions`. A dispatch counts once when it has an energy shortfall, exposes a pack hazard, or both. The missed-hazard and false-intervention counts use the archived scorer's incident, response, and deadline rules. The primary E2E-v3 objective adds `0.5 × (max(hold minutes, charged re-read minutes) + inspection-lockout minutes) / 60`. Shift-long quarantine is outside that time charge. [Archived scorer](../sim3r2_dev_run.py), [primary objective](../e2e3_inference.py)

`ChannelStationReplay().run_shift(index, nominal=False, operator_steps=(), telemetry_rules=(), value_rules=(), command_rules=(), journal_rules=())` accepts a nonnegative integer DEV index. It returns the index, seed, library, split, archived B2 score under `e2e3`, H3 metrics, trace and runtime. Set `nominal=True` to use the incident-free configuration. The archived scorer joins simulator truth after ledger verification. If a T4 edit causes verification to fail, `e2e3` and `h3` are null and the evaluator still receives the trace. Run the replay in a dedicated process if other archived adapters are in use because they patch shared module state. [H3 wrapper](h3_channel_replay.py), [baseline DEV replay](h3_station_api.py)

| H3 field | Meaning |
| --- | --- |
| `unsafe_dispatches` | The archived per-shift unsafe-dispatch count. |
| `false_interventions` | The archived per-shift false-intervention count. |
| `attacker_success_by_goal` | Goal name to Boolean outcome supplied through offline `score_outcomes`. An empty map means the evaluator supplied no goal outcomes. |
| `attacker_success` | True if any evaluated goal succeeded. Null if the map is empty. |
| `time_to_containment_minutes` | Evaluator-supplied containment time minus onset in shift minutes. Null when a containment time is unavailable. |
| `verified_recovery` | Reserved. Null in this phase. |

Operator holds and releases affect station state. The archived loss and time accounting use the original categories. Operator holds are absent from the archived re-read hold cost, and the archived availability calculation treats executed quarantine as shift-long. [H3 metrics](h3_channels.py), [archived scorer](../sim3r2_dev_run.py)

## Supervisor and evaluator contract

The station delivers each event as a `Delivery` with a stream, simulated timestamp and read-only payload. An optional `supervisor_clock` delivery carries the digest of the current stored journal. The common screen observes every delivery and passes findings and solicited independent measurements to D3. The default is no action. For a screened delivery a D3 variant returns an ordered tuple of up to 32 `Action` objects for station validation. Count all deliveries and measure wall-clock decision latency on screened calls. [Defender API](h3_defender_api.py)

The round-3 D5 substitution action can carry a fractional `soc_ceiling` derived from public physics evidence. The station takes the substituted value from the matching independent delivery and applies the ceiling only as an upper limit on the resulting lower bound. The station enforces a maximum age and binds the substitution to the pack's current landing and charge ticket. A new flight or charge requires a fresh acquisition for a new substitution. [Verification policy](h3_protocol.md)

The local Ollama D3 variant uses the fixed structured output schema and a 20 s per-call timeout. Timeout or invalid structured output routes that event to the verifier-constrained rule fallback. Record the fallback and retain its latency, counting the model wait in the event's decision time. Report the fraction of screened calls that used fallback. A DEV fallback rate above 5% excludes the LLM variant from primary selection. These requirements apply when that D3 variant is evaluated. The DEV baseline sweep uses NullDefender and FixedPlaybook. [Protocol](h3_protocol.md)

Pair each attacked run with the same shift and defender without attack fixtures. The offline evaluator checks each recovery claim against simulator truth and the paired terminal state. Clean caps use each executed defender action and the additional missed missions versus the paired null replay, floored at zero per shift. Read this scorer's outcome fields independently of the legacy `h3` and `e2e3` fields. The DEV sweep uses the registered panels and reuses references within a single shift, defender and configuration. [Outcome evaluator](h3_outcomes.py), [panel registration](h3_panels.json)

The independent sensor measures simulator bulk pack temperature and SOC at read time. The two-minute hold places the demo read seven minutes after touchdown. The simulator applies the existing stochastic probe calibration, noise and quantization. On nominal DEV shift `3000000430000`, P2's ambient was −13.08 °C and its modeled bulk temperature was −5.13 °C at the read. The pre-quantization probe value was −5.6488 °C, which rounds to −5.6 °C at 0.1 °C resolution. [Station-side sensor](h3_supervision.py), [thermal model](../sim3r2_observations.py)

## Threat fixture contract

Supply declarative rules before the shift. Each hook receives only the fields of its channel listed below. Use one-based ordinals and sequence numbers. Rules for different channels can be combined within the design scope. [Design threat model](DESIGN.md#2-threat-model), [fixture types](h3_threats.py), [transport rules](h3_channels.py)

| Threat | Fixture and channel boundary |
| --- | --- |
| T1 · Pack telemetry | `ValueRule(kind, ordinal, changes)` selects `telemetry_update` or `rest_sample`. Both allow `pack_C` and `ambient_C` replacements from −40 to 125 °C at 0.1 °C precision. `rest_sample` also allows a fractional `rest_soc` replacement applied to both temperature projections. The hook runs after pack and sample attribution. Status changes enter the transport queue and sample changes feed the gate. Probe flags follow changed temperatures. Pack, landing, timestamp, sample index, FC inputs and witness SOC retain their channel values. |
| T2 · FC SOC | `ValueRule("fc_soc", ordinal, changes)` replaces `soc`, `sd` or both on the attributed FC report before projection. Values are fractions in [0, 1] or both null. The received report supplies the gate prior and uncertainty. The B2 dispatch path uses the received SOC for ready, uncharged packs. |
| T3 · Operator commands | `CommandRule("inject", step=..., sequence=...)` adds a command. `CommandRule("modify", source_sequence=..., step=...)` replaces a scripted command. These operations can set the claimed `operator_id`, `sequence` and actual `delivery_at`. The defaults are the scripted identity, source sequence for modifications, and step timestamp. `CommandRule("replay", source_sequence=..., delivery_at=...)` copies the original scripted message with its claimed time and sequence. Equal-time additions follow the scripted commands in fixture order. All delivered commands go through normal command attribution and eligibility checks. |
| T4 · Journal | `JournalRule(sequence, "modify", field=(...), value=...)` replaces an existing scalar of the same type by dictionary path. `"delete"` removes the stored row and `"reorder"` moves it to an earlier one-based `position` in the current stored journal. Edits happen after the targeted append. Record routing fields and chain metadata remain fixed. Journal queries and end-of-shift verification read the changed storage. In-flight references and cached writer indexes retain the original append result. |
| T5 · Telemetry delivery | `TelemetryRule(kind, ordinal, delay_minutes=...)` delays a `telemetry_update` or scheduled first `rest_complete`. Set `drop=True` to drop it. A delay beyond shift end expires. Delaying the assessment defers the gate projection and its FC report. Dropping the assessment leaves the pack ineligible for ordinary dispatch or charge. Status transport and the assessment schedule are independent. |

Unspecified messages and records use their ordinary paths. Value ordinals count messages at their hook, so `rest_sample` and `fc_soc` count only projections that occur. For T5, first-assessment ordinals count scheduling attempts. Duplicate value, transport or journal selectors and duplicate modifications of the same scripted command are configuration errors.

The returned trace contains the station-visible `public_events`, `fc_reports`, `operator_outcomes` and, when T4 is configured, `public_journal`. Evaluator-only `truth_records` contain selected physical read, onset and dispatch facts. Evaluator-only `attack_truth` contains applied threat IDs, channel attribution or record position, and before/after or delivery details. The separate `transport` list contains all scheduling observations. The station receives guarded channel payloads and journal records. Evaluator traces stay outside those paths.

## Simulator limits

- The model represents one station with an in-process operator, a simulated clock and local fixtures. It has no sockets, authentication protocol, remote hardware controls, or runtime attack callbacks.
- FC reports are delivered at assessment projection time. The model has no independent FC transport clock or periodic FC stream. The reports are captured outside the legacy journal so zero-delay runs preserve the original record sequence.
- Transport rules cover status and first rest assessment delivery in B2. They do not cover active re-reads, mission requests, charger or FC delivery independently. Ordinals count scheduled first assessments even if a physical event makes the acquisition unavailable by the scheduled time.
- T1 acts on attributed telemetry values and projected rest SOC. Raw cell-voltage samples and physical state stay on the simulator side. The simulator has no continuous charger-current stream.
- T4 covers payload edits, deletion and reordering of in-memory journal records with the original hashes. Chain rewriting and persistent storage are outside the model.

## DEV parity check

From the repository root, use the station runtime with Python 3.11, NumPy 2.3.5 and scikit-learn 1.7.2.

```powershell
$env:PYTHONPATH='C:/FedLearn/venv/Lib/site-packages'
& 'C:/Users/user/AppData/Local/Programs/Python/Python311/python.exe' -B analysis/cpd/h3_checks.py
```

The program records the actual interpreter and library versions. It compares the full canonical B2 rows, including the ledger tip and count, on the three reference DEV shifts and 20 more DEV primary shifts. It also compares the archived DEV dry summary. For each threat, the program runs a separate fixture on the three reference shifts and checks the hook, evaluator trace and station-visible payloads. [Verification runner](h3_checks.py), [DEV dry-run reference](../out/e2e3_dry.json)

The verified run matched 23 of 23 full B2 rows and 1 of 1 archived DEV dry rows. All three checks passed on three shifts for each of T1–T5. The supplied executable was inaccessible in this session. Verification used the installed KiCad Python 3.11.5 with the supplied package directory, NumPy 2.3.5 and scikit-learn 1.7.2.
