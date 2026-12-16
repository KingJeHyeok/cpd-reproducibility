# H1 DEV results after pre-freeze review

DEV, development; not confirmatory

Macro TPR, matched TPR and standardized partial AUROC use severity 0.5. The matched column uses each method’s own selection-clean 1% quantile. Its achieved FPR can fall below 1% under ties. The full tables and thresholds are in the JSON.

The tables through the clamp and restoration audit record the A6–A9 review. The A10 section below records the adopted D1 and its comparisons.

## Amended arm and frozen ablations

DEV, development; not confirmatory

| Method | TPR 1% | TPR 5% | Matched TPR | pAUROC ≤2% | Selection FPR 1% / 5% | Fit FPR 1% / 5% | Configs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| D1 | 37.19% | 56.45% | 37.51% | 0.671 | 0.93% / 4.47% | 1.21% / 3.03% | 60 |
| B1 | 0.00% | 0.00% | 0.00% | 0.500 | 0.00% / 0.00% | 0.00% / 0.00% | 1 |
| B2 | 28.15% | 41.95% | 25.78% | 0.623 | 1.49% / 3.54% | 1.82% / 4.04% | 30 |
| B3 | 37.46% | 49.35% | 38.10% | 0.662 | 0.93% / 4.66% | 0.81% / 4.44% | 30 |
| B3c | 40.89% | 53.02% | 39.82% | 0.669 | 1.12% / 5.03% | 0.61% / 3.84% | 30 |
| B4 | 13.46% | 43.23% | 12.53% | 0.546 | 1.49% / 7.26% | 0.40% / 5.66% | 30 |
| B5 | 1.38% | 3.33% | 1.04% | 0.501 | 1.30% / 2.79% | 0.40% / 0.81% | 30 |
| No condition matching | 39.27% | 55.12% | 37.75% | 0.680 | 1.30% / 4.28% | 0.81% / 5.05% | 9 |
| No physics features | 18.60% | 33.28% | 21.26% | 0.594 | 0.56% / 4.47% | 1.21% / 3.84% | 1 |
| No retrieval | 22.32% | 36.69% | 23.41% | 0.622 | 0.56% / 3.54% | 0.81% / 3.84% | 1 |

Round 2 gave D1 a +3.74 pp lead over B3 at 1%. The amended run gives D1 -3.70 pp against B3c. With the same revised thresholds and the full sampled population, the contrast is -3.50 pp. At selection-clean matched FPR it is -2.31 pp. Changing calibration, baseline implementations and the FPR-constrained selection rule together prevents attributing the total shift to any one change.

At 1%, D1 minus B3c is +13.87 pp on V/I families and -20.48 pp on T families. The tuned no-condition-matching configuration scores 39.27% TPR, +2.08 pp relative to D1.

D1’s independently held-out fit-cell FPR is 1.21% at 1%, with a maximum of 3.75% on VAH06. The 3% cap applies to pooled FPR and remains above the pooled transfer estimate. B2’s fit-cell figures are descriptive because the other fit cells contribute to its fleet. B5 trains on 200 calibration-cell missions outside the sampled evaluation grid.

### Amended 1% contrasts

| D1 minus | Difference | 95% interval | Holm p | Holm lower bound |
| --- | ---: | --- | ---: | ---: |
| B2 | +9.04 pp | [+7.18, +10.88] pp | 0.0005 | -5.27 pp |
| B3 | -0.27 pp | [-2.15, +1.60] pp | 1.0000 | -5.27 pp |
| B3c | -3.70 pp | [-5.59, -1.81] pp | 1.0000 | -5.27 pp |
| B4 | +23.73 pp | [+21.63, +25.72] pp | 0.0005 | -5.27 pp |
| B5 | +35.81 pp | [+34.08, +37.51] pp | 0.0005 | -5.27 pp |

### FPR-matched 1% contrasts

| D1 minus | Difference | 95% interval | Holm p | Holm lower bound |
| --- | ---: | --- | ---: | ---: |
| B2 | +11.73 pp | [+0.80, +16.52] pp | 0.0546 | -8.86 pp |
| B3 | -0.59 pp | [-8.73, +6.81] pp | 1.0000 | -8.86 pp |
| B3c | -2.31 pp | [-10.67, +4.23] pp | 1.0000 | -8.86 pp |
| B4 | +24.98 pp | [+14.90, +35.67] pp | 0.0020 | -8.86 pp |
| B5 | +36.47 pp | [+27.35, +37.83] pp | 0.0005 | -8.86 pp |

### Standardized partial AUROC contrasts

| D1 minus | Difference | 95% interval | Holm p | Holm lower bound |
| --- | ---: | --- | ---: | ---: |
| B2 | +4.76 pp | [+0.20, +8.43] pp | 0.0615 | -4.05 pp |
| B3 | +0.94 pp | [-3.90, +6.81] pp | 0.7323 | -4.05 pp |
| B3c | +0.15 pp | [-4.77, +6.19] pp | 0.7323 | -4.05 pp |
| B4 | +12.47 pp | [+7.27, +16.99] pp | 0.0005 | -4.05 pp |
| B5 | +17.02 pp | [+13.68, +20.63] pp | 0.0005 | -4.05 pp |

## Original-protocol arm

DEV, development; not confirmatory

The round-1 winners use the P2 mission grid, calibration, 5% endpoint and 10% cap. The historical detector settings and B5 forest are fixed.

| Method | TPR 1% | TPR 5% | Matched TPR | pAUROC ≤2% | Selection FPR 1% / 5% | Fit FPR 1% / 5% | Configs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| D1 | 47.60% | 68.76% | 0.00% | 0.588 | 3.67% / 7.33% | 4.67% / 9.50% | 30 |
| B1 | 0.00% | 0.00% | 0.00% | 0.500 | 0.00% / 0.00% | 0.00% / 0.00% | 1 |
| B2 | 0.00% | 36.38% | 0.00% | 0.513 | 0.00% / 10.00% | 0.00% / 9.17% | 9 |
| B3 | 1.31% | 67.62% | 1.00% | 0.555 | 1.33% / 3.33% | 0.83% / 4.33% | 12 |
| B4 | 15.40% | 19.52% | 4.40% | 0.517 | 5.00% / 7.17% | 0.67% / 2.17% | 9 |
| B5 | 2.21% | 4.50% | 2.98% | 0.507 | 0.83% / 2.00% | 3.83% / 7.67% | 6 |

### P2 5% contrasts

| D1 minus | Difference | 95% interval | Holm p | Holm lower bound |
| --- | ---: | --- | ---: | ---: |
| B2 | +32.38 pp | [+30.21, +34.52] pp | 0.0004 | -0.48 pp |
| B3 | +1.14 pp | [-0.76, +3.05] pp | 0.1253 | -0.48 pp |
| B4 | +49.24 pp | [+46.95, +51.55] pp | 0.0004 | -0.48 pp |
| B5 | +64.26 pp | [+62.02, +66.48] pp | 0.0004 | -0.48 pp |

## Population and score ceilings

| Cell | Group | Eligible | Lost to history (additional vs P2) | Sampled | Envelope excluded | Evaluated |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| VAH01 | fit | 810 | 100 (80) | 100 | 20 (20.00%) | 80 |
| VAH02 | calibration | 610 | 100 (80) | 100 | 26 (26.00%) | 74 |
| VAH05 | selection | 1463 | 100 (80) | 100 | 1 (1.00%) | 99 |
| VAH06 | fit | 940 | 100 (80) | 100 | 20 (20.00%) | 80 |
| VAH07 | calibration | 266 | 100 (80) | 100 | 0 (0.00%) | 100 |
| VAH09 | selection | 759 | 100 (80) | 100 | 14 (14.00%) | 86 |
| VAH10 | fit | 1393 | 100 (80) | 100 | 42 (42.00%) | 58 |
| VAH11 | calibration | 313 | 100 (80) | 100 | 0 (0.00%) | 100 |
| VAH12 | selection | 2300 | 100 (80) | 100 | 0 (0.00%) | 100 |
| VAH13 | fit | 1018 | 100 (80) | 100 | 1 (1.00%) | 99 |
| VAH15 | calibration | 541 | 100 (80) | 100 | 5 (5.00%) | 95 |
| VAH16 | selection | 547 | 100 (80) | 100 | 0 (0.00%) | 100 |
| VAH20 | fit | 597 | 100 (80) | 100 | 13 (13.00%) | 87 |
| VAH23 | calibration | 681 | 100 (80) | 100 | 4 (4.00%) | 96 |
| VAH26 | selection | 1102 | 100 (80) | 100 | 3 (3.00%) | 97 |
| VAH27 | fit | 565 | 100 (80) | 100 | 9 (9.00%) | 91 |
| VAH28 | calibration | 158 | 100 (80) | 58 | 0 (0.00%) | 58 |
| VAH30 | selection | 899 | 100 (80) | 100 | 45 (45.00%) | 55 |

For each amended method and ablation, 0.00% of evaluated missions have a score ceiling below either threshold. B1’s ceiling equals its threshold, so its strict alarm rule never fires. B5’s single pooled forest has the same possible score range on every cell. B4 alone has causal sample scores. Its descriptive delay summaries are in the JSON.

## Per-family and per-channel TPR

Entries show 1% / 5% nominal threshold TPR. A mixed family contributes to both channel groups.

| Arm | Method | Family or channel | Severity 0.25 | Severity 0.5 | Severity 1.0 |
| --- | --- | --- | ---: | ---: | ---: |
| Amended | D1 | cooling_curve_imitation | 49.72% / 73.74% | 62.94% / 82.12% | 79.70% / 89.20% |
| Amended | D1 | partial_cv_current_hold | 2.98% / 9.68% | 17.69% / 43.95% | 64.43% / 92.74% |
| Amended | D1 | replay_rest_healthy | 1.12% / 5.03% | 1.49% / 5.03% | 2.23% / 9.50% |
| Amended | D1 | stealth_voltage_noise | 17.32% / 43.20% | 34.64% / 65.18% | 58.85% / 84.17% |
| Amended | D1 | temp_elevation_injection | 9.68% / 24.77% | 29.98% / 58.47% | 61.82% / 82.87% |
| Amended | D1 | temp_suppress_bias | 6.89% / 17.13% | 21.42% / 41.53% | 52.89% / 77.65% |
| Amended | D1 | time_shift_charge | 63.69% / 95.53% | 92.18% / 98.88% | 97.21% / 99.07% |
| Amended | D1 | V/I | 21.28% / 38.36% | 36.50% / 53.26% | 55.68% / 71.37% |
| Amended | D1 | T | 16.85% / 30.17% | 28.96% / 46.79% | 49.16% / 64.80% |
| Amended | B1 | cooling_curve_imitation | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| Amended | B1 | partial_cv_current_hold | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| Amended | B1 | replay_rest_healthy | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| Amended | B1 | stealth_voltage_noise | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| Amended | B1 | temp_elevation_injection | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| Amended | B1 | temp_suppress_bias | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| Amended | B1 | time_shift_charge | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| Amended | B1 | V/I | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| Amended | B1 | T | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| Amended | B2 | cooling_curve_imitation | 14.34% / 27.75% | 20.86% / 37.80% | 37.43% / 51.40% |
| Amended | B2 | partial_cv_current_hold | 2.23% / 5.03% | 5.40% / 22.16% | 46.55% / 59.40% |
| Amended | B2 | replay_rest_healthy | 1.30% / 4.28% | 1.30% / 4.66% | 1.30% / 5.40% |
| Amended | B2 | stealth_voltage_noise | 12.66% / 25.14% | 28.86% / 46.00% | 53.63% / 73.93% |
| Amended | B2 | temp_elevation_injection | 6.52% / 14.53% | 18.81% / 35.20% | 53.63% / 70.76% |
| Amended | B2 | temp_suppress_bias | 13.04% / 27.75% | 31.84% / 49.53% | 60.89% / 78.21% |
| Amended | B2 | time_shift_charge | 58.85% / 91.43% | 89.94% / 98.32% | 97.02% / 99.07% |
| Amended | B2 | V/I | 18.76% / 31.47% | 31.38% / 42.78% | 49.63% / 59.45% |
| Amended | B2 | T | 8.80% / 18.58% | 18.20% / 31.80% | 38.31% / 51.44% |
| Amended | B3 | cooling_curve_imitation | 35.38% / 53.63% | 52.51% / 67.60% | 73.93% / 84.92% |
| Amended | B3 | partial_cv_current_hold | 0.93% / 7.45% | 1.30% / 8.57% | 54.00% / 80.26% |
| Amended | B3 | replay_rest_healthy | 1.86% / 5.40% | 2.05% / 6.33% | 3.91% / 9.31% |
| Amended | B3 | stealth_voltage_noise | 2.79% / 11.92% | 4.66% / 14.34% | 11.36% / 26.63% |
| Amended | B3 | temp_elevation_injection | 37.62% / 61.45% | 72.44% / 86.03% | 87.52% / 96.46% |
| Amended | B3 | temp_suppress_bias | 22.35% / 36.13% | 52.89% / 72.81% | 83.43% / 94.60% |
| Amended | B3 | time_shift_charge | 12.29% / 48.79% | 76.35% / 89.76% | 88.27% / 94.04% |
| Amended | B3 | V/I | 4.47% / 18.39% | 21.09% / 29.75% | 39.39% / 52.56% |
| Amended | B3 | T | 24.30% / 39.15% | 44.97% / 58.19% | 62.20% / 71.32% |
| Amended | B3c | cooling_curve_imitation | 42.27% / 58.66% | 59.40% / 71.88% | 75.23% / 86.03% |
| Amended | B3c | partial_cv_current_hold | 1.12% / 11.17% | 1.68% / 13.22% | 62.20% / 85.66% |
| Amended | B3c | replay_rest_healthy | 1.86% / 5.77% | 2.05% / 7.45% | 4.66% / 10.61% |
| Amended | B3c | stealth_voltage_noise | 3.17% / 15.27% | 6.33% / 20.48% | 13.97% / 31.66% |
| Amended | B3c | temp_elevation_injection | 46.00% / 70.02% | 76.91% / 89.01% | 89.20% / 98.32% |
| Amended | B3c | temp_suppress_bias | 24.02% / 41.34% | 59.40% / 77.28% | 85.66% / 97.02% |
| Amended | B3c | time_shift_charge | 25.33% / 63.87% | 80.45% / 91.81% | 87.71% / 94.97% |
| Amended | B3c | V/I | 7.87% / 24.02% | 22.63% / 33.24% | 42.13% / 55.73% |
| Amended | B3c | T | 28.54% / 43.95% | 49.44% / 61.41% | 63.69% / 73.00% |
| Amended | B4 | cooling_curve_imitation | 1.30% / 6.89% | 1.12% / 6.89% | 0.74% / 6.33% |
| Amended | B4 | partial_cv_current_hold | 1.68% / 21.04% | 2.23% / 44.69% | 13.78% / 82.31% |
| Amended | B4 | replay_rest_healthy | 1.68% / 7.08% | 1.49% / 7.45% | 1.68% / 7.45% |
| Amended | B4 | stealth_voltage_noise | 1.49% / 10.24% | 1.68% / 11.92% | 1.49% / 21.23% |
| Amended | B4 | temp_elevation_injection | 21.60% / 67.97% | 35.20% / 77.47% | 54.75% / 86.78% |
| Amended | B4 | temp_suppress_bias | 2.05% / 17.50% | 8.57% / 54.93% | 40.04% / 78.21% |
| Amended | B4 | time_shift_charge | 19.37% / 88.45% | 43.95% / 99.26% | 70.76% / 100.00% |
| Amended | B4 | V/I | 6.05% / 31.70% | 12.34% / 40.83% | 21.93% / 52.75% |
| Amended | B4 | T | 6.66% / 24.86% | 11.59% / 36.69% | 24.30% / 44.69% |
| Amended | B5 | cooling_curve_imitation | 1.49% / 2.79% | 1.49% / 2.79% | 1.49% / 2.79% |
| Amended | B5 | partial_cv_current_hold | 1.49% / 2.98% | 1.30% / 2.98% | 0.93% / 2.98% |
| Amended | B5 | replay_rest_healthy | 1.30% / 2.79% | 1.49% / 2.79% | 1.49% / 2.98% |
| Amended | B5 | stealth_voltage_noise | 1.68% / 3.72% | 1.68% / 4.10% | 1.86% / 4.84% |
| Amended | B5 | temp_elevation_injection | 1.12% / 3.35% | 1.12% / 3.72% | 1.12% / 3.72% |
| Amended | B5 | temp_suppress_bias | 2.05% / 2.79% | 2.42% / 3.35% | 2.61% / 5.59% |
| Amended | B5 | time_shift_charge | 0.37% / 3.91% | 0.19% / 3.54% | 0.00% / 4.28% |
| Amended | B5 | V/I | 1.21% / 3.35% | 1.16% / 3.35% | 1.07% / 3.77% |
| Amended | B5 | T | 1.49% / 2.93% | 1.63% / 3.17% | 1.68% / 3.77% |
| Amended | No condition matching | cooling_curve_imitation | 29.61% / 41.34% | 38.92% / 52.33% | 59.40% / 73.93% |
| Amended | No condition matching | partial_cv_current_hold | 4.47% / 10.61% | 21.60% / 45.44% | 79.52% / 95.90% |
| Amended | No condition matching | replay_rest_healthy | 0.93% / 4.84% | 1.12% / 5.03% | 2.23% / 8.57% |
| Amended | No condition matching | stealth_voltage_noise | 17.69% / 39.48% | 37.06% / 60.34% | 62.57% / 80.45% |
| Amended | No condition matching | temp_elevation_injection | 13.22% / 26.63% | 42.64% / 64.06% | 75.61% / 90.69% |
| Amended | No condition matching | temp_suppress_bias | 17.13% / 31.66% | 39.85% / 59.78% | 74.30% / 86.41% |
| Amended | No condition matching | time_shift_charge | 75.79% / 93.85% | 93.67% / 98.88% | 97.21% / 99.07% |
| Amended | No condition matching | V/I | 24.72% / 37.20% | 38.36% / 52.42% | 60.38% / 71.00% |
| Amended | No condition matching | T | 15.22% / 26.12% | 30.63% / 45.30% | 52.89% / 64.90% |
| Amended | No physics features | cooling_curve_imitation | 55.87% / 75.98% | 68.53% / 83.43% | 81.19% / 90.50% |
| Amended | No physics features | partial_cv_current_hold | 0.56% / 4.47% | 0.56% / 4.47% | 0.56% / 5.03% |
| Amended | No physics features | replay_rest_healthy | 0.74% / 4.47% | 1.30% / 5.21% | 2.61% / 11.36% |
| Amended | No physics features | stealth_voltage_noise | 8.19% / 20.67% | 20.67% / 40.04% | 46.00% / 66.29% |
| Amended | No physics features | temp_elevation_injection | 2.79% / 24.95% | 29.80% / 56.05% | 57.17% / 79.14% |
| Amended | No physics features | temp_suppress_bias | 1.49% / 6.89% | 8.75% / 37.80% | 45.81% / 69.83% |
| Amended | No physics features | time_shift_charge | 0.56% / 5.77% | 0.56% / 5.96% | 1.49% / 21.42% |
| Amended | No physics features | V/I | 2.51% / 8.85% | 5.77% / 13.92% | 12.66% / 26.02% |
| Amended | No physics features | T | 15.22% / 28.07% | 27.09% / 45.62% | 46.69% / 62.71% |
| Amended | No retrieval | cooling_curve_imitation | 0.56% / 3.54% | 0.56% / 3.54% | 0.56% / 3.54% |
| Amended | No retrieval | partial_cv_current_hold | 0.93% / 8.75% | 2.05% / 37.06% | 5.59% / 74.49% |
| Amended | No retrieval | replay_rest_healthy | 0.93% / 4.84% | 0.93% / 5.03% | 0.93% / 6.15% |
| Amended | No retrieval | stealth_voltage_noise | 10.99% / 33.71% | 27.56% / 54.56% | 53.45% / 80.45% |
| Amended | No retrieval | temp_elevation_injection | 0.93% / 3.54% | 5.40% / 9.31% | 18.06% / 26.44% |
| Amended | No retrieval | temp_suppress_bias | 18.25% / 35.57% | 33.71% / 50.65% | 52.51% / 65.92% |
| Amended | No retrieval | time_shift_charge | 76.54% / 94.97% | 86.03% / 96.65% | 91.81% / 97.95% |
| Amended | No retrieval | V/I | 22.35% / 35.57% | 29.14% / 48.32% | 37.94% / 64.76% |
| Amended | No retrieval | T | 5.17% / 11.87% | 10.15% / 17.13% | 18.02% / 25.51% |
| P2 | D1 | cooling_curve_imitation | 61.83% / 80.67% | 69.83% / 85.33% | 77.33% / 91.83% |
| P2 | D1 | partial_cv_current_hold | 12.00% / 22.67% | 44.17% / 70.17% | 73.50% / 90.50% |
| P2 | D1 | replay_rest_healthy | 7.50% / 12.83% | 8.33% / 14.33% | 10.67% / 19.33% |
| P2 | D1 | stealth_voltage_noise | 28.00% / 58.67% | 42.33% / 74.17% | 67.00% / 90.67% |
| P2 | D1 | temp_elevation_injection | 23.83% / 45.50% | 51.00% / 77.00% | 69.67% / 90.50% |
| P2 | D1 | temp_suppress_bias | 10.67% / 28.33% | 37.67% / 66.00% | 63.83% / 87.33% |
| P2 | D1 | time_shift_charge | 76.50% / 91.83% | 79.83% / 94.33% | 79.83% / 94.50% |
| P2 | D1 | V/I | 31.00% / 46.50% | 43.67% / 63.25% | 57.75% / 73.75% |
| P2 | D1 | T | 25.96% / 41.83% | 41.71% / 60.67% | 55.38% / 72.25% |
| P2 | B1 | cooling_curve_imitation | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| P2 | B1 | partial_cv_current_hold | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| P2 | B1 | replay_rest_healthy | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| P2 | B1 | stealth_voltage_noise | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| P2 | B1 | temp_elevation_injection | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| P2 | B1 | temp_suppress_bias | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| P2 | B1 | time_shift_charge | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| P2 | B1 | V/I | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| P2 | B1 | T | 0.00% / 0.00% | 0.00% / 0.00% | 0.00% / 0.00% |
| P2 | B2 | cooling_curve_imitation | 0.00% / 27.33% | 0.00% / 32.83% | 0.00% / 40.67% |
| P2 | B2 | partial_cv_current_hold | 0.00% / 10.00% | 0.00% / 32.33% | 0.00% / 48.83% |
| P2 | B2 | replay_rest_healthy | 0.00% / 10.17% | 0.00% / 10.50% | 0.00% / 12.67% |
| P2 | B2 | stealth_voltage_noise | 0.00% / 26.33% | 0.00% / 38.83% | 0.00% / 60.17% |
| P2 | B2 | temp_elevation_injection | 0.00% / 23.50% | 0.00% / 29.50% | 0.00% / 48.83% |
| P2 | B2 | temp_suppress_bias | 0.00% / 19.50% | 0.00% / 33.50% | 0.00% / 56.83% |
| P2 | B2 | time_shift_charge | 0.00% / 70.33% | 0.00% / 77.17% | 0.00% / 78.17% |
| P2 | B2 | V/I | 0.00% / 29.21% | 0.00% / 39.71% | 0.00% / 49.96% |
| P2 | B2 | T | 0.00% / 20.12% | 0.00% / 26.58% | 0.00% / 39.75% |
| P2 | B3 | cooling_curve_imitation | 1.33% / 58.17% | 1.33% / 75.00% | 1.33% / 89.17% |
| P2 | B3 | partial_cv_current_hold | 1.17% / 8.83% | 1.00% / 89.00% | 1.00% / 99.00% |
| P2 | B3 | replay_rest_healthy | 1.33% / 4.50% | 1.33% / 4.83% | 1.33% / 5.67% |
| P2 | B3 | stealth_voltage_noise | 1.33% / 5.17% | 1.33% / 5.17% | 1.33% / 13.83% |
| P2 | B3 | temp_elevation_injection | 1.33% / 97.67% | 1.33% / 100.00% | 1.33% / 100.00% |
| P2 | B3 | temp_suppress_bias | 1.33% / 90.50% | 1.33% / 99.50% | 1.33% / 99.83% |
| P2 | B3 | time_shift_charge | 1.50% / 99.33% | 1.50% / 99.83% | 1.50% / 99.83% |
| P2 | B3 | V/I | 1.33% / 29.46% | 1.29% / 49.71% | 1.29% / 54.58% |
| P2 | B3 | T | 1.33% / 62.71% | 1.33% / 69.83% | 1.33% / 73.67% |
| P2 | B4 | cooling_curve_imitation | 5.00% / 7.17% | 5.00% / 7.17% | 5.00% / 7.17% |
| P2 | B4 | partial_cv_current_hold | 5.00% / 7.17% | 5.00% / 7.17% | 5.33% / 7.67% |
| P2 | B4 | replay_rest_healthy | 5.00% / 7.17% | 5.00% / 7.17% | 5.00% / 7.00% |
| P2 | B4 | stealth_voltage_noise | 4.67% / 7.17% | 5.17% / 7.00% | 5.33% / 7.17% |
| P2 | B4 | temp_elevation_injection | 5.00% / 7.17% | 5.00% / 7.17% | 5.00% / 7.17% |
| P2 | B4 | temp_suppress_bias | 5.00% / 7.17% | 5.00% / 7.17% | 5.00% / 7.17% |
| P2 | B4 | time_shift_charge | 10.50% / 33.67% | 77.67% / 93.83% | 100.00% / 100.00% |
| P2 | B4 | V/I | 6.29% / 13.79% | 23.21% / 28.79% | 28.92% / 30.46% |
| P2 | B4 | T | 5.00% / 7.17% | 5.00% / 7.17% | 5.00% / 7.12% |
| P2 | B5 | cooling_curve_imitation | 0.83% / 1.83% | 0.83% / 1.83% | 0.83% / 2.00% |
| P2 | B5 | partial_cv_current_hold | 2.17% / 5.33% | 3.17% / 6.17% | 4.33% / 9.33% |
| P2 | B5 | replay_rest_healthy | 0.83% / 2.00% | 0.83% / 2.00% | 0.83% / 2.00% |
| P2 | B5 | stealth_voltage_noise | 2.50% / 5.33% | 2.67% / 6.83% | 3.83% / 8.17% |
| P2 | B5 | temp_elevation_injection | 1.17% / 2.17% | 1.17% / 2.33% | 1.50% / 3.67% |
| P2 | B5 | temp_suppress_bias | 1.17% / 2.33% | 1.00% / 2.67% | 1.33% / 3.50% |
| P2 | B5 | time_shift_charge | 3.00% / 7.00% | 5.83% / 9.67% | 13.17% / 19.50% |
| P2 | B5 | V/I | 2.12% / 4.92% | 3.12% / 6.17% | 5.54% / 9.75% |
| P2 | B5 | T | 1.00% / 2.08% | 0.96% / 2.21% | 1.12% / 2.79% |

## Clamp and restoration audit

Counts use the full amended DEV copy grid across all 18 cells. A changed sample equal to a bound is an observable clamp indicator. A clamp-only restoration requires every restored difference to match clipping an out-of-envelope clean value to its bound.

| Family | Copies | Clamp-affected | Clamp by channel | Clamp-only restoration | Substantive restoration |
| --- | ---: | ---: | --- | ---: | ---: |
| cooling_curve_imitation | 5274 | 609 | T 609 | 0 | 0 |
| partial_cv_current_hold | 5274 | 609 | T 609 | 609 | 0 |
| replay_rest_healthy | 5274 | 588 | T 588 | 0 | 0 |
| stealth_voltage_noise | 5274 | 609 | T 609 | 609 | 0 |
| temp_elevation_injection | 5274 | 609 | T 609 | 0 | 0 |
| temp_suppress_bias | 5274 | 609 | T 609 | 0 | 0 |
| time_shift_charge | 5274 | 609 | T 609 | 609 | 0 |

Selim was exercised through replay self-tests only. The manifest stages the freeze for a future reviewed commit. TEST remained unopened.


## A10 leave-channel-out matching

DEV, development; not confirmatory

Configuration 69 (k=55) was adopted. The 1% selection macro TPR was 38.18% at 0.93% clean FPR, versus 37.19% at 0.93% for the round-2 D1. The candidate met the 1.5% clean FPR cap.

At the fixed 1% thresholds, T-family macro TPR changed by +1.12 pp (rise observed). V/I-family macro TPR changed by +0.56 pp (within the 2 pp loss allowance).

| Method | TPR 1% | TPR 5% | Matched TPR | pAUROC ≤2% | Selection FPR 1% / 5% | Fit FPR 1% / 5% | Configs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A10 D1 | 38.18% | 59.86% | 38.55% | 0.676 | 0.93% / 5.77% | 0.81% / 3.64% | 70 |
| Round-2 D1 | 37.19% | 56.45% | 37.51% | 0.671 | 0.93% / 4.47% | 1.21% / 3.03% | 60 |
| B3c | 40.89% | 53.02% | 39.82% | 0.669 | 1.12% / 5.03% | 0.61% / 3.84% | 30 |
| No condition matching | 39.27% | 55.12% | 37.75% | 0.680 | 1.30% / 4.28% | 0.81% / 5.05% | 9 |

The no-condition-matching row uses the D1 retained after A10 and the A7 sweep over the nine historical B3 neighbour counts.

### Family and channel-group TPR at 1%

Severity 0.5. Mixed families contribute to both channel groups.

| Family or group | A10 D1 | Round-2 D1 | B3c | A10 − round-2 | A10 − B3c |
| --- | ---: | ---: | ---: | ---: | ---: |
| cooling_curve_imitation | 49.16% | 62.94% | 59.40% | -13.78 pp | -10.24 pp |
| partial_cv_current_hold | 19.55% | 17.69% | 1.68% | +1.86 pp | +17.88 pp |
| replay_rest_healthy | 1.30% | 1.49% | 2.05% | -0.19 pp | -0.74 pp |
| stealth_voltage_noise | 33.71% | 34.64% | 6.33% | -0.93 pp | +27.37 pp |
| temp_elevation_injection | 38.92% | 29.98% | 76.91% | +8.94 pp | -37.99 pp |
| temp_suppress_bias | 30.91% | 21.42% | 59.40% | +9.50 pp | -28.49 pp |
| time_shift_charge | 93.67% | 92.18% | 80.45% | +1.49 pp | +13.22 pp |
| V/I | 37.06% | 36.50% | 22.63% | +0.56 pp | +14.43 pp |
| T | 30.07% | 28.96% | 49.44% | +1.12 pp | -19.37 pp |

### Selection-clean FPR-matched secondary

Each method uses its own strict 1% selection-clean quantile.

| Method | Realized clean FPR | Matched macro TPR | A10 minus method |
| --- | ---: | ---: | ---: |
| A10 D1 | 0.93% | 38.55% | — |
| Round-2 D1 | 0.93% | 37.51% | +1.04 pp |
| B3c | 0.93% | 39.82% | -1.28 pp |
| No condition matching | 0.93% | 37.75% | +0.80 pp |

### Held-out fit-cell transfer FPR

Entries give 1% / 5% nominal calibration threshold FPR.

| Cell | A10 D1 | Round-2 D1 | B3c | No condition matching |
| --- | ---: | ---: | ---: | ---: |
| VAH01 | 0.00% / 1.25% | 0.00% / 2.50% | 0.00% / 1.25% | 0.00% / 3.75% |
| VAH06 | 1.25% / 3.75% | 3.75% / 3.75% | 0.00% / 2.50% | 0.00% / 2.50% |
| VAH10 | 1.72% / 5.17% | 0.00% / 1.72% | 1.72% / 6.90% | 0.00% / 8.62% |
| VAH13 | 0.00% / 4.04% | 1.01% / 3.03% | 1.01% / 7.07% | 0.00% / 4.04% |
| VAH20 | 0.00% / 2.30% | 0.00% / 2.30% | 0.00% / 2.30% | 1.15% / 4.60% |
| VAH27 | 2.20% / 5.49% | 2.20% / 4.40% | 1.10% / 3.30% | 3.30% / 7.69% |
| Pooled | 0.81% / 3.64% | 1.21% / 3.03% | 0.61% / 3.84% | 0.81% / 5.05% |

A10 ran with Python 3.12.14 and NumPy 2.3.5.
The review used Python 3.11.5 and NumPy 2.4.2. A10 reproduced the reviewed D1 and B3c primary TPRs and clean FPRs. The joint freeze verified the D1 metrics under the pinned runtime.

### A10 selection sweep and limitations

All ten logged configurations use leave-channel-out matching and the same remaining settings. TPR is the severity-0.5 selection macro average. The table follows the logged order and uses the 1.5% selection FPR cap at the primary operating point. [DEV results JSON](out/h1_dev_results.json)

| Run | k | Calibration cutoff at 1% | Calibration cutoff at 5% | Selection macro TPR at 1% | Selection FPR at 1% | Selection FPR at 5% | Eligible |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 61 | 20 | 4.617009267 | 2.823361048 | 37.38% | 1.49% | 4.47% | Yes |
| 62 | 8 | 4.773458193 | 3.228826156 | 25.17% | 0.37% | 2.79% | Yes |
| 63 | 12 | 4.772350901 | 3.005682604 | 27.16% | 0.37% | 4.47% | Yes |
| 64 | 16 | 3.921973336 | 2.823361048 | 34.93% | 1.30% | 5.59% | Yes |
| 65 | 24 | 4.765800242 | 2.823361048 | 30.17% | 0.37% | 5.21% | Yes |
| 66 | 28 | 4.796622135 | 2.823361048 | 28.54% | 0.74% | 4.84% | Yes |
| 67 | 32 | 4.689724895 | 3.005682604 | 33.25% | 0.74% | 4.66% | Yes |
| 68 | 40 | 4.634090797 | 3.005682604 | 36.95% | 0.74% | 3.91% | Yes |
| 69 | 55 | 4.634674670 | 2.823361048 | 38.18% | 0.93% | 5.77% | Yes |
| 70 | 80 | 3.921973336 | 3.005682604 | 41.39% | 1.86% | 4.47% | No |

Run 69 (k = 55) was adopted. Its +0.99 pp margin over round-2 D1 is within tuning noise. Among the nine eligible configurations, selection TPR still tracks selection FPR (Spearman ρ = 0.81). Across all ten, including the ineligible k = 80, ρ = 0.864, close to the review estimate of 0.87. Both figures use average ranks for ties. Within the T group, `temp_elevation_injection` rose by +8.94 pp and `temp_suppress_bias` by +9.50 pp, while `cooling_curve_imitation` fell by −13.78 pp. B5 was near null at low FPR (1.38% macro TPR at 1.30% realized selection FPR at the 1% operating point). The no-condition-matching ablation beat D1 on the DEV primary operating point (39.27% versus 38.18% macro TPR).

P2 recorded that the earlier design proposed Selim noise as primary, but the P1 audit found zero usable local Selim payloads. P2 made the seven generated families primary, and Selim was retained as an external secondary outside the H1 decision after source and replay specifications were pinned.

The joint freeze replay used Python 3.11.5 and NumPy 2.4.2. It reproduced all H1 DEV thresholds and metrics exactly, including the A10 D1 primary and full-population blocks and the original P2 arm.
