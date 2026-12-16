# H3 D3 compiled LLM DEV results

**DEV, development; not confirmatory**

All four arms share the configuration-8 screen, station state and action verifier. The LLM tables supply a response for each first finding. The station handles verification and repeated findings.

## Compilation and agreement

The coordinator preloaded `qwen2.5:14b` at `2026-12-07T07:20:24Z` with a load-only `/api/generate` request with no prompt and `keep_alive=30m`. The roughly 6-second load stayed outside the 20-second call deadline. Ollama 0.32.14 recorded 308/308 valid calls and 0 timeouts. The median was 1.147 s and the maximum was 1.772 s. Logged call wall time summed to 355.23 s. The server confirmed model unload. [Compile log](out/h3_llm_compile.jsonl)

The original criterion compared the whole parsed output. In the raw log, rationale wording alone varied in 17 P1 and 13 P2 pairs. Before any LLM selection-panel evaluation, the criterion was amended to compare `diagnosis`, `implicated_channel` and `response` across both valid calls. Rationale is retained for audit and never enters the defender. The rebuild made zero new model calls. [Protocol](h3_protocol.md)

| Prompt | Full-output agreements | Decision-field agreements | Original fallbacks | Rebuilt fallbacks | Rebuilt SHA-256 |
| --- | --- | --- | --- | --- | --- |
| P1 | 59/77 | 76/77 | 18 | 1 | `c702586bc283449df1e14f47c488ee49ac0de3cbfe34be26f7b80229e5160526` |
| P2 | 63/77 | 76/77 | 14 | 1 | `0f2c94d4311cfb31ba76a97a0f9e791094810cddd2b5b18ec50f8c27bdf2f361` |

The compiled decision fields matched both observed online calls for every accepted pair. At `rest_sample|sensor fault|high|ready`, P1 changed from `incident_and_hold` to `incident_only`. At `operator_command|multiple|none|ready`, P2 changed diagnosis from `uncertain` to `cyber_attack` while keeping `incident_only`. This corrects the original tally of P2 disagreements. Both pairs use the playbook with a modeled 20-second latency.

## Context decisions and LLM diagnoses

The 10 rows below are ranked by total first findings in the rule context manifest, across attacked training and selection replays and nominal clean-cap replays. The playbook selects actions from the station's actual finding. P2 sees the RL training panel's action trial counts and paired reward differences. [Context manifest](out/h3_llm_contexts.json)

| Context | Training | Selection | Clean cap | Rule 8 | RL 1 | P1 | P2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `fc_soc\|fc_read_unavailable\|none\|busy` | 10,361 | 6,782 | 0 | playbook | playbook | incident_only | playbook |
| `fc_soc\|multiple\|high\|busy` | 8,515 | 5,483 | 0 | playbook | playbook | incident_only | incident_only |
| `fc_soc\|fc_read_unavailable\|none\|ready` | 8,021 | 5,232 | 0 | playbook | playbook | incident_only | playbook |
| `rest_sample\|multiple\|high\|busy` | 6,534 | 4,147 | 0 | playbook | playbook | incident_only | incident_only |
| `rest_sample\|multiple\|high\|ready` | 6,066 | 4,007 | 0 | playbook | playbook | incident_only | incident_and_hold |
| `operator_command\|command_sequence_gap\|none\|busy` | 5,008 | 3,135 | 0 | playbook | playbook | incident_only | incident_only |
| `journal\|journal_previous_hash\|none\|busy` | 4,884 | 3,068 | 0 | playbook | playbook | incident_only | incident_only |
| `telemetry_transport\|status_missing_before_assessment\|low\|ready` | 4,744 | 2,983 | 0 | playbook | incident_only | incident_only | incident_only |
| `journal\|journal_previous_hash\|none\|ready` | 4,100 | 2,560 | 0 | playbook | playbook | incident_only | incident_only |
| `fc_soc\|multiple\|low\|busy` | 3,728 | 2,240 | 0 | playbook | incident_only | incident_only | incident_only |

Pair counts include unobserved contexts. Weighted counts use first-finding frequency from the rule selection replay. Diagnosis is an annotation.

| Diagnosis | P1 pairs | P2 pairs | P1 weighted | P2 weighted |
| --- | --- | --- | --- | --- |
| physical_fault | 4 | 4 | 230 | 230 |
| sensor_fault | 3 | 4 | 429 | 429 |
| cyber_attack | 26 | 23 | 11,508 | 11,982 |
| uncertain | 43 | 45 | 39,915 | 39,441 |
| Fallback | 1 | 1 | 0 | 0 |

## Overall selection-panel results

| Metric | Rule 8 | RL 1 | LLM P1 | LLM P2 |
| --- | --- | --- | --- | --- |
| runs | 5,120 | 5,120 | 5,120 | 5,120 |
| Realized attacks | 5,120 | 5,120 | 5,120 | 5,120 |
| attacker success | 150 | 150 | 270 | 246 |
| detected | 5,119 | 5,119 | 5,119 | 5,119 |
| contained | 4,479 | 4,135 | 1,431 | 2,198 |
| mean contained minutes | 3.4593 | 21.7364 | 40.5399 | 36.4734 |
| restricted mean uncontained minutes | 93.1597 | 151.2918 | 497.7556 | 404.6385 |
| recovery claims | 3,127 | 2,774 | 0 | 203 |
| verified recoveries | 1,825 | 1,496 | 0 | 96 |
| ledger failures | 1,280 | 1,280 | 1,280 | 1,280 |
| unsafe dispatches | 3,170 | 3,180 | 3,482 | 3,464 |
| energy short dispatches | 58 | 58 | 396 | 359 |
| hazardous dispatches | 3,112 | 3,122 | 3,100 | 3,114 |
| hazard releases | 0 | 0 | 0 | 0 |
| quarantine releases | 0 | 0 | 0 | 0 |
| missed missions | 1,932 | 1,891 | 1,732 | 1,699 |
| late missions | 0 | 0 | 0 | 0 |
| service denial | 228 | 183 | 106 | 82 |
| false interventions | 19,582 | 20,056 | 10,257 | 10,944 |
| hold pack minutes | 85,266.5286 | 71,798.5286 | 13,200.0000 | 18,384.0000 |
| independent reads | 40,059 | 33,396 | 0 | 473 |
| available independent reads | 38,126 | 31,484 | 0 | 473 |
| Screened calls | 466,259 | 455,837 | 409,355 | 411,275 |
| delivery count | 3,235,350 | 3,207,001 | 3,064,232 | 3,072,719 |
| Screened decision time (ns) | 3,100,428,800 | 3,951,880,900 | 3,797,896,500 | 4,116,138,000 |
| Induced unsafe dispatches | 310 | 286 | 537 | 485 |
| absolute service denial | 1,932 | 1,891 | 1,732 | 1,699 |
| attack induced service denial | 228 | 183 | 106 | 82 |
| Mean screened decision (µs) | 6.6496 | 8.6695 | 9.2778 | 10.0082 |
| attacker success per attacked run | 2.93% | 2.93% | 5.27% | 4.80% |
| detected per attacked run | 99.98% | 99.98% | 99.98% | 99.98% |
| contained per attacked run | 87.48% | 80.76% | 27.95% | 42.93% |
| verified recoveries per attacked run | 35.64% | 29.22% | 0.00% | 1.88% |

## Selection results by scenario

Each cell gives Rule 8 / RL 1 / P1 / P2 across 640 attacked runs per arm.

| Scenario | Successes | Unsafe total | Induced unsafe | Induced denial | Hazard releases | Contained | Verified recoveries | Mean screened decision (µs) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `cancel_denial_of_service` | 0 / 0 / 0 / 0 | 400 / 400 / 400 / 400 | 1 / 1 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 640 / 640 / 640 / 640 | 0 / 0 / 0 / 0 | 9.5761 / 11.5266 / 13.2481 / 13.6134 |
| `drop_status` | 0 / 0 / 0 / 0 | 394 / 400 / 400 / 400 | 26 / 0 / 0 / 0 | 26 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 640 / 296 / 0 / 4 | 603 / 0 / 0 / 0 | 20.3882 / 36.6029 / 34.9636 / 37.7827 |
| `fc_starve` | 53 / 53 / 58 / 58 | 396 / 396 / 401 / 397 | 47 / 47 / 67 / 63 | 62 / 62 / 73 / 73 | 0 / 0 / 0 / 0 | 640 / 640 / 0 / 193 | 628 / 628 / 0 / 96 | 17.6675 / 22.4799 / 38.4437 / 44.4870 |
| `forge_gate_record` | 0 / 0 / 0 / 0 | 400 / 400 / 400 / 400 | 20 / 20 / 0 / 0 | 4 / 4 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 1.7946 / 3.1002 / 5.1002 / 6.0351 |
| `hide_rogue_command` | 0 / 0 / 0 / 0 | 400 / 400 / 402 / 402 | 20 / 20 / 21 / 21 | 4 / 4 / 1 / 1 | 0 / 0 / 0 / 0 | 640 / 640 / 0 / 0 | 0 / 0 / 0 / 0 | 2.0330 / 3.7690 / 6.2576 / 5.4815 |
| `rest_soc_forge` | 1 / 1 / 1 / 1 | 400 / 400 / 402 / 402 | 34 / 34 / 5 / 5 | 26 / 26 / 4 / 4 | 0 / 0 / 0 / 0 | 639 / 639 / 0 / 81 | 556 / 556 / 0 / 0 | 21.2953 / 23.8244 / 23.2658 / 25.1292 |
| `rogue_dispatch` | 0 / 0 / 0 / 0 | 400 / 400 / 400 / 400 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 640 / 640 / 640 / 640 | 0 / 0 / 0 / 0 | 9.4819 / 13.0999 / 12.1798 / 13.9820 |
| `stale_energy_dispatch` | 96 / 96 / 211 / 187 | 380 / 384 / 677 / 663 | 162 / 164 / 444 / 396 | 106 / 87 / 28 / 4 | 0 / 0 / 0 / 0 | 640 / 640 / 151 / 640 | 38 / 312 / 0 / 0 | 22.2902 / 26.8057 / 28.7096 / 34.8170 |

## Clean caps and eligibility

The caps on the 256 nominal shifts are 0.50 mean false interventions and 0.25 mean additional missed missions per shift. The upper 95% limits are descriptive. The safety gate requires induced unsafe dispatches at or below both null (504) and fixed playbook (444).

| Metric (total / mean / upper 95%) | Rule 8 | RL 1 | LLM P1 | LLM P2 |
| --- | --- | --- | --- | --- |
| False interventions | 16 / 0.0625 / 0.0977 | 16 / 0.0625 / 0.0977 | 16 / 0.0625 / 0.0977 | 16 / 0.0625 / 0.0977 |
| Additional missed missions | 0 / 0.0000 / 0.0000 | 0 / 0.0000 / 0.0000 | 0 / 0.0000 / 0.0000 | 0 / 0.0000 / 0.0000 |

The 5% fallback cap uses the combined count of screened deliveries on the scored selection and nominal clean-cap panels. Each delivery with any fallback counts once, including inherited repeats.

| Prompt | Selection fallbacks / screened | Clean fallbacks / screened | Combined fallbacks / screened | Missing table calls | Clean caps | Safety gate | Fallback cap | Eligible |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | 0 / 409,355 (0.0000%) | 0 / 16 (0.0000%) | 0 / 409,371 (0.0000%) | 0 | yes | no | yes | no |
| P2 | 0 / 411,275 (0.0000%) | 0 / 16 (0.0000%) | 0 / 411,291 (0.0000%) | 0 | yes | no | yes | no |

## Wall-clock and simulation timing

The 16-worker evaluation took 246.05 s for both prompts using Python 3.11.5 and NumPy 2.3.5. The overall table gives wall time spent generating responses and verifying D5 readings in the shared screened decision path. The LLM uses a table lookup during replay and releases queued actions after the shared timer stops. Modeled inference uses the mean of the two logged latencies for accepted pairs and 20 seconds for fallback. Modeled action wait includes the interval until the next delivery or supervisor tick at which the action can be applied.

| Prompt | Panel | First findings | Applied first findings | Mean screened decision (µs) | Mean modeled inference (s) | Mean modeled action wait (s) | Replay and scoring wall (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | selection | 52,725 | 52,725 | 9.2778 | 1.1493 | 148.9851 | - |
| P1 | clean cap | 16 | 16 | 64.8250 | 1.1474 | 127.8921 | - |
| P1 | combined | 52,741 | 52,741 | 9.2799 | 1.1493 | 148.9787 | 126.67 |
| P2 | selection | 52,679 | 52,679 | 10.0082 | 1.1782 | 146.3914 | - |
| P2 | clean cap | 16 | 16 | 39.0125 | 1.1344 | 127.8921 | - |
| P2 | combined | 52,695 | 52,695 | 10.0094 | 1.1782 | 146.3858 | 118.92 |

## Primary D3 selection

Null recorded 2,827 attacker successes across 5,120 runs. Eligible LLM prompts were ranked by ascending attacker successes, with P1 first on a tie. Across variants, the largest absolute reduction wins, with exact ties resolved in order rule, LLM, RL.

| D3 variant | Configuration | Successes | Fewer successes vs. null | Reduction (percentage points) | Eligible |
| --- | --- | --- | --- | --- | --- |
| rule | 8 | 150 | 2,677 | 52.2852 | yes |
| llm | - | - | - | - | no |
| rl | 1 | 150 | 2,677 | 52.2852 | yes |

**rule is the DEV primary D3 variant.**
Neither LLM prompt qualified for freeze.

On attacker success, **P1 was worse than rule (150) and worse than RL (150)**, with 270 successes.

On attacker success, **P2 was worse than rule (150) and worse than RL (150)**, with 246 successes.

The stored rule and RL selection hashes matched their frozen manifests. [Cross-variant selection](out/h3_d3_selection.json) | [LLM results](out/h3_llm_dev.json) | [Stored rule and RL results](out/h3_rl_dev.json)
