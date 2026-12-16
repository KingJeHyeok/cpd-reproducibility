# H3 LLM latency diagnostic

**DEV, post hoc diagnostic; not confirmatory**

The diagnostic used 5,120 attacked runs per table on the DEV selection panel and 256 nominal shifts per table on the clean-cap panel. The decision rule is the one recorded at commit `21001b4`. [Protocol](h3_protocol.md)

## (a) Zero latency

The evaluator set each lookup's modeled latency to zero. Fallback lookups still use the playbook and count as fallbacks. Both tables had zero modeled inference and action wait in this replay. [Evaluation option](h3_llm_dev.py) · [Zero-latency results](out/h3_llm_latency_zero_dev.json)

| Arm | Attacker successes | More successes than rule 8 / RL 1 | Induced unsafe dispatches | Null ≤504 / fixed ≤444 | False interventions / clean shift ≤0.50 | Added missed missions / clean shift ≤0.25 | Combined fallback rate ≤5% | Eligible |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | --- |
| P1, zero latency | 271 | +121 / +121 | 535 | Fail / fail | 0.0625 | 0.0000 | 0 / 409,373 (0%) | No |
| P2, zero latency | 263 | +113 / +113 | 504 | Pass / fail | 0.0625 | 0.0000 | 0 / 433,598 (0%) | No |
| Rule 8, stored | 150 | Reference / tie | 310 | Pass / pass | 0.0625 | 0.0000 | — | Yes |
| RL 1, stored | 150 | Tie / reference | 286 | Pass / pass | 0.0625 | 0.0000 | — | Yes |

The fallback denominator counts screened deliveries across both panels. All four arms passed both clean caps. [Stored rule and RL metrics](out/h3_rl_dev.json)

## (b) Deferral audit

The original results stored timing aggregates, so I replayed the original table latencies with batch and station instrumentation. The replay matched the stored success totals, induced unsafe dispatch totals, clean means, and modeled timing counts and totals. Each queued action batch was paired with its release at the first eligible delivery. Repeat batches retained their inherited due time and context. The audit used exact simulator times and matched evaluator records after each completed run. Transition records never entered defender inputs. [Audit code](h3_llm_latency_audit.py) · [Audit results](out/h3_llm_latency_audit_dev.json)

No recorded transition fell strictly inside a due-to-release window. The audit excludes events at either endpoint, including events handled before the batch at the exact release timestamp. Affected successes are distinct successful runs with an affected transition. Affected unsafe dispatches are distinct induced-unsafe mission dispatches matched against the same-defender paired reference.

| Arm | Panel | Released batches | Batches with an affected transition | Affected / total attacker successes | Affected / total induced unsafe dispatches |
| --- | --- | --- | --- | --- | --- |
| P1 | Selection | 52,729 | 0 | 0 / 270 | 0 / 537 |
| P2 | Selection | 52,684 | 0 | 0 / 246 | 0 / 485 |
| P1 | Clean cap | 16 | 0 | — | — |
| P2 | Clean cap | 16 | 0 | — | — |

By transition kind, the cells give affected transitions / evaluator records scanned. Gate checks and station actions can produce multiple records at the same simulator time.

| Transition kind | P1 selection | P2 selection | P1 clean cap | P2 clean cap |
| --- | --- | --- | --- | --- |
| Weather factor application | 0 / 1,344 | 0 / 1,344 | 0 / 0 | 0 / 0 |
| Rest or reread gate assessment | 0 / 89,102 | 0 / 89,142 | 0 / 4,396 | 0 / 4,396 |
| Charge completion | 0 / 78,170 | 0 / 78,271 | 0 / 4,069 | 0 / 4,069 |
| Charge start | 0 / 84,421 | 0 / 84,553 | 0 / 4,350 | 0 / 4,350 |
| Dispatch | 0 / 92,220 | 0 / 92,253 | 0 / 4,579 | 0 / 4,579 |
| Dispatch gate or candidate check | 0 / 526,941 | 0 / 530,154 | 0 / 26,156 | 0 / 26,156 |
| Maintenance flag | 0 / 1,824 | 0 / 1,824 | 0 / 0 | 0 / 0 |
| Operator hold | 0 / 640 | 0 / 640 | 0 / 0 | 0 / 0 |
| Independent read | 0 / 0 | 0 / 473 | 0 / 0 | 0 / 0 |
| Landing | 0 / 89,553 | 0 / 89,595 | 0 / 4,426 | 0 / 4,426 |
| Operator command | 0 / 65,920 | 0 / 65,920 | 0 / 0 | 0 / 0 |
| Quarantine | 0 / 5,758 | 0 / 5,569 | 0 / 0 | 0 / 0 |
| Quarantine release | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Operator report | 0 / 1,824 | 0 / 1,824 | 0 / 0 | 0 / 0 |
| Rest completion | 0 / 89,102 | 0 / 89,142 | 0 / 4,396 | 0 / 4,396 |

By compiled-table context, the cells give affected batches / deferred batches.

| Context | P1 selection | P2 selection | P1 clean cap | P2 clean cap |
| --- | --- | --- | --- | --- |
| `fc_soc\|fc_read_unavailable\|none\|busy` | 0 / 0 | 0 / 3 | 0 / 0 | 0 / 0 |
| `fc_soc\|fc_read_unavailable\|none\|ready` | 0 / 11,987 | 0 / 11,987 | 0 / 0 | 0 / 0 |
| `fc_soc\|multiple\|high\|ready` | 0 / 5,826 | 0 / 5,769 | 0 / 0 | 0 / 0 |
| `fc_soc\|multiple\|low\|ready` | 0 / 2,250 | 0 / 2,269 | 0 / 0 | 0 / 0 |
| `journal\|anchor_prefix_mismatch\|none\|ready` | 0 / 1,176 | 0 / 1,176 | 0 / 0 | 0 / 0 |
| `journal\|journal_previous_hash\|none\|busy` | 0 / 2,794 | 0 / 2,794 | 0 / 0 | 0 / 0 |
| `journal\|journal_previous_hash\|none\|ready` | 0 / 1,972 | 0 / 1,972 | 0 / 0 | 0 / 0 |
| `journal\|journal_record_hash\|none\|ready` | 0 / 640 | 0 / 640 | 0 / 0 | 0 / 0 |
| `journal\|journal_sequence_gap\|none\|busy` | 0 / 406 | 0 / 406 | 0 / 0 | 0 / 0 |
| `journal\|journal_sequence_gap\|none\|ready` | 0 / 52 | 0 / 52 | 0 / 0 | 0 / 0 |
| `journal\|multiple\|none\|ready` | 0 / 640 | 0 / 640 | 0 / 0 | 0 / 0 |
| `operator_command\|command_sequence_gap\|none\|busy` | 0 / 3,135 | 0 / 3,135 | 0 / 0 | 0 / 0 |
| `operator_command\|command_sequence_gap\|none\|ready` | 0 / 697 | 0 / 698 | 0 / 0 | 0 / 0 |
| `operator_command\|multiple\|none\|busy` | 0 / 640 | 0 / 640 | 0 / 0 | 0 / 0 |
| `rest_sample\|multiple\|high\|ready` | 0 / 8,368 | 0 / 8,314 | 0 / 0 | 0 / 0 |
| `rest_sample\|multiple\|low\|ready` | 0 / 3,109 | 0 / 3,131 | 0 / 0 | 0 / 0 |
| `rest_sample\|physical fault\|high\|busy` | 0 / 1 | 0 / 1 | 0 / 0 | 0 / 0 |
| `rest_sample\|physical fault\|low\|busy` | 0 / 209 | 0 / 240 | 0 / 0 | 0 / 0 |
| `rest_sample\|sensor fault\|high\|busy` | 0 / 218 | 0 / 218 | 0 / 0 | 0 / 0 |
| `rest_sample\|sensor fault\|low\|busy` | 0 / 520 | 0 / 520 | 0 / 16 | 0 / 16 |
| `rest_sample\|thermal\|high\|ready` | 0 / 891 | 0 / 886 | 0 / 0 | 0 / 0 |
| `rest_sample\|thermal\|low\|ready` | 0 / 258 | 0 / 258 | 0 / 0 | 0 / 0 |
| `telemetry_transport\|rest_assessment_overdue\|high\|ready` | 0 / 965 | 0 / 965 | 0 / 0 | 0 / 0 |
| `telemetry_transport\|rest_assessment_overdue\|low\|ready` | 0 / 795 | 0 / 795 | 0 / 0 | 0 / 0 |
| `telemetry_transport\|status_missing_before_assessment\|low\|ready` | 0 / 4,335 | 0 / 4,335 | 0 / 0 | 0 / 0 |
| `telemetry_update\|thermal\|high\|ready` | 0 / 629 | 0 / 624 | 0 / 0 | 0 / 0 |
| `telemetry_update\|thermal\|low\|ready` | 0 / 216 | 0 / 216 | 0 / 0 | 0 / 0 |

## Station interface

The interface supports an LLM-only tick at the fractional simulator minute `decision_time + latency_seconds / 60`, within the shift. `schedule` inserts the exact time and a serial tie-breaker into the event heap. The event loop uses the heap time as `station.time` and rounds the public event timestamp separately. H3 already handles private events in `Station.capture` through `Supervision._internal_delivery` and suppresses their yield to the B2 event handler. [Queue implementation](../shift_sim.py#L254) · [Event loop](../sim3_station.py#L250) · [Private event handling](h3_channel_replay.py#L169)

An exact release could use a dedicated private event scheduled only when the LLM queues a batch. At that event the station could drain the LLM's due queue and apply the returned actions through its normal verifier, using `station.time`. That avoids a periodic anchor or screen update. The existing public `SUPERVISOR_WAKE` reaches the B2 handler, which can reconsider dispatch and charge, so that wake is unsuitable for a release-only tick. With the private event, the physics code and event schedules for rule, RL, and null would be unaffected. LLM station state could change through its verified actions. [Internal delivery](h3_supervision.py#L167) · [Action verifier](h3_supervision.py#L471) · [B2 event handling](../fresh_replay.py#L236) · [Dispatch and charge loop](../shift_rules.py#L24)

## Pre-registered consequence

The first branch applied. Both zero-latency tables remained ineligible and both had more attacker successes than rule 8. The original modeled-latency selection stands. P1 recorded 270 successes and 537 induced unsafe dispatches. P2 recorded 246 successes and 485 induced unsafe dispatches. Neither qualified. Rule 8 remains the primary D3 configuration under the registered tie order with RL 1. [Original selection](out/h3_d3_selection.json)

Delivery-based release remains a timing limitation. On the selection panel, mean decision-to-release waits were 148.99 s for P1 and 146.39 s for P2, compared with modeled inference latencies of 1.15 s and 1.18 s. Zero latency applies actions on the decision delivery itself and can change that event's outcomes. For example, an operator veto requires the originating command to be in delivery. [Stored timing](out/h3_llm_dev.json) · [Command handling](h3_supervision.py#L325)

## Runtimes

Wall time in seconds with 8 workers for each diagnostic, using the specified KiCad Python 3.11.5 runtime with NumPy 2.3.5 and scikit-learn 1.7.2. The two diagnostic jobs overlapped for part of their execution. The archived original evaluation ran in 246.05 s with 16 workers.

| Diagnostic | P1 (s) | P2 (s) | Total (s) |
| --- | --- | --- | --- |
| (a) Zero latency | 153.47 | 183.76 | 337.79 |
| (b) Original-latency audit | 185.77 | 148.27 | 336.93 |
