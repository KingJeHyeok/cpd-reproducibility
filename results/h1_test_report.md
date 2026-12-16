# H1 confirmatory TEST report

## Status

**H1 confirmatory TEST, run 2 of 2 under the 2026-12-07 deviation.** Frozen commit `0fb278b` (tag `cpd-h1h2-freeze-2026-12-07-rev1`). Results commit `3597243`.

The H1 ledger records `started` (`654c36e`), then `aborted_prescoring`, then `started` (`0fb278b`), then `completed` with result SHA-256 `c2f48686fd2001e326368a8be8fc37fd9946b2beb7aed915ba3123d67508a410`. The committed and on-disk results both match that hash. [Committed ledger path](out/test_ledger.jsonl)

## Pre-specified decision

**Overall verdict: supported** for the amended H1 protocol. The estimand is conditional on the TEST cells and held-out TEST families. [H1 protocol](h1_protocol.md)

| Protocol clause | Observed result | Verdict |
| --- | ---: | ---: |
| All primary Holm lower bounds are greater than zero | Shared 95% lower bound +8.47 percentage points for each contrast | **Pass** |
| D1 primary clean FPR is at most 3% | 0.74% | **Pass** |
| Primary and FPR-matched contrasts agree in sign for every Holm baseline | Positive in both analyses for B2, B3, B3c, B4 and B5 | **Pass** |

B1 scores zero and appears as a descriptive verifier baseline. The Holm family consists of B2, B3, B3c, B4 and B5. The TEST-clean matched thresholds supply the sign check. The primary decision uses the frozen DEV thresholds.

## Primary table

The primary endpoint uses severity 0.5 and the threshold calibrated at 1% DEV clean FPR. It pools missions across TEST cells within each family and weights families equally. TPR is true-positive rate. FPR is false-positive rate. AUROC is the area under the ROC curve.

| Method | Macro TPR | Clean FPR | AUROC |
| --- | ---: | ---: | ---: |
| D1 | 63.67% | 0.74% | 0.9454 |
| B1 | 0.00% | 0.00% | 0.5000 |
| B2 | 54.06% | 0.92% | 0.8569 |
| B3 | 46.49% | 1.10% | 0.8573 |
| B3c | 47.28% | 0.37% | 0.8655 |
| B4 | 9.73% | 1.10% | 0.8538 |
| B5 | 1.00% | 1.10% | 0.7607 |
| No condition matching | 60.04% | 0.37% | 0.9291 |
| No physics features | 47.93% | 0.37% | 0.9199 |
| No retrieval | 24.81% | 0.37% | 0.7500 |

The protocol uses 10,000 paired mission-level bootstrap draws within cells. The intervals are marginal percentile intervals. Holm adjusts the one-sided p-values at zero and the shared lower bound uses inversion of the test that rejects every contrast.

| Contrast | Difference (pp) | Marginal 95% interval (pp) | Holm p | Shared 95% lower bound (pp) |
| --- | ---: | ---: | ---: | ---: |
| D1 − B2 | +9.60 | [+8.23, +10.97] | 0.00049995 | +8.47 |
| D1 − B3 | +17.18 | [+15.36, +19.00] | 0.00049995 | +8.47 |
| D1 − B3c | +16.39 | [+14.60, +18.15] | 0.00049995 | +8.47 |
| D1 − B4 | +53.93 | [+52.38, +55.54] | 0.00049995 | +8.47 |
| D1 − B5 | +62.67 | [+61.19, +64.09] | 0.00049995 | +8.47 |

## Where D1 wins and where it loses

D1 trails B3 and B3c on `bias_voltage_up` and `stuck_temperature`. It trails B2 on VAH25 and on `bias_voltage_up` and `slow_drift_voltage_rest`. It trails B3 and B3c on the T channel. D1 leads B2, B3 and B3c on `current_gain_scale`, `relaxation_curve_imitation` and `voltage_sag_injection`.

Each family entry gives TPR (%) at severity 0.25 / 0.5 / 1.0. The ablation column names are shortened here.

### Per-family TPR at 1% DEV-FPR

| Family | D1 | B1 | B2 | B3 | B3c | B4 | B5 | No matching | No physics | No retrieval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bias_voltage_up` | 21.18 / 24.68 / 26.34 | 0.00 / 0.00 / 0.00 | 24.86 / 24.86 / 28.73 | 24.86 / 75.69 / 85.82 | 23.94 / 82.32 / 85.82 | 1.10 / 1.29 / 13.81 | 1.66 / 1.66 / 2.03 | 20.81 / 24.13 / 25.23 | 23.94 / 23.94 / 23.94 | 0.55 / 0.55 / 0.74 |
| `coordinated_hide_heating` | 100.00 / 100.00 / 100.00 | 0.00 / 0.00 / 0.00 | 97.24 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 35.17 / 47.70 / 69.06 | 0.55 / 0.92 / 0.74 | 100.00 / 100.00 / 100.00 | 93.74 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 |
| `current_gain_scale` | 62.43 / 88.95 / 100.00 | 0.00 / 0.00 / 0.00 | 40.52 / 81.03 / 84.71 | 1.10 / 6.63 / 24.86 | 0.37 / 4.24 / 23.94 | 1.66 / 4.42 / 28.91 | 0.37 / 0.37 / 0.37 | 57.09 / 89.69 / 100.00 | 0.37 / 0.37 / 0.74 | 3.50 / 9.02 / 28.91 |
| `relaxation_curve_imitation` | 83.43 / 89.87 / 95.21 | 0.00 / 0.00 / 0.00 | 67.03 / 68.69 / 71.64 | 77.16 / 80.29 / 85.82 | 78.45 / 81.40 / 87.29 | 7.92 / 10.68 / 15.29 | 1.10 / 1.10 / 1.10 | 78.08 / 86.74 / 91.34 | 93.00 / 94.84 / 98.16 | 0.37 / 0.37 / 0.74 |
| `slow_drift_voltage_rest` | 25.41 / 53.41 / 93.92 | 0.00 / 0.00 / 0.00 | 19.71 / 57.64 / 74.77 | 0.55 / 0.74 / 4.97 | 0.18 / 0.37 / 9.21 | 1.10 / 1.29 / 3.68 | 1.47 / 1.47 / 1.47 | 16.39 / 38.31 / 86.92 | 11.60 / 39.04 / 77.53 | 2.21 / 14.18 / 40.33 |
| `stuck_temperature` | 3.13 / 7.92 / 24.31 | 0.00 / 0.00 / 0.00 | 0.92 / 1.47 / 5.89 | 9.76 / 28.55 / 34.99 | 15.65 / 27.81 / 36.83 | 1.29 / 1.66 / 1.84 | 0.37 / 0.74 / 1.29 | 2.03 / 5.34 / 20.99 | 6.26 / 10.50 / 17.50 | 0.18 / 0.18 / 0.18 |
| `voltage_sag_injection` | 49.17 / 80.85 / 99.26 | 0.00 / 0.00 / 0.00 | 40.70 / 44.75 / 69.80 | 19.89 / 33.52 / 59.48 | 20.81 / 34.81 / 59.12 | 1.10 / 1.10 / 2.58 | 0.74 / 0.74 / 0.74 | 50.64 / 76.06 / 99.45 | 45.30 / 66.85 / 89.69 | 33.52 / 49.36 / 73.85 |

### Per-family TPR at 5% DEV-FPR

| Family | D1 | B1 | B2 | B3 | B3c | B4 | B5 | No matching | No physics | No retrieval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bias_voltage_up` | 27.81 / 28.36 / 38.86 | 0.00 / 0.00 / 0.00 | 26.89 / 27.07 / 33.70 | 29.47 / 93.55 / 93.55 | 29.83 / 96.50 / 96.50 | 22.65 / 49.36 / 95.40 | 5.89 / 8.10 / 8.66 | 27.62 / 27.81 / 34.81 | 27.07 / 27.07 / 26.89 | 3.31 / 3.31 / 3.31 |
| `coordinated_hide_heating` | 100.00 / 100.00 / 100.00 | 0.00 / 0.00 / 0.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 6.26 / 7.18 / 9.21 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 |
| `current_gain_scale` | 93.37 / 100.00 / 100.00 | 0.00 / 0.00 / 0.00 | 67.77 / 97.61 / 100.00 | 6.81 / 21.73 / 28.73 | 5.89 / 24.13 / 28.73 | 26.34 / 77.90 / 100.00 | 2.58 / 2.76 / 3.31 | 89.13 / 100.00 / 100.00 | 4.42 / 5.16 / 7.18 | 51.93 / 74.95 / 85.82 |
| `relaxation_curve_imitation` | 97.79 / 98.53 / 99.63 | 0.00 / 0.00 / 0.00 | 73.48 / 75.87 / 80.48 | 93.19 / 95.76 / 98.16 | 93.37 / 96.69 / 97.79 | 44.20 / 52.12 / 62.98 | 4.24 / 4.05 / 3.87 | 96.13 / 98.53 / 98.71 | 98.71 / 99.08 / 100.00 | 7.73 / 1.84 / 5.34 |
| `slow_drift_voltage_rest` | 59.48 / 93.19 / 100.00 | 0.00 / 0.00 / 0.00 | 38.31 / 71.82 / 83.06 | 3.50 / 4.24 / 17.50 | 3.68 / 4.42 / 23.94 | 15.65 / 26.15 / 60.22 | 2.39 / 2.58 / 2.76 | 36.65 / 67.03 / 99.82 | 20.07 / 65.38 / 91.90 | 30.76 / 57.09 / 91.34 |
| `stuck_temperature` | 14.36 / 24.13 / 39.23 | 0.00 / 0.00 / 0.00 | 2.95 / 4.05 / 15.47 | 23.39 / 36.83 / 43.28 | 28.91 / 40.52 / 49.17 | 10.68 / 15.47 / 28.91 | 4.60 / 4.79 / 5.89 | 10.13 / 16.57 / 32.23 | 13.63 / 18.97 / 26.70 | 2.76 / 2.76 / 2.76 |
| `voltage_sag_injection` | 88.03 / 99.63 / 100.00 | 0.00 / 0.00 / 0.00 | 44.94 / 53.59 / 84.35 | 40.88 / 56.54 / 78.82 | 41.25 / 58.20 / 80.29 | 7.55 / 12.52 / 61.88 | 2.58 / 2.95 / 3.13 | 84.53 / 97.97 / 100.00 | 67.22 / 87.29 / 96.50 | 83.43 / 90.61 / 97.97 |

The contrasts below use the primary endpoint. V/I is the voltage/current group and T is temperature. A family targeting both groups contributes to both.

### Per-family contrasts (D1 minus baseline, pp)

| Family | B1 | B2 | B3 | B3c | B4 | B5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `bias_voltage_up` | +24.68 | -0.18 | -51.01 | -57.64 | +23.39 | +23.02 |
| `coordinated_hide_heating` | +100.00 | +0.00 | +0.00 | +0.00 | +52.30 | +99.08 |
| `current_gain_scale` | +88.95 | +7.92 | +82.32 | +84.71 | +84.53 | +88.58 |
| `relaxation_curve_imitation` | +89.87 | +21.18 | +9.58 | +8.47 | +79.19 | +88.77 |
| `slow_drift_voltage_rest` | +53.41 | -4.24 | +52.67 | +53.04 | +52.12 | +51.93 |
| `stuck_temperature` | +7.92 | +6.45 | -20.63 | -19.89 | +6.26 | +7.18 |
| `voltage_sag_injection` | +80.85 | +36.10 | +47.33 | +46.04 | +79.74 | +80.11 |

### Per-cell contrasts (D1 minus baseline, pp)

| Cell | B1 | B2 | B3 | B3c | B4 | B5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| VAH17 | +58.68 | +3.30 | +21.76 | +19.12 | +48.13 | +58.35 |
| VAH22 | +58.59 | +35.82 | +18.32 | +17.08 | +54.66 | +57.45 |
| VAH24 | +73.86 | +4.54 | +17.39 | +18.05 | +56.37 | +73.86 |
| VAH25 | +63.89 | -5.09 | +11.84 | +11.84 | +56.26 | +61.55 |

### Per-channel contrasts (D1 minus baseline, pp)

| Channel group | B1 | B2 | B3 | B3c | B4 | B5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V/I | +72.96 | +10.13 | +23.48 | +22.44 | +61.88 | +71.92 |
| T | +53.96 | +3.22 | -10.31 | -9.94 | +29.28 | +53.13 |

Sign counts use positive / zero / negative.

| Baseline | Cells | Families | Channel groups |
| --- | ---: | ---: | ---: |
| B1 | 4 / 0 / 0 | 7 / 0 / 0 | 2 / 0 / 0 |
| B2 | 3 / 0 / 1 | 4 / 1 / 2 | 2 / 0 / 0 |
| B3 | 4 / 0 / 0 | 4 / 1 / 2 | 1 / 0 / 1 |
| B3c | 4 / 0 / 0 | 4 / 1 / 2 | 1 / 0 / 1 |
| B4 | 4 / 0 / 0 | 7 / 0 / 0 | 2 / 0 / 0 |
| B5 | 4 / 0 / 0 | 7 / 0 / 0 | 2 / 0 / 0 |

## Secondaries

### TEST-clean FPR-matched TPR and standardized pAUROC

The matched endpoint uses each method's own TEST-clean 1% quantile with strict alarms above the threshold. The bootstrap re-estimates the threshold in each draw. Partial AUROC uses McClish standardization over FPR up to 2%. Both endpoints use severity 0.5.

| Method | Matched macro TPR | Realized matched clean FPR | Standardized pAUROC |
| --- | ---: | ---: | ---: |
| D1 | 64.30% | 0.74% | 0.8261 |
| B1 | 0.00% | 0.00% | 0.5000 |
| B2 | 54.06% | 0.92% | 0.7642 |
| B3 | 45.41% | 0.92% | 0.7292 |
| B3c | 47.28% | 0.37% | 0.7356 |
| B4 | 8.08% | 0.92% | 0.5407 |
| B5 | 0.89% | 0.92% | 0.5003 |
| No condition matching | 60.04% | 0.37% | 0.8024 |
| No physics features | 50.22% | 0.92% | 0.7483 |
| No retrieval | 26.70% | 0.92% | 0.6345 |

#### FPR-matched TPR Holm contrasts

| Contrast | Difference (pp) | Marginal 95% interval (pp) | Holm p | Shared 95% lower bound (pp) |
| --- | ---: | ---: | ---: | ---: |
| D1 − B2 | +10.23 | [+5.23, +19.52] | 0.00049995 | +5.97 |
| D1 − B3 | +18.89 | [+12.97, +27.62] | 0.00049995 | +5.97 |
| D1 − B3c | +17.02 | [+11.81, +26.07] | 0.00049995 | +5.97 |
| D1 − B4 | +56.22 | [+50.54, +65.32] | 0.00049995 | +5.97 |
| D1 − B5 | +63.40 | [+58.41, +72.03] | 0.00049995 | +5.97 |

#### Standardized pAUROC Holm contrasts

Differences in standardized pAUROC are on the 0–100 scale.

| Contrast | Difference (pp) | Marginal 95% interval (pp) | Holm p | Shared 95% lower bound (pp) |
| --- | ---: | ---: | ---: | ---: |
| D1 − B2 | +6.20 | [+3.37, +9.17] | 0.00049995 | +3.76 |
| D1 − B3 | +9.70 | [+6.79, +12.52] | 0.00049995 | +3.76 |
| D1 − B3c | +9.06 | [+6.25, +12.19] | 0.00049995 | +3.76 |
| D1 − B4 | +28.54 | [+24.58, +31.80] | 0.00049995 | +3.76 |
| D1 − B5 | +32.58 | [+30.04, +35.13] | 0.00049995 | +3.76 |

### Full-population sensitivity

**Supported.** This sensitivity includes the full sampled grid and keeps the amended DEV thresholds fixed. The shared primary lower bound is +8.02 pp. D1 clean FPR is 0.83%, within the 3% cap. All primary and FPR-matched contrasts agree in sign.

| Method | Macro TPR | Clean FPR | AUROC |
| --- | ---: | ---: | ---: |
| D1 | 63.62% | 0.83% | 0.9449 |
| B1 | 0.00% | 0.00% | 0.5000 |
| B2 | 54.50% | 0.83% | 0.8584 |
| B3 | 46.67% | 1.00% | 0.8547 |
| B3c | 47.14% | 0.33% | 0.8627 |
| B4 | 9.76% | 1.17% | 0.8538 |
| B5 | 0.90% | 1.00% | 0.7594 |
| No condition matching | 59.26% | 0.50% | 0.9287 |
| No physics features | 47.21% | 0.50% | 0.9183 |
| No retrieval | 24.48% | 0.33% | 0.7494 |

| Contrast | Difference (pp) | Marginal 95% interval (pp) | Holm p | Shared 95% lower bound (pp) |
| --- | ---: | ---: | ---: | ---: |
| D1 − B2 | +9.12 | [+7.81, +10.43] | 0.00049995 | +8.02 |
| D1 − B3 | +16.95 | [+15.24, +18.67] | 0.00049995 | +8.02 |
| D1 − B3c | +16.48 | [+14.81, +18.14] | 0.00049995 | +8.02 |
| D1 − B4 | +53.86 | [+52.33, +55.36] | 0.00049995 | +8.02 |
| D1 − B5 | +62.71 | [+61.33, +64.07] | 0.00049995 | +8.02 |

### Moving-block bootstrap sensitivity

**Supported.** The within-cell sensitivity resamples blocks of 10 consecutive evaluated missions in source-mission order. The primary contrasts retain the same point estimates. D1 clean FPR is 0.74%, and every primary and matched contrast agrees in sign.

| Contrast | Difference (pp) | Marginal 95% interval (pp) | Holm p | Shared 95% lower bound (pp) |
| --- | ---: | ---: | ---: | ---: |
| D1 − B2 | +9.60 | [+7.05, +13.68] | 0.00049995 | +7.55 |
| D1 − B3 | +17.18 | [+12.68, +22.39] | 0.00049995 | +7.55 |
| D1 − B3c | +16.39 | [+11.76, +21.49] | 0.00049995 | +7.55 |
| D1 − B4 | +53.93 | [+50.75, +57.85] | 0.00049995 | +7.55 |
| D1 − B5 | +62.67 | [+59.59, +66.40] | 0.00049995 | +7.55 |

The shared Holm lower bounds for the secondary endpoints are positive under both sensitivities.

| Sensitivity | FPR-matched TPR lower bound (pp) | Standardized pAUROC lower bound (pp) |
| --- | ---: | ---: |
| Full population | +4.52 | +2.86 |
| Moving blocks | +6.31 | +4.07 |

### Per-cell realized clean FPR

Each cell entry gives clean FPR (%) at the 1% / 5% DEV-FPR thresholds in the amended arm.

| Method | VAH17 | VAH22 | VAH24 | VAH25 |
| --- | ---: | ---: | ---: | ---: |
| D1 | 0.77 / 4.62 | 0.72 / 6.52 | 0.00 / 5.43 | 1.37 / 4.79 |
| B1 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| B2 | 0.00 / 2.31 | 1.45 / 4.35 | 0.00 / 0.78 | 2.05 / 3.42 |
| B3 | 0.77 / 5.38 | 1.45 / 9.42 | 0.00 / 3.10 | 2.05 / 4.79 |
| B3c | 0.00 / 6.92 | 0.72 / 8.70 | 0.78 / 3.10 | 0.00 / 4.79 |
| B4 | 1.54 / 4.62 | 0.72 / 4.35 | 0.78 / 7.75 | 1.37 / 6.16 |
| B5 | 0.00 / 2.31 | 1.45 / 3.62 | 0.00 / 0.78 | 2.74 / 2.74 |
| No condition matching | 0.00 / 4.62 | 0.72 / 5.80 | 0.00 / 2.33 | 0.68 / 4.11 |
| No physics features | 0.00 / 5.38 | 0.72 / 5.80 | 0.78 / 3.88 | 0.00 / 2.74 |
| No retrieval | 0.00 / 1.54 | 0.00 / 3.62 | 0.00 / 1.55 | 1.37 / 6.16 |

## Original-protocol arm (A9)

**Verdict: unsupported.** At P2's 5% DEV-FPR operating point, D1's realized TEST clean FPR is **11.7%**, above the **10% cap**. The cap limits false alarms because they quarantine healthy packs. This arm fails the cap even though its shared Holm lower bound is positive. [H1 protocol](h1_protocol.md)

A9 preserves the frozen round-1 configurations, the 20-mission history start, the original DEV calibration and the full P2 sample. It keeps the original fit-plus-selection fleet, the round-1 B5 artifact and the generator output directly. The table is for severity 0.5.

| Method | Macro TPR | Clean FPR | AUROC |
| --- | ---: | ---: | ---: |
| D1 | 75.10% | 11.67% | 0.9281 |
| B1 | 0.00% | 0.00% | 0.5000 |
| B2 | 49.43% | 6.83% | 0.8335 |
| B3 | 68.43% | 5.00% | 0.8935 |
| B4 | 17.00% | 3.17% | 0.6629 |
| B5 | 16.12% | 11.83% | 0.5727 |

The original Holm family consists of B2–B5.

| Contrast | Difference (pp) | Marginal 95% interval (pp) | Holm p | Shared 95% lower bound (pp) |
| --- | ---: | ---: | ---: | ---: |
| D1 − B2 | +25.67 | [+23.31, +28.10] | 0.00039996 | +4.86 |
| D1 − B3 | +6.67 | [+4.50, +8.83] | 0.00039996 | +4.86 |
| D1 − B4 | +58.10 | [+56.02, +60.10] | 0.00039996 | +4.86 |
| D1 − B5 | +58.98 | [+56.79, +61.17] | 0.00039996 | +4.86 |

## Selim external secondary

**The `trivial_rule` reaches TPR 1.0 at 0 clean FPR** for the full V+I replay under both interpolations, at every reported severity and for every source file. It flags a mission if any rest-current sample is nonzero or any V, I or T sample lies outside the protocol envelope. Selim is outside Holm and the H1 decision. [Selim card](selim_card.md)

The voltage-only arm applies voltage replay across the segment. The charge-current-only arm leaves rest current intact. The full arm replays voltage and current across the segment. Zero-order hold is the main interpolation. Linear interpolation uses the same source and offset.

**Post hoc, descriptive comparison.** D1 shows no consistent pooled advantage over B2 or No retrieval. At the 1% thresholds and severity 0.5, D1 trails both on the voltage-only and full arms under both interpolations. At severity 1.0, D1 edges B2 in the zero-order-hold voltage-only and full arms and trails No retrieval in both. In the linear charge-current-only arm, D1 leads both at severity 1.0, with TPR 3.13% versus 2.58% for B2 and 0.74% for No retrieval.

**Original Case2.** For `Datamodel_with_noises_Case2.mat`, every detector has near-zero TPR at the 1% thresholds across both interpolations and all arms, with a maximum of 2.82% (post hoc, descriptive). The trivial rule reaches 1.0 on this file in the full arm.

### Replay copy counts and clean FPR

Copy counts apply to each arm and interpolation. The same clean controls supply pooled clean FPR for all replays. The trivial rule is reported in the full arm.

| Source label | Source file | Copies at 1.0 | Copies at 0.25 | Copies at 0.5 |
| --- | ---: | ---: | ---: | ---: |
| Pooled | All sources | 543 | 543 | 543 |
| Case1 original | `Datamodel_with_noises_Case1.mat` | 140 | 146 | 132 |
| Case1 updated | `Datamodel_with_noises_case1_updated.mat` | 124 | 124 | 143 |
| Case2 original | `Datamodel_with_noises_Case2.mat` | 142 | 128 | 131 |
| Case2 updated | `Datamodel_with_noises_case2_updated.mat` | 137 | 145 | 137 |

| Method | Clean FPR at 1% DEV-FPR | Clean FPR at 5% DEV-FPR |
| --- | ---: | ---: |
| D1 | 0.74% | 5.34% |
| B1 | 0.00% | 0.00% |
| B2 | 0.92% | 2.76% |
| B3 | 1.10% | 5.71% |
| B3c | 0.37% | 5.89% |
| B4 | 1.10% | 5.71% |
| B5 | 1.10% | 2.39% |
| No condition matching | 0.37% | 4.24% |
| No physics features | 0.37% | 4.42% |
| No retrieval | 0.37% | 3.31% |
| `trivial_rule` | 0.00% | 0.00% |

Each TPR entry is a percentage triplet in severity order 1.0 / 0.25 / 0.5. The 1% DEV-FPR threshold is the external endpoint. The 5% threshold is supplemental.

### Zero-order hold, voltage only

| DEV-FPR | Method | Pooled | Case1 original | Case1 updated | Case2 original | Case2 updated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1% | D1 | 72.01 / 58.75 / 65.75 | 92.14 / 37.67 / 58.33 | 100.00 / 95.16 / 100.00 | 0.70 / 0.78 / 0.00 | 100.00 / 100.00 / 100.00 |
| 1% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 1% | B2 | 71.09 / 59.30 / 67.59 | 87.86 / 38.36 / 65.15 | 100.00 / 95.97 / 99.30 | 1.41 / 1.56 / 1.53 | 100.00 / 100.00 / 100.00 |
| 1% | B3 | 47.88 / 25.97 / 39.41 | 8.57 / 0.00 / 0.76 | 87.90 / 12.90 / 53.15 | 1.41 / 2.34 / 0.00 | 100.00 / 84.14 / 100.00 |
| 1% | B3c | 48.25 / 27.07 / 40.52 | 8.57 / 0.00 / 0.00 | 90.32 / 14.52 / 58.04 | 0.70 / 1.56 / 0.00 | 100.00 / 87.59 / 100.00 |
| 1% | B4 | 10.68 / 1.29 / 3.87 | 0.71 / 0.00 / 0.00 | 3.23 / 1.61 / 0.00 | 1.41 / 2.34 / 2.29 | 37.23 / 1.38 / 13.14 |
| 1% | B5 | 1.10 / 1.66 / 0.74 | 0.71 / 2.05 / 0.76 | 2.42 / 2.42 / 0.70 | 0.00 / 1.56 / 1.53 | 1.46 / 0.69 / 0.00 |
| 1% | No condition matching | 71.09 / 60.04 / 67.03 | 89.29 / 39.73 / 62.88 | 100.00 / 98.39 / 100.00 | 0.00 / 0.78 / 0.76 | 100.00 / 100.00 / 100.00 |
| 1% | No physics features | 57.09 / 37.94 / 46.96 | 37.86 / 0.00 / 1.52 | 95.97 / 53.23 / 81.12 | 0.70 / 0.00 / 0.00 | 100.00 / 96.55 / 100.00 |
| 1% | No retrieval | 73.11 / 64.64 / 70.53 | 97.14 / 55.48 / 78.03 | 100.00 / 99.19 / 100.00 | 0.00 / 1.56 / 0.00 | 100.00 / 100.00 / 100.00 |
| 5% | D1 | 75.14 / 66.11 / 72.01 | 98.57 / 57.53 / 78.03 | 100.00 / 100.00 / 100.00 | 6.34 / 4.69 / 6.11 | 100.00 / 100.00 / 100.00 |
| 5% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 5% | B2 | 73.85 / 62.98 / 69.80 | 96.43 / 49.32 / 72.73 | 100.00 / 98.39 / 100.00 | 3.52 / 2.34 / 2.29 | 100.00 / 100.00 / 100.00 |
| 5% | B3 | 54.88 / 37.57 / 46.96 | 21.43 / 6.85 / 1.52 | 100.00 / 33.87 / 76.22 | 4.93 / 5.47 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | B3c | 55.25 / 37.94 / 49.72 | 22.14 / 8.22 / 2.27 | 100.00 / 37.10 / 86.01 | 5.63 / 2.34 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | B4 | 38.67 / 16.21 / 27.81 | 6.43 / 7.53 / 6.82 | 44.35 / 7.26 / 8.39 | 6.34 / 6.25 / 7.63 | 100.00 / 41.38 / 87.59 |
| 5% | B5 | 19.89 / 9.02 / 15.65 | 6.43 / 6.16 / 6.06 | 25.00 / 8.87 / 14.69 | 2.82 / 2.34 / 3.82 | 46.72 / 17.93 / 37.23 |
| 5% | No condition matching | 73.48 / 66.67 / 71.09 | 95.00 / 60.27 / 75.76 | 100.00 / 100.00 / 100.00 | 3.52 / 3.91 / 4.58 | 100.00 / 100.00 / 100.00 |
| 5% | No physics features | 67.22 / 46.59 / 53.59 | 70.00 / 7.53 / 5.30 | 99.19 / 77.42 / 97.20 | 4.93 / 1.56 / 6.11 | 100.00 / 99.31 / 100.00 |
| 5% | No retrieval | 74.95 / 71.09 / 75.69 | 100.00 / 76.03 / 96.97 | 100.00 / 100.00 / 100.00 | 4.23 / 4.69 / 2.29 | 100.00 / 100.00 / 100.00 |

### Zero-order hold, charge current only

| DEV-FPR | Method | Pooled | Case1 original | Case1 updated | Case2 original | Case2 updated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1% | D1 | 3.68 / 0.74 / 0.74 | 0.00 / 0.68 / 0.00 | 0.00 / 1.61 / 2.10 | 1.41 / 0.78 / 0.00 | 13.14 / 0.00 / 0.73 |
| 1% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 1% | B2 | 4.05 / 0.92 / 0.74 | 1.43 / 0.68 / 0.76 | 0.81 / 1.61 / 0.00 | 1.41 / 0.78 / 1.53 | 12.41 / 0.69 / 0.73 |
| 1% | B3 | 6.63 / 1.10 / 2.03 | 0.71 / 0.68 / 1.52 | 1.61 / 0.81 / 2.10 | 1.41 / 2.34 / 0.00 | 22.63 / 0.69 / 4.38 |
| 1% | B3c | 6.26 / 0.37 / 1.47 | 0.71 / 0.00 / 0.00 | 0.00 / 0.00 / 0.70 | 0.70 / 1.56 / 0.00 | 23.36 / 0.00 / 5.11 |
| 1% | B4 | 1.10 / 1.10 / 1.10 | 0.71 / 0.00 / 0.00 | 1.61 / 1.61 / 0.00 | 1.41 / 2.34 / 2.29 | 0.73 / 0.69 / 2.19 |
| 1% | B5 | 1.29 / 1.10 / 1.10 | 0.71 / 0.68 / 0.76 | 2.42 / 1.61 / 0.70 | 1.41 / 1.56 / 1.53 | 0.73 / 0.69 / 1.46 |
| 1% | No condition matching | 4.05 / 0.92 / 0.55 | 0.71 / 0.68 / 0.00 | 0.81 / 2.42 / 0.70 | 0.00 / 0.78 / 0.76 | 14.60 / 0.00 / 0.73 |
| 1% | No physics features | 4.60 / 0.37 / 0.37 | 0.00 / 0.00 / 1.52 | 0.81 / 0.81 / 0.00 | 0.70 / 0.00 / 0.00 | 16.79 / 0.69 / 0.00 |
| 1% | No retrieval | 0.55 / 1.47 / 0.55 | 0.00 / 0.68 / 1.52 | 1.61 / 4.03 / 0.70 | 0.70 / 1.56 / 0.00 | 0.00 / 0.00 / 0.00 |
| 5% | D1 | 12.34 / 7.00 / 7.18 | 6.43 / 10.27 / 6.82 | 8.87 / 11.29 / 7.69 | 5.63 / 4.69 / 6.11 | 28.47 / 2.07 / 8.03 |
| 5% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 5% | B2 | 7.92 / 3.50 / 3.50 | 2.86 / 4.79 / 2.27 | 4.03 / 3.23 / 3.50 | 2.82 / 2.34 / 3.82 | 21.90 / 3.45 / 4.38 |
| 5% | B3 | 12.52 / 5.89 / 7.37 | 6.43 / 7.53 / 4.55 | 7.26 / 4.03 / 6.29 | 5.63 / 5.47 / 5.34 | 30.66 / 6.21 / 13.14 |
| 5% | B3c | 12.89 / 5.71 / 7.73 | 6.43 / 9.59 / 3.79 | 6.45 / 4.03 / 5.59 | 5.63 / 2.34 / 5.34 | 32.85 / 6.21 / 16.06 |
| 5% | B4 | 7.92 / 5.71 / 6.26 | 5.71 / 7.53 / 6.06 | 7.26 / 5.65 / 2.80 | 6.34 / 6.25 / 7.63 | 12.41 / 3.45 / 8.76 |
| 5% | B5 | 3.13 / 2.21 / 2.95 | 2.14 / 2.05 / 1.52 | 3.23 / 3.23 / 2.80 | 2.82 / 2.34 / 3.82 | 4.38 / 1.38 / 3.65 |
| 5% | No condition matching | 11.79 / 5.71 / 5.34 | 4.29 / 8.90 / 3.79 | 7.26 / 8.06 / 4.90 | 3.52 / 3.91 / 5.34 | 32.12 / 2.07 / 7.30 |
| 5% | No physics features | 10.50 / 4.42 / 4.97 | 4.29 / 7.53 / 3.79 | 6.45 / 5.65 / 3.50 | 4.93 / 1.56 / 6.11 | 26.28 / 2.76 / 6.57 |
| 5% | No retrieval | 5.16 / 4.97 / 4.24 | 5.71 / 4.79 / 4.55 | 4.03 / 8.87 / 4.20 | 3.52 / 4.69 / 2.29 | 7.30 / 2.07 / 5.84 |

### Zero-order hold, full V+I

| DEV-FPR | Method | Pooled | Case1 original | Case1 updated | Case2 original | Case2 updated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1% | D1 | 70.72 / 63.17 / 68.69 | 87.14 / 53.42 / 70.45 | 100.00 / 95.97 / 100.00 | 0.70 / 0.78 / 0.00 | 100.00 / 100.00 / 100.00 |
| 1% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 1% | B2 | 70.17 / 62.80 / 69.61 | 83.57 / 52.74 / 72.73 | 100.00 / 95.16 / 100.00 | 2.11 / 0.78 / 1.53 | 100.00 / 100.00 / 100.00 |
| 1% | B3 | 47.88 / 25.97 / 39.41 | 8.57 / 0.00 / 0.76 | 87.90 / 12.90 / 53.15 | 1.41 / 2.34 / 0.00 | 100.00 / 84.14 / 100.00 |
| 1% | B3c | 48.25 / 27.07 / 40.52 | 8.57 / 0.00 / 0.00 | 90.32 / 14.52 / 58.04 | 0.70 / 1.56 / 0.00 | 100.00 / 87.59 / 100.00 |
| 1% | B4 | 10.31 / 1.29 / 3.87 | 0.71 / 0.00 / 0.00 | 3.23 / 1.61 / 0.00 | 1.41 / 2.34 / 2.29 | 35.77 / 1.38 / 13.14 |
| 1% | B5 | 1.10 / 1.66 / 1.10 | 0.71 / 2.05 / 0.76 | 2.42 / 2.42 / 0.70 | 0.00 / 1.56 / 1.53 | 1.46 / 0.69 / 1.46 |
| 1% | No condition matching | 70.35 / 63.17 / 69.61 | 86.43 / 53.42 / 73.48 | 100.00 / 95.97 / 100.00 | 0.00 / 0.78 / 0.76 | 100.00 / 100.00 / 100.00 |
| 1% | No physics features | 57.09 / 37.94 / 46.96 | 37.86 / 0.00 / 1.52 | 95.97 / 53.23 / 81.12 | 0.70 / 0.00 / 0.00 | 100.00 / 96.55 / 100.00 |
| 1% | No retrieval | 72.56 / 66.30 / 72.19 | 95.00 / 60.96 / 84.85 | 100.00 / 100.00 / 100.00 | 0.00 / 1.56 / 0.00 | 100.00 / 100.00 / 100.00 |
| 1% | `trivial_rule` | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 |
| 5% | D1 | 74.59 / 70.17 / 73.85 | 96.43 / 72.60 / 86.36 | 100.00 / 100.00 / 100.00 | 6.34 / 4.69 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 5% | B2 | 72.01 / 66.85 / 73.11 | 90.00 / 63.70 / 84.85 | 100.00 / 98.39 / 100.00 | 2.82 / 2.34 / 3.82 | 100.00 / 100.00 / 100.00 |
| 5% | B3 | 54.70 / 37.57 / 46.96 | 20.71 / 6.85 / 1.52 | 100.00 / 33.87 / 76.22 | 4.93 / 5.47 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | B3c | 55.25 / 37.75 / 49.72 | 22.14 / 7.53 / 2.27 | 100.00 / 37.10 / 86.01 | 5.63 / 2.34 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | B4 | 39.04 / 15.65 / 27.62 | 7.14 / 7.53 / 6.06 | 45.16 / 7.26 / 8.39 | 6.34 / 6.25 / 7.63 | 100.00 / 39.31 / 87.59 |
| 5% | B5 | 32.04 / 16.21 / 25.60 | 5.00 / 4.79 / 2.27 | 38.71 / 8.87 / 22.38 | 2.82 / 2.34 / 3.82 | 83.94 / 46.21 / 72.26 |
| 5% | No condition matching | 73.11 / 69.43 / 73.11 | 93.57 / 70.55 / 84.09 | 100.00 / 100.00 / 100.00 | 3.52 / 3.91 / 4.58 | 100.00 / 100.00 / 100.00 |
| 5% | No physics features | 67.22 / 46.59 / 53.59 | 70.00 / 7.53 / 5.30 | 99.19 / 77.42 / 97.20 | 4.93 / 1.56 / 6.11 | 100.00 / 99.31 / 100.00 |
| 5% | No retrieval | 74.77 / 73.30 / 75.51 | 100.00 / 84.25 / 96.21 | 100.00 / 100.00 / 100.00 | 3.52 / 4.69 / 2.29 | 100.00 / 100.00 / 100.00 |
| 5% | `trivial_rule` | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 |

### Linear interpolation, voltage only

| DEV-FPR | Method | Pooled | Case1 original | Case1 updated | Case2 original | Case2 updated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1% | D1 | 70.53 / 56.54 / 65.19 | 86.43 / 31.51 / 56.82 | 100.00 / 92.74 / 99.30 | 0.70 / 0.78 / 0.00 | 100.00 / 100.00 / 100.00 |
| 1% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 1% | B2 | 71.45 / 56.91 / 67.59 | 87.86 / 34.25 / 66.67 | 100.00 / 91.13 / 97.90 | 2.82 / 1.56 / 1.53 | 100.00 / 99.31 / 100.00 |
| 1% | B3 | 46.22 / 25.05 / 37.75 | 7.86 / 0.00 / 0.76 | 81.45 / 10.48 / 46.85 | 1.41 / 2.34 / 0.00 | 100.00 / 82.76 / 100.00 |
| 1% | B3c | 47.33 / 25.78 / 38.67 | 8.57 / 0.00 / 0.00 | 86.29 / 11.29 / 51.05 | 0.70 / 1.56 / 0.00 | 100.00 / 85.52 / 100.00 |
| 1% | B4 | 8.29 / 1.10 / 3.13 | 0.71 / 0.00 / 0.00 | 2.42 / 1.61 / 0.00 | 1.41 / 2.34 / 2.29 | 28.47 / 0.69 / 10.22 |
| 1% | B5 | 1.10 / 1.10 / 1.29 | 0.71 / 2.05 / 0.76 | 2.42 / 0.00 / 0.70 | 0.00 / 1.56 / 2.29 | 1.46 / 0.69 / 1.46 |
| 1% | No condition matching | 70.90 / 57.27 / 66.85 | 88.57 / 35.62 / 62.12 | 100.00 / 91.13 / 100.00 | 0.00 / 0.78 / 0.76 | 100.00 / 100.00 / 100.00 |
| 1% | No physics features | 56.72 / 37.57 / 46.96 | 36.43 / 0.00 / 1.52 | 95.97 / 51.61 / 81.12 | 0.70 / 0.00 / 0.00 | 100.00 / 96.55 / 100.00 |
| 1% | No retrieval | 72.56 / 63.17 / 70.53 | 93.57 / 50.68 / 78.03 | 100.00 / 98.39 / 100.00 | 1.41 / 1.56 / 0.00 | 100.00 / 100.00 / 100.00 |
| 5% | D1 | 74.59 / 65.38 / 71.82 | 97.14 / 55.48 / 76.52 | 100.00 / 99.19 / 100.00 | 5.63 / 4.69 / 6.87 | 100.00 / 100.00 / 100.00 |
| 5% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 5% | B2 | 72.74 / 60.41 / 69.98 | 92.86 / 42.47 / 72.73 | 100.00 / 95.16 / 100.00 | 2.82 / 2.34 / 3.05 | 100.00 / 100.00 / 100.00 |
| 5% | B3 | 54.33 / 37.02 / 45.49 | 19.29 / 6.85 / 1.52 | 99.19 / 31.45 / 70.63 | 5.63 / 5.47 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | B3c | 54.70 / 37.57 / 47.33 | 20.00 / 8.22 / 2.27 | 100.00 / 35.48 / 76.92 | 5.63 / 2.34 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | B4 | 37.38 / 13.44 / 25.41 | 7.86 / 7.53 / 6.06 | 37.10 / 7.26 / 6.99 | 6.34 / 6.25 / 7.63 | 100.00 / 31.03 / 80.29 |
| 5% | B5 | 19.34 / 10.31 / 14.00 | 7.86 / 7.53 / 3.79 | 25.00 / 9.68 / 13.99 | 2.82 / 2.34 / 3.82 | 43.07 / 20.69 / 33.58 |
| 5% | No condition matching | 73.48 / 64.09 / 71.45 | 94.29 / 51.37 / 76.52 | 100.00 / 99.19 / 100.00 | 4.23 / 3.91 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | No physics features | 67.03 / 46.41 / 53.22 | 69.29 / 7.53 / 5.30 | 99.19 / 76.61 / 95.80 | 4.93 / 1.56 / 6.11 | 100.00 / 99.31 / 100.00 |
| 5% | No retrieval | 74.77 / 69.80 / 74.40 | 99.29 / 71.92 / 91.67 | 100.00 / 99.19 / 100.00 | 4.23 / 4.69 / 2.29 | 100.00 / 100.00 / 100.00 |

### Linear interpolation, charge current only

| DEV-FPR | Method | Pooled | Case1 original | Case1 updated | Case2 original | Case2 updated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1% | D1 | 3.13 / 0.74 / 0.92 | 2.14 / 1.37 / 0.76 | 0.81 / 0.81 / 2.10 | 1.41 / 0.78 / 0.00 | 8.03 / 0.00 / 0.73 |
| 1% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 1% | B2 | 2.58 / 1.10 / 0.92 | 1.43 / 1.37 / 0.76 | 0.81 / 1.61 / 0.70 | 2.11 / 0.78 / 1.53 | 5.84 / 0.69 / 0.73 |
| 1% | B3 | 4.97 / 1.10 / 1.29 | 0.71 / 0.68 / 1.52 | 1.61 / 0.81 / 2.10 | 1.41 / 2.34 / 0.00 | 16.06 / 0.69 / 1.46 |
| 1% | B3c | 3.50 / 0.37 / 0.55 | 0.71 / 0.00 / 0.00 | 0.00 / 0.00 / 0.70 | 0.70 / 1.56 / 0.00 | 12.41 / 0.00 / 1.46 |
| 1% | B4 | 1.10 / 1.10 / 1.10 | 0.71 / 0.00 / 0.00 | 1.61 / 1.61 / 0.00 | 1.41 / 2.34 / 2.29 | 0.73 / 0.69 / 2.19 |
| 1% | B5 | 1.47 / 1.10 / 0.92 | 0.71 / 0.68 / 0.76 | 2.42 / 1.61 / 0.70 | 1.41 / 1.56 / 1.53 | 1.46 / 0.69 / 0.73 |
| 1% | No condition matching | 3.13 / 0.55 / 0.37 | 1.43 / 0.68 / 0.00 | 0.81 / 0.81 / 0.70 | 0.00 / 0.78 / 0.76 | 10.22 / 0.00 / 0.00 |
| 1% | No physics features | 2.21 / 0.37 / 0.37 | 0.00 / 0.00 / 1.52 | 0.81 / 0.81 / 0.00 | 0.70 / 0.00 / 0.00 | 7.30 / 0.69 / 0.00 |
| 1% | No retrieval | 0.74 / 1.10 / 0.55 | 1.43 / 1.37 / 1.52 | 0.81 / 1.61 / 0.70 | 0.70 / 1.56 / 0.00 | 0.00 / 0.00 / 0.00 |
| 5% | D1 | 11.97 / 5.89 / 6.81 | 8.57 / 10.27 / 5.30 | 8.06 / 7.26 / 7.69 | 5.63 / 4.69 / 6.87 | 25.55 / 1.38 / 7.30 |
| 5% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 5% | B2 | 7.18 / 3.50 / 2.95 | 3.57 / 6.16 / 1.52 | 4.03 / 1.61 / 4.20 | 4.23 / 2.34 / 3.05 | 16.79 / 3.45 / 2.92 |
| 5% | B3 | 11.42 / 5.89 / 6.45 | 6.43 / 7.53 / 4.55 | 7.26 / 4.03 / 6.29 | 5.63 / 5.47 / 5.34 | 26.28 / 6.21 / 9.49 |
| 5% | B3c | 11.60 / 5.71 / 6.63 | 6.43 / 9.59 / 3.79 | 6.45 / 4.03 / 6.29 | 5.63 / 2.34 / 5.34 | 27.74 / 6.21 / 10.95 |
| 5% | B4 | 6.26 / 5.71 / 5.89 | 5.71 / 7.53 / 6.06 | 7.26 / 5.65 / 2.80 | 6.34 / 6.25 / 7.63 | 5.84 / 3.45 / 7.30 |
| 5% | B5 | 3.31 / 2.39 / 2.95 | 2.86 / 2.05 / 1.52 | 3.23 / 3.23 / 2.10 | 2.82 / 2.34 / 3.82 | 4.38 / 2.07 / 4.38 |
| 5% | No condition matching | 11.23 / 5.16 / 4.60 | 5.71 / 8.22 / 4.55 | 7.26 / 5.65 / 4.20 | 3.52 / 3.91 / 5.34 | 28.47 / 2.76 / 4.38 |
| 5% | No physics features | 9.21 / 4.60 / 4.79 | 4.29 / 7.53 / 3.79 | 6.45 / 5.65 / 3.50 | 4.93 / 1.56 / 6.11 | 21.17 / 3.45 / 5.84 |
| 5% | No retrieval | 5.34 / 4.42 / 4.24 | 7.14 / 4.11 / 5.30 | 4.84 / 6.45 / 4.20 | 3.52 / 4.69 / 2.29 | 5.84 / 2.76 / 5.11 |

### Linear interpolation, full V+I

| DEV-FPR | Method | Pooled | Case1 original | Case1 updated | Case2 original | Case2 updated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1% | D1 | 69.61 / 61.33 / 68.69 | 82.86 / 48.63 / 70.45 | 100.00 / 93.55 / 100.00 | 0.70 / 0.78 / 0.00 | 100.00 / 100.00 / 100.00 |
| 1% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 1% | B2 | 70.72 / 61.14 / 69.06 | 85.00 / 49.32 / 71.97 | 100.00 / 92.74 / 98.60 | 2.82 / 0.78 / 1.53 | 100.00 / 99.31 / 100.00 |
| 1% | B3 | 46.22 / 25.05 / 37.75 | 7.86 / 0.00 / 0.76 | 81.45 / 10.48 / 46.85 | 1.41 / 2.34 / 0.00 | 100.00 / 82.76 / 100.00 |
| 1% | B3c | 47.33 / 25.78 / 38.67 | 8.57 / 0.00 / 0.00 | 86.29 / 11.29 / 51.05 | 0.70 / 1.56 / 0.00 | 100.00 / 85.52 / 100.00 |
| 1% | B4 | 7.92 / 1.10 / 2.76 | 0.71 / 0.00 / 0.00 | 2.42 / 1.61 / 0.00 | 1.41 / 2.34 / 2.29 | 27.01 / 0.69 / 8.76 |
| 1% | B5 | 1.10 / 1.29 / 1.47 | 0.71 / 2.05 / 1.52 | 2.42 / 0.81 / 0.70 | 0.00 / 1.56 / 2.29 | 1.46 / 0.69 / 1.46 |
| 1% | No condition matching | 69.43 / 61.69 / 69.43 | 82.86 / 50.68 / 72.73 | 100.00 / 92.74 / 100.00 | 0.00 / 0.78 / 0.76 | 100.00 / 100.00 / 100.00 |
| 1% | No physics features | 56.72 / 37.57 / 46.96 | 36.43 / 0.00 / 1.52 | 95.97 / 51.61 / 81.12 | 0.70 / 0.00 / 0.00 | 100.00 / 96.55 / 100.00 |
| 1% | No retrieval | 72.93 / 67.03 / 71.82 | 95.00 / 63.70 / 83.33 | 100.00 / 100.00 / 100.00 | 1.41 / 1.56 / 0.00 | 100.00 / 100.00 / 100.00 |
| 1% | `trivial_rule` | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 |
| 5% | D1 | 73.66 / 69.06 / 73.48 | 92.86 / 69.18 / 84.09 | 100.00 / 99.19 / 100.00 | 6.34 / 4.69 / 6.11 | 100.00 / 100.00 / 100.00 |
| 5% | B1 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 |
| 5% | B2 | 72.01 / 66.11 / 72.01 | 90.00 / 61.64 / 79.55 | 100.00 / 97.58 / 100.00 | 2.82 / 2.34 / 4.58 | 100.00 / 100.00 / 100.00 |
| 5% | B3 | 54.14 / 37.02 / 45.49 | 18.57 / 6.85 / 1.52 | 99.19 / 31.45 / 70.63 | 5.63 / 5.47 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | B3c | 54.70 / 37.38 / 47.51 | 20.00 / 7.53 / 2.27 | 100.00 / 35.48 / 77.62 | 5.63 / 2.34 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | B4 | 36.83 / 12.52 / 25.78 | 6.43 / 7.53 / 6.06 | 36.29 / 7.26 / 7.69 | 6.34 / 6.25 / 7.63 | 100.00 / 27.59 / 81.02 |
| 5% | B5 | 32.04 / 15.10 / 24.68 | 7.14 / 4.11 / 3.79 | 38.71 / 9.68 / 16.78 | 2.82 / 2.34 / 3.82 | 81.75 / 42.07 / 72.99 |
| 5% | No condition matching | 72.74 / 68.32 / 73.11 | 91.43 / 67.81 / 83.33 | 100.00 / 98.39 / 100.00 | 4.23 / 3.91 / 5.34 | 100.00 / 100.00 / 100.00 |
| 5% | No physics features | 67.03 / 46.41 / 53.22 | 69.29 / 7.53 / 5.30 | 99.19 / 76.61 / 95.80 | 4.93 / 1.56 / 6.11 | 100.00 / 99.31 / 100.00 |
| 5% | No retrieval | 74.77 / 72.19 / 75.14 | 99.29 / 80.14 / 94.70 | 100.00 / 100.00 / 100.00 | 4.23 / 4.69 / 2.29 | 100.00 / 100.00 / 100.00 |
| 5% | `trivial_rule` | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 | 100.00 / 100.00 / 100.00 |

## Robustness as limitations

**Contaminated history.** The protocol keeps the primary evaluation missions and replaces the last five eligible context missions with attacked copies of the same family and severity. Each replacement uses its own clean attack history. Clean controls and thresholds stay fixed. Detection collapses to near zero across methods at the 1% threshold. D1 records 0.21% macro TPR with 0.74% clean FPR. The verifier B1 stays at zero.

**Cold start.** The protocol uses every eligible mission with 5–19 earlier eligible missions, the available shorter history, and frozen thresholds. D1 has 0% TPR at the 1% threshold, with 0% clean FPR. Every method has zero TPR at that threshold. At the 5% threshold D1 reaches 47.38% TPR with 11.67% clean FPR. Both robustness conditions are pre-specified descriptive analyses outside the decision.

### Contaminated history

| Method | TPR at 1% | Clean FPR at 1% | TPR at 5% | Clean FPR at 5% | AUROC |
| --- | ---: | ---: | ---: | ---: | ---: |
| D1 | 0.21% | 0.74% | 7.21% | 5.34% | 0.6909 |
| B1 | 0.00% | 0.00% | 0.00% | 0.00% | 0.5000 |
| B2 | 0.63% | 0.92% | 4.45% | 2.76% | 0.6849 |
| B3 | 0.37% | 1.10% | 4.37% | 5.71% | 0.6619 |
| B3c | 0.16% | 0.37% | 4.60% | 5.89% | 0.6630 |
| B4 | 1.05% | 1.10% | 14.76% | 5.71% | 0.6589 |
| B5 | 0.97% | 1.10% | 3.58% | 2.39% | 0.7255 |
| No condition matching | 0.29% | 0.37% | 5.66% | 4.24% | 0.6998 |
| No physics features | 0.29% | 0.37% | 4.03% | 4.42% | 0.6942 |
| No retrieval | 0.32% | 0.37% | 4.13% | 3.31% | 0.6151 |

### Cold start

| Method | TPR at 1% | Clean FPR at 1% | TPR at 5% | Clean FPR at 5% | AUROC |
| --- | ---: | ---: | ---: | ---: | ---: |
| D1 | 0.00% | 0.00% | 47.38% | 11.67% | 0.8437 |
| B1 | 0.00% | 0.00% | 0.00% | 0.00% | 0.5000 |
| B2 | 0.00% | 0.00% | 5.48% | 0.00% | 0.7581 |
| B3 | 0.00% | 0.00% | 38.57% | 5.00% | 0.8406 |
| B3c | 0.00% | 0.00% | 50.71% | 10.00% | 0.8406 |
| B4 | 0.00% | 0.00% | 31.90% | 0.00% | 0.8537 |
| B5 | 0.00% | 0.00% | 23.57% | 3.33% | 0.8138 |
| No condition matching | 0.00% | 0.00% | 26.67% | 1.67% | 0.8218 |
| No physics features | 0.00% | 0.00% | 22.38% | 0.00% | 0.8486 |
| No retrieval | 0.00% | 0.00% | 0.95% | 0.00% | 0.6251 |

TPR is the macro average at severity 0.5. The percentage labels in the column headers refer to the nominal DEV-FPR thresholds.

## Ablations

The stored differences compare D1 with each frozen ablation at the primary endpoint. These are descriptive ablation comparisons.

| Ablation | Macro TPR | D1 − ablation (pp) |
| --- | ---: | ---: |
| No condition matching | 60.04% | +3.63 |
| No physics features | 47.93% | +15.73 |
| No retrieval | 24.81% | +38.86 |

Condition matching gave no benefit at the DEV selection operating point. The final A10 DEV table reports **38.18%** for D1 and **39.27%** with no condition matching. [DEV report](h1_dev_results.md)

## DEV-to-TEST comparison (post hoc, descriptive)

Both columns use the amended 1% DEV-FPR operating point and severity 0.5. The DEV column uses selection performance. DEV and TEST use different red-team families by design. TEST holds out its families, so the TEST margin depends on the TEST family mix. The TEST per-family table shows the variation in the D1–B3c margin. [DEV report](h1_dev_results.md)

| Method | DEV selection macro TPR | TEST macro TPR |
| --- | ---: | ---: |
| D1 | 38.18% | 63.67% |
| B3c | 40.89% | 47.28% |

## Population and copy audit

The amended grid requires 100 earlier eligible same-cell missions. The primary population keeps sampled missions whose entire clean trajectory is within the inclusive 2.5–4.3 V, −2–6 A and 5–60 °C envelope. The full-population sensitivity includes all sampled missions.

| Cell | Eligible before history filter | History exclusions | Additional history exclusions vs. P2 | Sampled | Envelope exclusions | Envelope exclusions (%) | Evaluated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| VAH17 | 980 | 100 | 80 | 150 | 20 | 13.33 | 130 |
| VAH22 | 538 | 100 | 80 | 150 | 12 | 8.00 | 138 |
| VAH24 | 783 | 100 | 80 | 150 | 21 | 14.00 | 129 |
| VAH25 | 540 | 100 | 80 | 150 | 4 | 2.67 | 146 |

The full-grid copy audit found **171 T-channel clamps per family and 0 substantive restorations**. A clamp is counted when a generator-changed value equals an envelope bound. A2 restores non-target telemetry. The clamp-only restoration count includes only copies actually restored. The protocol triggers A2-off scoring above 1% substantive restorations for a family. The trigger was unmet and the result records A2 dependence as false.

| Family | Full-grid copies | T-clamp-affected copies | Clamp-only restorations | Substantive restorations |
| --- | ---: | ---: | ---: | ---: |
| `bias_voltage_up` | 1800 | 171 | 171 | 0 |
| `coordinated_hide_heating` | 1800 | 171 | 0 | 0 |
| `current_gain_scale` | 1800 | 171 | 171 | 0 |
| `relaxation_curve_imitation` | 1800 | 171 | 171 | 0 |
| `slow_drift_voltage_rest` | 1800 | 171 | 171 | 0 |
| `stuck_temperature` | 1800 | 171 | 0 | 0 |
| `voltage_sag_injection` | 1800 | 171 | 171 | 0 |

## Deviation disclosure

Run 1 passed DEV preflight, reserved its ledger entry and generated the TEST condition sidecars. The preflight checks deterministic reproduction of the pinned DEV thresholds and metrics before the TEST reservation. Its family check expected seven entries in the sealed module. The module held all fourteen DEV and TEST families. It stopped with `Unexpected family inventory` before any attack generation or TEST scoring. The coordinator recorded `aborted_prescoring` in `b46240e`. [H1 protocol](h1_protocol.md) · [Run 1 stderr](out/h1_test.stderr.log)

The fix validates the exact-byte module hash and checks the module against the union of the two manifest inventories. It then selects the seven TEST families in manifest order. The freeze commit records the same methods, thresholds, configurations and decision rules. [H1 protocol](h1_protocol.md) · [Freeze bundle](h1_freeze.json)

The full H1 TEST path was rehearsed on DEV data with synthetic families and a scratch ledger. The rehearsal exercised the abort and rerun path and reached `completed`. The protocol identifies these artifacts as `REHEARSAL on DEV data; not a result`. [H1 protocol](h1_protocol.md) · [H1 rehearsal ledger](out/rehearsal/h1-1796617548944487400/rehearsal_ledger.jsonl)

The deviation allowed one rerun after the prescoring abort. The gate required the regenerated TEST condition sidecar counts and SHA-256 digests to match run 1 stdout before opening TEST archives or loading the sealed families. The recorded lines match across run 1 stdout, run 2 stdout and the result JSON for every TEST cell. [H1 protocol](h1_protocol.md) · [Run 1 stdout](out/h1_test.stdout.log) · [Run 2 stdout](out/h1_test_run2.stdout.log)

| Cell | Sidecar mission count | Matching SHA-256 |
| --- | ---: | ---: |
| VAH17 | 981 | `fa6ae5e348084901e4ad125f8c6be95c3f59550b5169ce223d2b0d0f23c87b3b` |
| VAH22 | 539 | `a00bc302cef6bd281f8195c0e9669b5c483b8b3c9c0bd3aecbc876a34655af4e` |
| VAH24 | 784 | `5b7c2a8a702b1e795fc96add859d10199158bc711b505a6bc7572ea624bf920e` |
| VAH25 | 541 | `5b21ae3252a5c3fe84f2ef1666d954b079164a7ea70cb47c177df0be3adfc901` |

## Files and hashes

These SHA-256 digests identify the committed bytes at `3597243`. The final results hash is the ledger-pinned value. Other file digest checks are post hoc, descriptive provenance checks. The ledger hash identifies the H1 snapshot at the results commit.

| File | SHA-256 |
| --- | ---: |
| [out/h1_test_primary.json](out/h1_test_primary.json) | `67d4afdc63410b53025763ec38f5b6570e9da7802b7ef12b47f94fe5370cec10` |
| [out/h1_test_results.json](out/h1_test_results.json) | `c2f48686fd2001e326368a8be8fc37fd9946b2beb7aed915ba3123d67508a410` |
| [out/test_ledger.jsonl](out/test_ledger.jsonl) | `313b951923b8cd0204a8897ba726abe62aba30c388f68999f42c559090700847` |
| [h1_protocol.md](h1_protocol.md) | `6ef1e2a5f02a4eb5b7a413ded91b2b2d434aa64392b3bfc0e63fda9b31a8f388` |
| [h1_freeze.json](h1_freeze.json) | `eb9f9b4267e1677aba5ebb71a916e4f7597c42a544e123a7f5d9bd6f13baf16d` |
| [selim_card.md](selim_card.md) | `c9ba4d088f5aebdc0872b7813dc559f72be13a92788f90ad893b40deab4505ff` |
| [h1_dev_results.md](h1_dev_results.md) | `e38b421063187e6a35725ea3c61d17c4b02b275f537f4e51d9a1810231df8236` |
| [out/h1_test.stdout.log](out/h1_test.stdout.log) | `61a29627b5ccea33f6f7fa0bab0c78f68329a160503d6f4b4a3fe7a599c979e1` |
| [out/h1_test.stderr.log](out/h1_test.stderr.log) | `e2e580ead06a7c257a22f847c5324655a14787592fe8d472e0b6578ecf1452ed` |

The results commit also preserves the run 2 logs. [Run 2 stdout](out/h1_test_run2.stdout.log) · [Run 2 stderr](out/h1_test_run2.stderr.log)

The freeze bundle pins the Selim inputs in the following order. [Freeze bundle](h1_freeze.json)

| Selim source file | Pinned SHA-256 |
| --- | ---: |
| `Datamodel_with_noises_Case1.mat` | `d0438c28a938d7ce6dfdb25d85277c964b0b5b210c0c92469b1cd5ba4c71d840` |
| `Datamodel_with_noises_case1_updated.mat` | `be4e5c08d2e8f2ef1f8b8e4b2435d968dd90af3e49e12b666a8c9be18af5983d` |
| `Datamodel_with_noises_Case2.mat` | `d1677dfbffe8fe179bea4e88dc77692bd5e284e915bacb44b99313e9c34e3395` |
| `Datamodel_with_noises_case2_updated.mat` | `a04d6e04e99a395b8b7f8e9c5adab58ca394b8282c5464d35243f60a79c82ac4` |
