# H2 confirmatory TEST report

## Status

**H2 confirmatory TEST. Single run.** The 2026-12-07 joint freeze amendment pins the bundle used for this run. [h2_freeze.json](h2_freeze.json)

The original H2 design named cross-signal physical consistency as the detector. Its 2026-12-07 amendment documents the post-DEV switch from P to F as the primary method and the inclusion of targeted fabrication in the primary endpoint. F combines P with the timing IDS C1 to test for incremental value over C1. [DESIGN.md](DESIGN.md)

The ledger records the frozen commit as `4717c4c`. The results commit `2ad7e4e` contains the TEST outputs and both H2 ledger events.

| Ledger event | Recorded commit | Result file | Recorded SHA-256 |
| --- | --- | --- | --- |
| `started` | `4717c4c981e106b062823fc82f7ee06b01277263` | — | — |
| `completed` | `4717c4c981e106b062823fc82f7ee06b01277263` | `h2_test_results.json` | `082f239e960aaffd0f93c51cb2747c370c74dc4532861b6101906ab7f867729f` |

The SHA-256 of the committed results file is `082f239e960aaffd0f93c51cb2747c370c74dc4532861b6101906ab7f867729f`. It matches the completed ledger event exactly. The primary JSON agrees with the full results on the primary decision.

## Pre-specified decision

**H2 is NOT SUPPORTED.** The protocol requires all three criteria to pass. [H2 protocol](h2_protocol.md)

| Protocol criterion | Verdict | TEST result |
| --- | --- | --- |
| F detects strictly more TEST attack captures across masquerades and fabrications combined than each of C1, C2, C3 and C4. | **FAIL** | F and C1 each detect 8/10. C2, C3 and C4 each detect 0/10. |
| F passes the false-alarm gate on ambient and within-capture clean windows. | **PASS** | F's ambient FPR is 0.13% and its within-capture FPR is 0.00%. |
| F's pooled TEST ambient FPR is within the 3% cap. | **PASS** | 0.13% against the 3% cap. |

F ties C1 at **8/10** captures. Both detect **5/5 targeted fabrications** and **3/5 masquerades**. P contributes no capture detection inside F. The frozen allocation is `k_P = 0` and `k_C1 = 8`. A zero allocation admits scores above the ambient calibration maximum.

| Method | Masquerade | Targeted fabrication | Pooled |
| --- | ---: | ---: | ---: |
| P | 0/5 | 0/5 | 0/10 |
| C1 | 3/5 | 5/5 | 8/10 |
| C2 | 0/5 | 0/5 | 0/10 |
| C3 | 0/5 | 0/5 | 0/10 |
| C4 | 0/5 | 0/5 | 0/10 |
| F | 3/5 | 5/5 | 8/10 |

All five masquerades and all five targeted fabrications were scorable. Each masquerade and its paired fabrication share an underlying run.

## Capture-level results

All times are in seconds. Onset is the first labelled raw frame. Attacked duration runs from the first to the last labelled raw frame. A timely hit requires an alarm at the close of an attacked window within the lesser of 10 seconds and the attacked duration, inclusive.

**Yes** gives the credited delay, which equals the ungated delay for each credited hit. **No (ungated …)** gives a timely alarm that earned no credit because the method failed the gate. A plain **No** means there was no timely alarm.

### Masquerade

| Capture | Onset (s) | Attacked duration (s) | Deadline (s) | P | C1 | C2 | C3 | C4 | F |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `correlated_signal_attack_3_masquerade` | 4.318482 | 12.638578 | 10 | No (ungated 0.681518) | No | No | No | No | No |
| `max_engine_coolant_temp_attack_masquerade` | 19.979078 | 4.191105 | 4.191105 | No | Yes (0.020922) | No | No | No | Yes (0.020922) |
| `max_speedometer_attack_3_masquerade` | 9.516489 | 61.070796 | 10 | No (ungated 0.483511) | Yes (0.483511) | No | No | No | Yes (0.483511) |
| `reverse_light_off_attack_3_masquerade` | 16.524085 | 24.337930 | 10 | No | No | No | No | No | No |
| `reverse_light_on_attack_3_masquerade` | 23.070278 | 23.510408 | 10 | No | Yes (0.929722) | No | No | No | Yes (0.929722) |

### Targeted fabrication

| Capture | Onset (s) | Attacked duration (s) | Deadline (s) | P | C1 | C2 | C3 | C4 | F |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `correlated_signal_attack_3` | 4.318482 | 12.638578 | 10 | No (ungated 0.681518) | Yes (0.681518) | No | No | No | Yes (0.681518) |
| `max_engine_coolant_temp_attack` | 19.979078 | 4.191105 | 4.191105 | No | Yes (0.020922) | No | No | No | Yes (0.020922) |
| `max_speedometer_attack_3` | 9.516489 | 61.070796 | 10 | No (ungated 0.483511) | Yes (0.483511) | No | No | No | Yes (0.483511) |
| `reverse_light_off_attack_3` | 16.524085 | 24.337930 | 10 | No | Yes (0.475915) | No | No | No | Yes (0.475915) |
| `reverse_light_on_attack_3` | 23.070278 | 23.510408 | 10 | No | Yes (0.929722) | No | No | No | Yes (0.929722) |

## Window-level results

The tables use the stored scores and flags for one-second windows. AUROC accounts for ties. Attacked-run delay measures time from the start of each contiguous attacked run to the start of its first alarm window. A dash marks an undefined metric or no observed delay.

### By type

| Type | Method | Positive windows | Negative windows | TPR | FPR | AUROC | Attacked-run delays (s) | Missed runs |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| masquerade | P | 130 | 123 | 57.69% | 0.00% | 0.9884 | 0, 0 | 3 |
| masquerade | C1 | 130 | 123 | 2.31% | 0.00% | 0.6220 | 0, 0, 0 | 2 |
| masquerade | C2 | 130 | 123 | 0.00% | 0.00% | 0.5660 | — | 5 |
| masquerade | C3 | 130 | 123 | 0.00% | 0.00% | 0.4967 | — | 5 |
| masquerade | C4 | 130 | 123 | 0.00% | 0.00% | 0.4000 | — | 5 |
| masquerade | F | 130 | 123 | 2.31% | 0.00% | 0.9070 | 0, 0, 0 | 2 |
| targeted fabrication | P | 130 | 123 | 57.69% | 0.00% | 0.8053 | 0, 0 | 3 |
| targeted fabrication | C1 | 130 | 123 | 100.00% | 0.00% | 1.0000 | 0, 0, 0, 0, 0 | 0 |
| targeted fabrication | C2 | 130 | 123 | 0.00% | 0.00% | 0.5662 | — | 5 |
| targeted fabrication | C3 | 130 | 123 | 0.00% | 0.00% | 0.5116 | — | 5 |
| targeted fabrication | C4 | 130 | 123 | 0.00% | 0.00% | 0.5178 | — | 5 |
| targeted fabrication | F | 130 | 123 | 100.00% | 0.00% | 1.0000 | 0, 0, 0, 0, 0 | 0 |
| ambient | P | 0 | 2,286 | — | 6.87% | — | — | 0 |
| ambient | C1 | 0 | 2,286 | — | 0.09% | — | — | 0 |
| ambient | C2 | 0 | 2,286 | — | 0.13% | — | — | 0 |
| ambient | C3 | 0 | 2,286 | — | 4.11% | — | — | 0 |
| ambient | C4 | 0 | 2,286 | — | 0.17% | — | — | 0 |
| ambient | F | 0 | 2,286 | — | 0.13% | — | — | 0 |

### Masquerade by capture

| Capture | Method | Positive windows | Negative windows | TPR | FPR | AUROC | Attacked-run delays (s) | Missed runs |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `correlated_signal_attack_3_masquerade` | P | 13 | 4 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `correlated_signal_attack_3_masquerade` | C1 | 13 | 4 | 0.00% | 0.00% | 0.5769 | — | 1 |
| `correlated_signal_attack_3_masquerade` | C2 | 13 | 4 | 0.00% | 0.00% | 0.5000 | — | 1 |
| `correlated_signal_attack_3_masquerade` | C3 | 13 | 4 | 0.00% | 0.00% | 0.3846 | — | 1 |
| `correlated_signal_attack_3_masquerade` | C4 | 13 | 4 | 0.00% | 0.00% | 0.5000 | — | 1 |
| `correlated_signal_attack_3_masquerade` | F | 13 | 4 | 0.00% | 0.00% | 1.0000 | — | 1 |
| `max_engine_coolant_temp_attack_masquerade` | P | 6 | 20 | 0.00% | 0.00% | 1.0000 | — | 1 |
| `max_engine_coolant_temp_attack_masquerade` | C1 | 6 | 20 | 16.67% | 0.00% | 1.0000 | 0 | 0 |
| `max_engine_coolant_temp_attack_masquerade` | C2 | 6 | 20 | 0.00% | 0.00% | 1.0000 | — | 1 |
| `max_engine_coolant_temp_attack_masquerade` | C3 | 6 | 20 | 0.00% | 0.00% | 0.5833 | — | 1 |
| `max_engine_coolant_temp_attack_masquerade` | C4 | 6 | 20 | 0.00% | 0.00% | 0.4667 | — | 1 |
| `max_engine_coolant_temp_attack_masquerade` | F | 6 | 20 | 16.67% | 0.00% | 1.0000 | 0 | 0 |
| `max_speedometer_attack_3_masquerade` | P | 62 | 25 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `max_speedometer_attack_3_masquerade` | C1 | 62 | 25 | 1.61% | 0.00% | 0.6787 | 0 | 0 |
| `max_speedometer_attack_3_masquerade` | C2 | 62 | 25 | 0.00% | 0.00% | 0.5000 | — | 1 |
| `max_speedometer_attack_3_masquerade` | C3 | 62 | 25 | 0.00% | 0.00% | 0.6013 | — | 1 |
| `max_speedometer_attack_3_masquerade` | C4 | 62 | 25 | 0.00% | 0.00% | 0.5671 | — | 1 |
| `max_speedometer_attack_3_masquerade` | F | 62 | 25 | 1.61% | 0.00% | 1.0000 | 0 | 0 |
| `reverse_light_off_attack_3_masquerade` | P | 25 | 33 | 0.00% | 0.00% | 0.9394 | — | 1 |
| `reverse_light_off_attack_3_masquerade` | C1 | 25 | 33 | 0.00% | 0.00% | 0.5400 | — | 1 |
| `reverse_light_off_attack_3_masquerade` | C2 | 25 | 33 | 0.00% | 0.00% | 0.5000 | — | 1 |
| `reverse_light_off_attack_3_masquerade` | C3 | 25 | 33 | 0.00% | 0.00% | 0.4994 | — | 1 |
| `reverse_light_off_attack_3_masquerade` | C4 | 25 | 33 | 0.00% | 0.00% | 0.2770 | — | 1 |
| `reverse_light_off_attack_3_masquerade` | F | 25 | 33 | 0.00% | 0.00% | 0.5400 | — | 1 |
| `reverse_light_on_attack_3_masquerade` | P | 24 | 41 | 0.00% | 0.00% | 1.0000 | — | 1 |
| `reverse_light_on_attack_3_masquerade` | C1 | 24 | 41 | 4.17% | 0.00% | 0.4975 | 0 | 0 |
| `reverse_light_on_attack_3_masquerade` | C2 | 24 | 41 | 0.00% | 0.00% | 0.5122 | — | 1 |
| `reverse_light_on_attack_3_masquerade` | C3 | 24 | 41 | 0.00% | 0.00% | 0.6453 | — | 1 |
| `reverse_light_on_attack_3_masquerade` | C4 | 24 | 41 | 0.00% | 0.00% | 0.3847 | — | 1 |
| `reverse_light_on_attack_3_masquerade` | F | 24 | 41 | 4.17% | 0.00% | 1.0000 | 0 | 0 |

### Targeted fabrication by capture

| Capture | Method | Positive windows | Negative windows | TPR | FPR | AUROC | Attacked-run delays (s) | Missed runs |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `correlated_signal_attack_3` | P | 13 | 4 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `correlated_signal_attack_3` | C1 | 13 | 4 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `correlated_signal_attack_3` | C2 | 13 | 4 | 0.00% | 0.00% | 0.5000 | — | 1 |
| `correlated_signal_attack_3` | C3 | 13 | 4 | 0.00% | 0.00% | 0.5577 | — | 1 |
| `correlated_signal_attack_3` | C4 | 13 | 4 | 0.00% | 0.00% | 0.6154 | — | 1 |
| `correlated_signal_attack_3` | F | 13 | 4 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `max_engine_coolant_temp_attack` | P | 6 | 20 | 0.00% | 0.00% | 1.0000 | — | 1 |
| `max_engine_coolant_temp_attack` | C1 | 6 | 20 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `max_engine_coolant_temp_attack` | C2 | 6 | 20 | 0.00% | 0.00% | 1.0000 | — | 1 |
| `max_engine_coolant_temp_attack` | C3 | 6 | 20 | 0.00% | 0.00% | 0.5833 | — | 1 |
| `max_engine_coolant_temp_attack` | C4 | 6 | 20 | 0.00% | 0.00% | 0.8000 | — | 1 |
| `max_engine_coolant_temp_attack` | F | 6 | 20 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `max_speedometer_attack_3` | P | 62 | 25 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `max_speedometer_attack_3` | C1 | 62 | 25 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `max_speedometer_attack_3` | C2 | 62 | 25 | 0.00% | 0.00% | 0.5000 | — | 1 |
| `max_speedometer_attack_3` | C3 | 62 | 25 | 0.00% | 0.00% | 0.6013 | — | 1 |
| `max_speedometer_attack_3` | C4 | 62 | 25 | 0.00% | 0.00% | 0.5671 | — | 1 |
| `max_speedometer_attack_3` | F | 62 | 25 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `reverse_light_off_attack_3` | P | 25 | 33 | 0.00% | 0.00% | 0.4545 | — | 1 |
| `reverse_light_off_attack_3` | C1 | 25 | 33 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `reverse_light_off_attack_3` | C2 | 25 | 33 | 0.00% | 0.00% | 0.5000 | — | 1 |
| `reverse_light_off_attack_3` | C3 | 25 | 33 | 0.00% | 0.00% | 0.4994 | — | 1 |
| `reverse_light_off_attack_3` | C4 | 25 | 33 | 0.00% | 0.00% | 0.7715 | — | 1 |
| `reverse_light_off_attack_3` | F | 25 | 33 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `reverse_light_on_attack_3` | P | 24 | 41 | 0.00% | 0.00% | 0.3938 | — | 1 |
| `reverse_light_on_attack_3` | C1 | 24 | 41 | 100.00% | 0.00% | 1.0000 | 0 | 0 |
| `reverse_light_on_attack_3` | C2 | 24 | 41 | 0.00% | 0.00% | 0.5122 | — | 1 |
| `reverse_light_on_attack_3` | C3 | 24 | 41 | 0.00% | 0.00% | 0.6453 | — | 1 |
| `reverse_light_on_attack_3` | C4 | 24 | 41 | 0.00% | 0.00% | 0.4771 | — | 1 |
| `reverse_light_on_attack_3` | F | 24 | 41 | 100.00% | 0.00% | 1.0000 | 0 | 0 |

The false-alarm section gives FPR for each ambient capture. Those captures have zero positive windows, so TPR and AUROC are undefined.

### Window TPR comparison with Holm adjustment

*descriptive within these captures*

The paired moving-block bootstrap pools attacked windows across both attack types. The 95% intervals are two-sided percentile intervals. The p-values are one-sided and Holm-adjusted. Differences and bounds are in percentage points (pp). The shared lower bound comes from inverting the all-reject Holm test. Resampling reflects variation within captures. Between-capture and between-pair variation are outside its scope.

| Baseline | F minus baseline (pp) | 95% interval (pp) | Holm-adjusted p | Shared Holm lower bound (pp) |
| --- | ---: | ---: | ---: | ---: |
| C1 | 0.00 | [0.00, 0.00] | 1.0000000 | 0.00 |
| C2 | 51.15 | [43.61, 58.76] | 0.0004000 | 0.00 |
| C3 | 51.15 | [43.61, 58.76] | 0.0004000 | 0.00 |
| C4 | 51.15 | [43.61, 58.76] | 0.0004000 | 0.00 |

## False-alarm gate

Each method must keep both pooled rates at or below 3%. The ambient pool contains 2,286 negative windows. The within-capture pool contains 246 label-negative windows across both attack types, including clean windows before, during and after the labelled attack.

| Method | Ambient FPR | Ambient check | Within-capture FPR | Within-capture check | Combined gate |
| --- | ---: | ---: | ---: | ---: | ---: |
| P | 6.87% | FAIL | 0.00% | PASS | FAIL |
| C1 | 0.09% | PASS | 0.00% | PASS | PASS |
| C2 | 0.13% | PASS | 0.00% | PASS | PASS |
| C3 | 4.11% | FAIL | 0.00% | PASS | FAIL |
| C4 | 0.17% | PASS | 0.00% | PASS | PASS |
| F | 0.13% | PASS | 0.00% | PASS | PASS |

P fails the ambient cap at **6.87% against 3%**.

*Post hoc, descriptive.* P's false alarms concentrate in `ambient_dyno_drive_basic_short`, where its FPR is 34.38%.

| Ambient capture | Negative windows | P FPR | C1 FPR | C2 FPR | C3 FPR | C4 FPR | F FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ambient_dyno_drive_basic_short` | 445 | 34.38% | 0.22% | 0.00% | 0.45% | 0.00% | 0.22% |
| `ambient_dyno_drive_extended_long` | 658 | 0.46% | 0.00% | 0.46% | 6.53% | 0.61% | 0.15% |
| `ambient_dyno_idle_radio_infotainment` | 661 | 0.15% | 0.00% | 0.00% | 0.30% | 0.00% | 0.00% |
| `ambient_dyno_reverse` | 52 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| `ambient_highway_street_driving_diagnostics` | 470 | 0.00% | 0.21% | 0.00% | 10.00% | 0.00% | 0.21% |

## Superseded P rules

The protocol pre-specified both rules as secondary verdicts using the frozen scores and thresholds. Both use the common unscorable-capture rule and apply only the ambient false-alarm cap.

### `05e1652`

**NOT SUPPORTED.** This rule requires all Holm-adjusted lower bounds for P's pooled masquerade window TPR advantage over C1–C3 to exceed zero and P's pooled ambient FPR to be at most 3%. All 5 masquerades were scorable.

| Criterion | Verdict | TEST result |
| --- | --- | --- |
| All Holm-adjusted lower bounds exceed zero | **PASS** | Shared lower bound 45.80 percentage points. |
| P's ambient FPR is at most 3% | **FAIL** | 6.87% against 3%. |

| Baseline | P minus baseline (pp) | 95% interval (pp) | Holm-adjusted p | Shared Holm lower bound (pp) |
| --- | ---: | ---: | ---: | ---: |
| C1 | 55.38 | [43.87, 68.03] | 0.0003000 | 45.80 |
| C2 | 57.69 | [46.85, 70.00] | 0.0003000 | 45.80 |
| C3 | 57.69 | [46.85, 70.00] | 0.0003000 | 45.80 |

### `review_round`

**NOT SUPPORTED.** This rule uses a one-second deadline after onset. All 5 masquerades were scorable.

| Criterion | Verdict | TEST result |
| --- | --- | --- |
| P detects at least three of the five masquerades within one second of onset | **FAIL** | 2/5. |
| P strictly leads C1–C4 in masquerade detections | **FAIL** | P 2/5, C1 3/5, C2–C4 each 0/5. |
| P's ambient FPR is at most 3% | **FAIL** | 6.87% against 3%. |

The stored one-second delay table uses a dash when there was no timely alarm. These delays are before applying the method-level ambient cap.

| Masquerade capture | P delay (s) | C1 delay (s) | C2 delay (s) | C3 delay (s) | C4 delay (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `correlated_signal_attack_3_masquerade` | 0.681518 | — | — | — | — |
| `max_engine_coolant_temp_attack_masquerade` | — | 0.020922 | — | — | — |
| `max_speedometer_attack_3_masquerade` | 0.483511 | 0.483511 | — | — | — |
| `reverse_light_off_attack_3_masquerade` | — | — | — | — | — |
| `reverse_light_on_attack_3_masquerade` | — | 0.929722 | — | — | — |

## Post hoc, descriptive observation

On masquerade windows, P had AUROC 0.9884 and TPR 57.69%, versus C1's AUROC 0.6220 and TPR 2.31%. Under the `review_round` one-second endpoint, P detected 2/5 captures and C1 detected 3/5 before applying the ambient cap. The delay table shows that P detected `correlated_signal_attack_3_masquerade` at 0.681518 s and C1 missed it. This does not change the H2 verdict of **NOT SUPPORTED** and is not a confirmatory finding.

## DEV-to-TEST comparison (post hoc, descriptive)

The joint-freeze allocation section gives the final frozen DEV standings. [H2 DEV report](h2_dev_results.md#joint-freeze-f-allocation-bug-fix)

| Method | DEV masquerade | DEV targeted fabrication | DEV pooled | TEST masquerade | TEST targeted fabrication | TEST pooled |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| F | 7/8 | 8/8 | 15/16 | 3/5 | 5/5 | 8/10 |
| C1 | 7/8 | 8/8 | 15/16 | 3/5 | 5/5 | 8/10 |
| P | 4/8 | 3/8 | 7/16 | 0/5 | 0/5 | 0/10 |

## Files and hashes

These are SHA-256 digests of the committed file bytes. The ledger copy in the checkout matches the committed content after normalizing line endings. The window-flags digest matches the hash recorded in the full results.

| File | SHA-256 |
| --- | --- |
| [out/h2_test_primary.json](out/h2_test_primary.json) | `0fa8128da2af4729e1a8baed2d81ca9a1e43870d4144f53f28a58d8996a6e6e5` |
| [out/h2_test_results.json](out/h2_test_results.json) | `082f239e960aaffd0f93c51cb2747c370c74dc4532861b6101906ab7f867729f` |
| [out/h2_test_window_flags.json](out/h2_test_window_flags.json) | `092a749f4d1a9978394c7877cd891f804c2708b7a6d705e08ef2c3157116123f` |
| [out/test_ledger.jsonl](out/test_ledger.jsonl) | `4c5f37f297f08db5f45912975b7d93cde0de496a436b05230ffb2a4e6141e0f0` |
| [h2_protocol.md](h2_protocol.md) | `9f57de6ae96a2c57afc23d05b706ace6f8f0700174366afaf691da835e47f02b` |
| [h2_freeze.json](h2_freeze.json) | `1a667cb25d8b0bebff932aa940438c35ef3277693a6780f3a8a5cffc81eac5bc` |
| [DESIGN.md](DESIGN.md) | `a0e654248b63ce0a8ca479621207df628af9c2fa455531ac821e5859674d3fe3` |
| [h2_dev_results.md](h2_dev_results.md) | `97a5e2a45d87616d070c8343498455a876d704af97e85c1816358f7e38cf4c11` |

The six configuration digests below are the pins recorded in the freeze manifest.

| Method | Frozen configuration | Pinned SHA-256 |
| --- | --- | --- |
| P | [frozen/h2_round2/h2_review_P.json](frozen/h2_round2/h2_review_P.json) | `8450fdaf68d463041385db648ff87269bb61c12ed9a22361a0fc04c20178209c` |
| C1 | [frozen/h2_round2/h2_C1.json](frozen/h2_round2/h2_C1.json) | `8d34ba406e006381f209de1fd2d3443156900fb25376de5609d02bbfd89bfc52` |
| C2 | [frozen/h2_round2/h2_round3_C2.json](frozen/h2_round2/h2_round3_C2.json) | `54040d18ff1f9c9cd08f3062c4d4a0879e60b7c142c68e177bdec5670b0639be` |
| C3 | [frozen/h2_round2/h2_C3.json](frozen/h2_round2/h2_C3.json) | `2c7ee1b6ccf0732a39175d55873ae9546c66d2ec66951340b94e62fde52ebf31` |
| C4 | [frozen/h2_round2/h2_review_C4.json](frozen/h2_round2/h2_review_C4.json) | `2271f86299a8926a6d0164c1c0a2582c95320719c506f8467421d6210c2f05c6` |
| F | [frozen/h2_round2/h2_fusion_count_F.json](frozen/h2_round2/h2_fusion_count_F.json) | `25b539bb53da87d1861e9afbaec3b528bb3088982fd7321b220ed0ee421b0135` |
