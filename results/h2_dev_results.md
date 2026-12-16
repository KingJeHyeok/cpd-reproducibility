# H2 DEV results

The round-3 tables below preserve the results before the joint freeze count fix. The final DEV allocation and results appear in the joint freeze section.

**DEV, development; not confirmatory**

[amendment, round 3, DEV only, TEST unopened] Require clean performance and allow time for more than one causal window to close. The deadline is the smaller of 10 seconds and the elapsed time between the first and last labelled raw frames. A method earns hits only if pooled ambient FPR and pooled label-negative FPR across both attack types are each at most 3%.

[amendment, round 3, DEV only, TEST unopened] Repair calibration transfer and separate the per-signal reference from the threshold capture. The old C2 had 213/217 clean masquerade alarms. The two fields from CAN ID `0x51B` were present in every calibration window, and neither came from a labelled attack ID. `Unknown_6` and `Unknown_3` exceeded their entire reference in 213 and 108 clean windows respectively. For `Unknown_6`, the previous-window-centered maximum reached 389,924 versus 184,020 in ambient calibration. The old in-reference threshold then treated a new maximum as a smaller p-value than any observed calibration p-value. The repair excludes these two fields, requires observed variation in the ambient fit and both calibration captures, and uses basic-long for the per-signal reference and extended-short for threshold calibration with a pooled 1% cap. All 60 logged C2 settings were replayed.

[amendment, round 3, DEV only, TEST unopened] Calibrate the physical and timing branches directly under a shared ambient budget. At the old one-second deadline the standalone union hit 8/8 masquerades. The single threshold on the Bonferroni min-p score required either component's p-value to be below 0.7335%, so F kept only 1/8. Round 3 applies each share directly, with a strict OR at window close. Both branches use the same onset and deadline and a single flagged window qualifies. The selected shares maximize gated hits across masquerades and fabrications, then pooled window TPR.

[amendment, round 3, DEV only, TEST unopened] The primary method changed from P to F after the DEV results, and fabrication moved into the primary from secondary. At the switch P had 7/16, F had 10/16, and C1 had 15/16. The switch did not rescue H2 on DEV. P is the cross-signal physical-consistency detector in DESIGN, and C1 is the timing IDS listed as a baseline there. F combines their evidence in the spirit of DESIGN D3 to test incremental value over a timing IDS.

[amendment, round 3, DEV only, TEST unopened] Pin the amended bundle and require exact serialized DEV replay before claiming a run. The harness was re-pinned at the joint freeze with H1.

## Pooled DEV results

| Method | Masq. hits | Fab. hits | Total | Ambient FPR | Within-capture FPR | Masq. clean FPR | Fab. clean FPR | Masq. TPR | Fab. TPR | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| P | 4/8 | 3/8 | 7/16 | 0.86% | 0.46% | 0.46% | 0.46% | 52.33% | 39.38% | Pass |
| C1 | 7/8 | 8/8 | 15/16 | 0.98% | 0.00% | 0.00% | 0.00% | 12.44% | 98.96% | Pass |
| C2 | 0/8 | 0/8 | 0/16 | 0.06% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | Pass |
| C3 | 0/8 | 0/8 | 0/16 | 0.98% | 0.00% | 0.00% | 0.00% | 0.52% | 0.52% | Pass |
| C4 | 0/8 | 0/8 | 0/16 | 0.73% | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | Pass |
| F | 2/8 | 8/8 | 10/16 | 0.61% | 0.00% | 0.00% | 0.00% | 8.81% | 89.12% | Pass |

## Per-capture DEV detections

Cells give credited delays in seconds from the first labelled frame to window close. An em dash is a miss. The JSON includes ungated delays, window counts, TPR, FPR, AUROC and run delays.

### Masquerade

| Capture | Deadline (s) | P | C1 | C2 | C3 | C4 | F |
|---|---:|---:|---:|---:|---:|---:|---:|
| `correlated_signal_attack_1` | 10.000 | 0.808 | 0.808 | — | — | — | 0.808 |
| `correlated_signal_attack_2` | 10.000 | 0.170 | — | — | — | — | — |
| `max_speedometer_attack_1` | 10.000 | 0.991 | 0.991 | — | — | — | 2.991 |
| `max_speedometer_attack_2` | 10.000 | 0.991 | 0.991 | — | — | — | — |
| `reverse_light_off_attack_1` | 6.719 | — | 0.372 | — | — | — | — |
| `reverse_light_off_attack_2` | 10.000 | — | 0.831 | — | — | — | — |
| `reverse_light_on_attack_1` | 10.000 | — | 0.071 | — | — | — | — |
| `reverse_light_on_attack_2` | 10.000 | — | 0.593 | — | — | — | — |

### Targeted fabrication

| Capture | Deadline (s) | P | C1 | C2 | C3 | C4 | F |
|---|---:|---:|---:|---:|---:|---:|---:|
| `correlated_signal_attack_1` | 10.000 | 0.808 | 0.808 | — | — | — | 0.808 |
| `correlated_signal_attack_2` | 10.000 | 0.170 | 1.170 | — | — | — | 1.170 |
| `max_speedometer_attack_1` | 10.000 | — | 0.991 | — | — | — | 0.991 |
| `max_speedometer_attack_2` | 10.000 | 0.991 | 0.991 | — | — | — | 0.991 |
| `reverse_light_off_attack_1` | 6.719 | — | 0.372 | — | — | — | 0.372 |
| `reverse_light_off_attack_2` | 10.000 | — | 0.831 | — | — | — | 0.831 |
| `reverse_light_on_attack_1` | 10.000 | — | 0.071 | — | — | — | 1.071 |
| `reverse_light_on_attack_2` | 10.000 | — | 0.593 | — | — | — | 0.593 |

## Cumulative configurations

| Method | Through review | New round-3 configs | Round-3 replays | Cumulative configs | Active # |
|---|---:|---:|---:|---:|---:|
| P | 60 | 0 | 0 | 60 | 31 |
| C1 | 30 | 0 | 0 | 30 | 5 |
| C2 | 60 | 0 | 60 | 60 | 1 |
| C3 | 30 | 0 | 0 | 30 | 7 |
| C4 | 24 | 0 | 0 | 24 | 1 |
| F | 1 | 9 | 0 | 10 | 2 |

Historical P totals include its failed fit and scored ablations. The JSON gives descriptive pooled windows with a paired moving-block bootstrap. [DEV results JSON](out/h2_dev_results.json) [Configuration log](h2_dev_log.md)

## Joint freeze F allocation bug fix

**2026-12-07, DEV only.** The original 0.15/0.85 shares and strict add-one cutoffs gave F 5/817 ambient alarms (0.61%). Allocate all eight nominal slots in whole inclusive exceedance counts. The table shows every tested allocation using the original objective of pooled gated capture hits, then pooled window TPR, then earliest configuration.

| Config | P count | C1 count | Masquerade hits | Fabrication hits | Pooled hits | Pooled window TPR | Ambient FPR | Within-capture FPR |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | 0 | 8 | 7/8 | 8/8 | 15/16 | 55.70% | 0.98% | 0.00% |
| 12 | 1 | 7 | 7/8 | 8/8 | 15/16 | 55.70% | 0.98% | 0.00% |
| 13 | 2 | 6 | 3/8 | 8/8 | 11/16 | 54.15% | 0.98% | 0.00% |
| 14 | 3 | 5 | 2/8 | 8/8 | 10/16 | 48.96% | 0.98% | 0.00% |
| 15 | 4 | 4 | 2/8 | 8/8 | 10/16 | 61.40% | 0.98% | 0.00% |
| 16 | 5 | 3 | 2/8 | 8/8 | 10/16 | 50.78% | 0.98% | 0.46% |
| 17 | 6 | 2 | 4/8 | 8/8 | 12/16 | 59.33% | 0.98% | 0.46% |
| 18 | 7 | 1 | 4/8 | 8/8 | 12/16 | 63.73% | 0.98% | 0.46% |
| 19 | 8 | 0 | 4/8 | 3/8 | 7/16 | 45.85% | 0.86% | 0.46% |

All allocations passed both false-alarm checks. Configuration 11 (P = 0, C1 = 8) and configuration 12 tied on hits and pooled window TPR. The earlier configuration was frozen. F reached 15/16 (7/8 masquerades and 8/8 fabrications), tying C1 at 15/16. P recorded 7/16 and C2, C3 and C4 each recorded 0/16. H2 still failed its strict-lead criterion on DEV.

The nine attempts bring F to 19 cumulative configurations. All H2 thresholds and the pre-existing P and C1–C4 metrics reproduced exactly. F rose from 10/16 to 15/16 and ambient FPR rose from 0.61% to 0.98% (8/817). Its within-capture FPR remained 0.00%. All 16 DEV attack captures were scorable. Clean windows after the labelled attack count toward false alarms and can penalize state-based detectors such as P.

The run used Python 3.11.5 with NumPy 2.4.2. The JSON contains the updated full window and capture results and preserves the round-3 results under `fusion_count_bug_fix.previous`. [DEV results JSON](out/h2_dev_results.json)
