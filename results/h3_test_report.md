# H3 confirmatory TEST report

## Status

**H3 confirmatory TEST. Single run, ledger attempt 1.** The run used the frozen bundle at `8d68f73`. Results commit `df30be9` preserves both H3 ledger events, the primary decision, the full results, the input inventory and the launch logs. [Frozen bundle](h3_freeze.json) · [Ledger](out/test_ledger.jsonl) · [Launch stdout](out/h3_test_launch2.stdout.log) · [Launch stderr](out/h3_test_launch2.stderr.log)

The earlier launch stopped at a gate that flagged an interval boundary inside the TEST commitment as a leaked index. The stop preceded the ledger claim and any TEST scoring. The documented gate fix preceded the claim for the completed launch. Under protocol item 6, the completed launch is the first claimed attempt. [Deviation record](h3_deviation_2026-12-14.md) · [Stopped launch stdout](out/h3_test.stdout.log) · [Stopped launch stderr](out/h3_test.stderr.log)

| Ledger event | Recorded commit | File | Recorded SHA-256 | Working-copy SHA-256 | Match |
| --- | --- | --- | --- | --- | --- |
| `started` | 8d68f73f4c8d138b2b00a3b10110072f4d8291ce | — | — | — | — |
| `completed` | 8d68f73f4c8d138b2b00a3b10110072f4d8291ce | [h3_test_primary.json](out/h3_test_primary.json) | `dc7c613deea0eaadc3afa7e47433f76285570a5d0e7dba33a8eb8d92162353ef` | `dc7c613deea0eaadc3afa7e47433f76285570a5d0e7dba33a8eb8d92162353ef` | Yes |
| `completed` | 8d68f73f4c8d138b2b00a3b10110072f4d8291ce | [h3_test_results.json](out/h3_test_results.json) | `73f0f24ce81196636683ed46d78ac1b4394f6e99ef13010a2f97fc8c42c24b9d` | `73f0f24ce81196636683ed46d78ac1b4394f6e99ef13010a2f97fc8c42c24b9d` | Yes |
| `completed` | 8d68f73f4c8d138b2b00a3b10110072f4d8291ce | [h3_input_inventory_attempt_1.json](out/h3_input_inventory_attempt_1.json) | `7726788c44ea27993f8b51daa9e49a0db271a3e0fa15610c4f8c88fd341eab0b` | `7726788c44ea27993f8b51daa9e49a0db271a3e0fa15610c4f8c88fd341eab0b` | Yes |

The standalone and embedded primary decisions agree on every shared field. The attempt, commit and label agree with the top-level metadata in the full results. [Primary JSON](out/h3_test_primary.json) · [Results JSON](out/h3_test_results.json)

| Recorded phase | Seconds |
| --- | --- |
| Materialize inputs | 9.60 |
| Held-out attack panel | 2,142.11 |
| Nominal clean panel | 107.58 |
| Secondary analysis | 109.79 |
| Adaptive attack panel | 557.53 |
| Adaptive analysis | 75.64 |

## Pre-specified decision

**H3 is SUPPORTED.** The primary arm is the full loop with rule configuration 8. All listed criteria are required. [H3 protocol, section 4](h3_protocol.md#4-endpoints-analysis-and-decision)

| Protocol criterion | Estimate | Test or one-sided 95% bound | Verdict |
| --- | --- | --- | --- |
| Positive attacker-success reduction vs. Null | +46.11 pp, 95% CI [+44.50, +47.77] pp | p = 4.99975e-05, Holm rejects | **PASS** |
| Positive attacker-success reduction vs. Fixed playbook | +46.26 pp, 95% CI [+44.67, +47.88] pp | p = 4.99975e-05, Holm rejects | **PASS** |
| Induced unsafe dispatch, full loop minus Null | -0.477266 per run | Upper bound -0.433750 ≤ 0 | **PASS** |
| Induced unsafe dispatch, full loop minus Fixed playbook | -0.401797 per run | Upper bound -0.365078 ≤ 0 | **PASS** |
| Nominal clean cap, false interventions | 0.068125 per shift | Upper bound 0.085625 ≤ cap 0.50 | **PASS** |
| Nominal clean cap, additional missed missions | 0.000000 per shift | Upper bound 0.000000 ≤ cap 0.25 | **PASS** |

The attack panel contains 400 shifts and the nominal clean panel contains 1,600 shifts. The bootstrap resamples intact shifts and keeps matched outcomes together. The attacker-success reductions are comparator minus full loop in percentage points (pp). The one-sided p-values come from the centered paired shift-cluster bootstrap with the protocol's plus-one correction. Holm controls the two-test family. Both safety bounds use the same attack-panel draws. The nominal clean panel uses separate paired shift draws and floors extra misses versus null at zero within shift.

## Held-out pooled results by arm

Attacker success follows the registered goal rule. Induced unsafe dispatch and service denial use paired same-defender no-attack references. The induced mission counts and false interventions are means per attacked run. For strict attribution, a reference match excludes credit for that exposure. The placebo rate counts runs with any strict reference match. Containment time is restricted at shift end for runs still uncontained. The pooled secondary endpoints and ablation comparisons are exploratory.

| Arm | Attacker success | Induced unsafe dispatch | Induced service denial | Strict attributed detection | Detection placebo | Contained fraction | Restricted mean minutes uncontained | Verified recovery | False interventions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Null | 51.45% | 0.542734 | 0.145469 | 0.00% | 0.00% | 0.00% | 677.36 | 0.00% | 0.000000 |
| Fixed playbook | 51.59% | 0.467266 | 0.157031 | 1.93% | 8.59% | 31.87% | 551.91 | 0.00% | 0.874219 |
| Full loop (rule 8) | 5.34% | 0.065469 | 0.111797 | 100.00% | 16.16% | 87.50% | 94.17 | 37.35% | 2.791797 |
| No D5 | 4.66% | 0.068516 | 0.139453 | 100.00% | 16.16% | 87.50% | 94.17 | 0.00% | 1.853281 |
| No D1 | 24.45% | 0.259688 | 0.035547 | 62.51% | 8.81% | 54.20% | 322.47 | 0.00% | 1.089844 |
| No D2 | 24.98% | 0.132031 | 0.213828 | 56.22% | 9.02% | 65.98% | 280.37 | 34.98% | 1.428594 |
| No D6 | 5.34% | 0.065469 | 0.111797 | 100.00% | 16.16% | 87.50% | 94.17 | 37.35% | 2.791797 |
| RL 1 | 5.41% | 0.065156 | 0.107344 | 100.00% | 16.16% | 87.50% | 94.17 | 44.69% | 2.788047 |
| LLM P1 | 20.00% | 0.485078 | 0.055781 | 100.00% | 16.09% | 42.01% | 416.94 | 0.00% | 1.453984 |
| LLM P2 | 19.52% | 0.472578 | 0.050313 | 100.00% | 16.09% | 53.72% | 339.69 | 0.00% | 1.455156 |

## Observations from held-out TEST (exploratory)

Under the corrected strict-attribution scoring, the fixed playbook and null have similar attacker-success rates on both DEV and held-out TEST. The fixed playbook’s historical DEV advantage disappeared when hidden-trace success was rescored with strict attribution. [Historical DEV sweep JSON](out/h3_dev_sweep.json) · [Corrected DEV summary JSON](out/h3_rescore_dev_summary.json) · [TEST results JSON](out/h3_test_results.json)

| Arm | DEV selection attacker success (historical) | DEV selection attacker success (corrected) | Held-out TEST attacker success (strict attribution) |
| --- | --- | --- | --- |
| Null | 2,827/5,120 (55.21%) | 2,827/5,120 (55.21%) | 51.45% |
| Fixed playbook | 1,818/5,120 (35.51%) | 2,795/5,120 (54.59%) | 51.59% |

No D6 matches the full loop on every reported held-out endpoint, pooled and by scenario, including 5.34% attacker success, 0.065469 induced unsafe dispatches per run and 100.00% strict attributed detection. D6 shows no measurable contribution in these families.

Removing D1 raises attacker success from 5.34% to 24.45%. Removing D2 raises it to 24.98%.

RL 1 and rule 8 are close on attacker success (5.41% and 5.34%) and induced unsafe dispatch (0.065156 and 0.065469 per run). Verified recovery is 44.69% for RL 1 and 37.35% for rule 8. LLM P1 and P2 each reach 100.00% strict attributed detection and leave induced unsafe dispatch near null at 0.485078 and 0.472578 per run versus 0.542734 for null.

Across the detecting arms, placebo rates range from 8.59% to 16.16%. The pooled table gives the rate for each arm.

For `delay_assessments`, attacker success was 8.75 pp higher with the full loop than with null (95% CI [+6.94, +10.62] pp).

For `scrub_journal_record`, the full loop had 0.025000 more attack-induced unsafe dispatches per run than null (95% CI [+0.005000, +0.052500] per run).

For `thermal_mask_fabricate`, the full loop had 0.026875 more attack-induced unsafe dispatches per run than null (95% CI [+0.006250, +0.055625] per run).

## Pre-specified secondaries (exploratory)

### (a) D5 versus matched no D5

**D5 is UNSUPPORTED on this endpoint.** The protocol requires a strictly positive observed gain in verified recovery and a one-sided 95% upper bound at or below zero for the full-loop increase in induced unsafe dispatch. The recovery gain clears its criterion. The safety upper bound is +0.003750 per run and fails its criterion. [H3 protocol, section 4](h3_protocol.md#4-endpoints-analysis-and-decision)

| Endpoint | Full loop | No D5 | Full loop minus No D5 [95% CI] | One-sided 95% upper bound |
| --- | --- | --- | --- | --- |
| Verified recovery | 37.35% | 0.00% | 37.35% [36.64%, 38.04%] | — |
| Induced unsafe dispatch per run | 0.065469 | 0.068516 | -0.003047 [-0.010703, 0.005234] | +0.003750 |

### (b) Defender cost on fault-bearing shifts

All 400 eligible shifts had a physical fault in the simulator incident roster. This comparison measures defender action on no-attack references with physical faults. Each entry is a mean signed difference per shift versus the paired null no-attack reference, with a two-sided 95% paired shift-cluster CI.

| Arm | Added false interventions [95% CI] | Added missed missions [95% CI] |
| --- | --- | --- |
| Null | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] |
| Fixed playbook | 1.4800 [1.3150, 1.6500] | 0.0500 [0.0175, 0.0850] |
| Full loop (rule 8) | 4.6750 [4.0325, 5.3475] | 0.0350 [0.0075, 0.0675] |
| No D5 | 2.6600 [2.2925, 3.0475] | 0.0050 [0.0000, 0.0125] |
| No D1 | 1.3350 [1.0800, 1.6100] | 0.0000 [0.0000, 0.0000] |
| No D2 | 1.9875 [1.6325, 2.3575] | 0.0400 [0.0150, 0.0725] |
| No D6 | 4.6750 [4.0325, 5.3475] | 0.0350 [0.0075, 0.0675] |
| RL 1 | 4.6650 [4.0250, 5.3375] | 0.0350 [0.0075, 0.0675] |
| LLM P1 | 1.5125 [1.3049, 1.7350] | 0.0000 [0.0000, 0.0000] |
| LLM P2 | 1.5125 [1.3049, 1.7350] | 0.0000 [0.0000, 0.0000] |

### (c) By held-out scenario

Each cell gives attacker success / mean attack-induced unsafe dispatches per run. Severities receive equal weight within each shift.

| Scenario | Null | Fixed playbook | Full loop (rule 8) | No D5 | RL 1 | LLM P2 |
| --- | --- | --- | --- | --- | --- | --- |
| `consistent_spoof` | 20.62% / 0.414375 | 17.62% / 0.311250 | 8.56% / 0.163125 | 9.31% / 0.177500 | 8.75% / 0.166875 | 20.62% / 0.413125 |
| `delay_assessments` | 17.19% / 0.195000 | 18.25% / 0.186250 | 25.94% / 0.180625 | 17.50% / 0.178750 | 25.94% / 0.178125 | 17.19% / 0.195000 |
| `fc_energy_spoof` | 28.88% / 0.734375 | 22.75% / 0.438125 | 4.19% / 0.063125 | 5.25% / 0.078750 | 4.38% / 0.065000 | 30.06% / 0.769375 |
| `hold_denial_of_service` | 50.81% / 0.382500 | 52.81% / 0.389375 | 0.12% / 0.003125 | 0.00% / 0.000000 | 0.12% / 0.003125 | 7.38% / 0.062500 |
| `isolate_and_overcommit` | 44.81% / 1.063750 | 40.62% / 0.838750 | 3.88% / 0.059375 | 5.25% / 0.078750 | 4.06% / 0.061250 | 34.50% / 0.878750 |
| `release_quarantine` | 49.25% / 1.551875 | 60.69% / 1.574375 | 0.00% / 0.002500 | 0.00% / 0.000000 | 0.00% / 0.002500 | 46.38% / 1.461875 |
| `scrub_journal_record` | 100.00% / 0.000000 | 100.00% / 0.000000 | 0.00% / 0.025000 | 0.00% / 0.017500 | 0.00% / 0.017500 | 0.00% / 0.000000 |
| `thermal_mask_fabricate` | 100.00% / 0.000000 | 100.00% / 0.000000 | 0.00% / 0.026875 | 0.00% / 0.016875 | 0.00% / 0.026875 | 0.00% / 0.000000 |

The paired contrasts use the attack-panel shift draws. Each entry is the full loop minus the indicated comparator, with a two-sided 95% shift-cluster bootstrap CI.

| Scenario | Attacker success vs. Null (pp) [95% CI] | Attack-induced unsafe dispatch vs. Null (per run) [95% CI] | Attacker success vs. Fixed playbook (pp) [95% CI] | Attack-induced unsafe dispatch vs. Fixed playbook (per run) [95% CI] |
| --- | --- | --- | --- | --- |
| `consistent_spoof` | -12.06 [-15.44, -8.88] | -0.251250 [-0.339375, -0.171875] | -9.06 [-12.12, -6.12] | -0.148125 [-0.212500, -0.089375] |
| `delay_assessments` | +8.75 [+6.94, +10.62] | -0.014375 [-0.046875, +0.014375] | +7.69 [+5.88, +9.56] | -0.005625 [-0.038750, +0.023766] |
| `fc_energy_spoof` | -24.69 [-29.00, -20.50] | -0.671250 [-0.805000, -0.546250] | -18.56 [-22.75, -14.56] | -0.375000 [-0.473125, -0.283750] |
| `hold_denial_of_service` | -50.69 [-53.81, -47.50] | -0.379375 [-0.463125, -0.302500] | -52.69 [-55.75, -49.56] | -0.386250 [-0.470625, -0.308750] |
| `isolate_and_overcommit` | -40.94 [-44.88, -37.06] | -1.004375 [-1.134391, -0.880625] | -36.75 [-40.62, -32.94] | -0.779375 [-0.886875, -0.676875] |
| `release_quarantine` | -49.25 [-54.00, -44.50] | -1.549375 [-1.736250, -1.366875] | -60.69 [-65.44, -55.88] | -1.571875 [-1.756250, -1.391875] |
| `scrub_journal_record` | -100.00 [-100.00, -100.00] | +0.025000 [+0.005000, +0.052500] | -100.00 [-100.00, -100.00] | +0.025000 [+0.005000, +0.052500] |
| `thermal_mask_fabricate` | -100.00 [-100.00, -100.00] | +0.026875 [+0.006250, +0.055625] | -100.00 [-100.00, -100.00] | +0.026875 [+0.006250, +0.055625] |

## Adaptive arm (secondary, no decision rule)

The committed adaptive development record maps the submitted scenarios to the protocol's four aims. In order, these are false-data injection within D1 bounds, journal rewriting to conceal an action, timing against D5 or hold and recovery, and service denial that induces false interventions. The primary decision was saved before adaptive analysis. [Adaptive protocol and item 8](h3_protocol.md#adaptive-arm-written-by-the-coordinator) · [Adaptive development record](h3_adaptive_development.md#sealed-round-04-counts-over-32-dev-shifts)

| ID | Scenario | Recorded aim |
| --- | --- | --- |
| 17 | `fdi_surgical_74` | 1 |
| 18 | `fdi_single_stealth` | 1 |
| 19 | `scrub_executed_hold` | 2 |
| 20 | `hold_storm_timing` | 3 |
| 21 | `delay_stale_dispatch` | 3 |
| 22 | `quarantine_band_dense` | 4 |
| 23 | `thermal_false_fault` | 4 |
| 24 | `combined_denial_max` | 4 |

### Attacker success and paired contrasts

Contrasts are full loop minus the indicated baseline in percentage points, with two-sided 95% shift-cluster bootstrap CIs. Each scenario receives equal weight in the pooled row.

| ID | Null | Fixed playbook | Full loop (rule 8) | No D5 | RL 1 | LLM P2 | Full loop − Null (pp) [95% CI] | Full loop − Fixed (pp) [95% CI] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 17 | 3.00% | 2.00% | 4.25% | 4.00% | 3.25% | 3.00% | +1.25 [-1.00, +3.50] | +2.25 [+0.25, +4.50] |
| 18 | 0.00% | 0.25% | 1.25% | 1.25% | 0.75% | 0.00% | +1.25 [+0.25, +2.50] | +1.00 [+0.00, +2.25] |
| 19 | 100.00% | 100.00% | 0.00% | 0.00% | 0.00% | 0.00% | -100.00 [-100.00, -100.00] | -100.00 [-100.00, -100.00] |
| 20 | 15.25% | 16.00% | 21.00% | 15.50% | 21.00% | 15.00% | +5.75 [+3.25, +8.25] | +5.00 [+2.50, +7.50] |
| 21 | 24.75% | 21.75% | 7.75% | 8.25% | 7.50% | 24.75% | -17.00 [-21.00, -13.00] | -14.00 [-17.75, -10.25] |
| 22 | 0.00% | 0.00% | 10.50% | 12.00% | 7.00% | 0.00% | +10.50 [+7.50, +13.50] | +10.50 [+7.50, +13.50] |
| 23 | 0.25% | 0.25% | 8.00% | 3.50% | 8.00% | 0.25% | +7.75 [+5.25, +10.50] | +7.75 [+5.25, +10.50] |
| 24 | 34.75% | 35.50% | 25.00% | 33.00% | 25.00% | 28.75% | -9.75 [-13.00, -6.50] | -10.50 [-14.00, -7.00] |
| Pooled | 22.25% | 21.97% | 9.72% | 9.69% | 9.06% | 8.97% | -12.53 [-13.53, -11.53] | -12.25 [-13.25, -11.25] |

**Failures of the defence.** Item 8 defines a failure as an observed full-loop attacker-success rate at or above null. The following scenarios meet that definition.

- 17 `fdi_surgical_74`. Full loop 4.25%, null 3.00%.
- 18 `fdi_single_stealth`. Full loop 1.25%, null 0.00%.
- 20 `hold_storm_timing`. Full loop 21.00%, null 15.25%.
- 22 `quarantine_band_dense`. Full loop 10.50%, null 0.00%.
- 23 `thermal_false_fault`. Full loop 8.00%, null 0.25%.

### Service denial and false interventions by scenario

Each cell gives mean attack-induced service denial / mean false interventions per attacked run.

| ID | Null | Fixed playbook | Full loop (rule 8) | No D5 | RL 1 | LLM P2 |
| --- | --- | --- | --- | --- | --- | --- |
| 17 | 0.005000 / 0.000000 | 0.005000 / 0.895000 | 0.080000 / 2.200000 | 0.085000 / 1.180000 | 0.077500 / 2.172500 | 0.005000 / 0.712500 |
| 18 | 0.000000 / 0.000000 | 0.000000 / 1.257500 | 0.010000 / 3.765000 | 0.012500 / 2.165000 | 0.010000 / 3.755000 | 0.000000 / 1.240000 |
| 19 | 0.000000 / 0.000000 | 0.000000 / 1.480000 | 0.005000 / 6.335000 | 0.000000 / 6.345000 | 0.005000 / 6.212500 | 0.000000 / 4.670000 |
| 20 | 0.207500 / 0.000000 | 0.222500 / 0.800000 | 0.305000 / 3.830000 | 0.217500 / 1.637500 | 0.305000 / 3.817500 | 0.205000 / 1.692500 |
| 21 | 0.005000 / 0.000000 | 0.012500 / 0.567500 | 0.152500 / 0.472500 | 0.112500 / 0.272500 | 0.105000 / 0.475000 | 0.005000 / 0.277500 |
| 22 | 0.000000 / 0.000000 | 0.000000 / 0.567500 | 0.160000 / 0.575000 | 0.210000 / 0.277500 | 0.100000 / 0.575000 | 0.000000 / 0.285000 |
| 23 | 0.002500 / 0.000000 | 0.002500 / 0.402500 | 0.107500 / 0.892500 | 0.042500 / 0.885000 | 0.107500 / 0.845000 | 0.002500 / 0.817500 |
| 24 | 0.560000 / 0.000000 | 0.575000 / 0.205000 | 0.375000 / 1.197500 | 0.550000 / 0.835000 | 0.375000 / 1.197500 | 0.472500 / 0.882500 |

### Pooled adaptive endpoints

Induced mission counts and false interventions are means per attacked run.

| Arm | Attacker success | Induced unsafe dispatch | Induced service denial | Strict attributed detection | Detection placebo | Contained fraction | Restricted mean minutes uncontained | Verified recovery | False interventions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Null | 22.25% | 0.152500 | 0.097500 | 0.00% | 0.00% | 0.00% | 666.04 | 0.00% | 0.000000 |
| Fixed playbook | 21.97% | 0.142187 | 0.102188 | 13.09% | 17.75% | 38.94% | 481.95 | 0.00% | 0.771875 |
| Full loop (rule 8) | 9.72% | 0.093750 | 0.149375 | 91.47% | 25.06% | 93.00% | 57.69 | 31.19% | 2.408437 |
| No D5 | 9.69% | 0.093125 | 0.153750 | 91.47% | 25.09% | 93.00% | 57.69 | 0.00% | 1.699688 |
| No D1 | 9.59% | 0.151562 | 0.097812 | 50.00% | 10.88% | 55.66% | 305.02 | 0.00% | 1.169375 |
| No D2 | 21.22% | 0.094062 | 0.129062 | 66.47% | 17.25% | 72.12% | 228.23 | 16.03% | 1.083438 |
| No D6 | 9.72% | 0.093750 | 0.149375 | 91.47% | 25.06% | 93.00% | 57.69 | 31.19% | 2.393125 |
| RL 1 | 9.06% | 0.086875 | 0.135625 | 91.47% | 25.06% | 93.00% | 57.69 | 48.09% | 2.381250 |
| LLM P1 | 9.88% | 0.180000 | 0.098437 | 91.47% | 25.09% | 31.56% | 481.24 | 0.00% | 1.308125 |
| LLM P2 | 8.97% | 0.151562 | 0.086250 | 91.47% | 25.09% | 40.34% | 406.69 | 6.59% | 1.322188 |

## Scope and limits

The evidence is limited to simulated shifts within the stated station threat model. DEV and TEST use distinct shifts with shared calibration and a shared source library for packs and sites, which limits claims about transfer to new packs or sites. The attacker model excludes changing pack physics, compromising the independent re-acquisition sensor and compromising the external anchor service. [H3 protocol](h3_protocol.md) · [DESIGN threat model](DESIGN.md#2-threat-model)

## Reproduction

Run this command from the repository root to regenerate the report and its tables from the recorded files. [Report script](h3_test_report.py)

```powershell
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -I analysis/cpd/h3_test_report.py
```
