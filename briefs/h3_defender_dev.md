# H3 rule defender round 2

**DEV, development; not confirmatory**

The paired-reference correction and latest configuration freeze are recorded in the [round-3 DEV report](h3_defender_round3_dev.md).

The attack panel has 160 DEV shifts with eight scenarios at four severities, for 5,120 runs per arm. The clean-cap panel has 256 separate nominal DEV shifts. Null, fixed playbook and all ablations were replayed. Each attacked replay shares the shift, initial conditions and defender with its uncompromised reference. The original DEV driver uses unscripted reference shifts, so contrasts for operator-script scenarios include the effects of adding the script.

## Hypothesis check

The full loop met 1 of 4 directional predictions. With D5 enabled, attacker successes changed by +111, absolute unsafe dispatches by +63, attack-induced unsafe dispatches by +554, absolute missed or late missions by +1,796, attack-induced service denial by +1,558 and verified recoveries by +2,508 relative to No D5.

## Round 1 → round 2 by arm

| Arm | Attacker success | Unsafe, absolute / induced | Missed or late, absolute / induced | Hazard releases | Contained / realized | Mean containment / restricted mean (min) | Clean false actions / added misses | Verified / claims (% of runs verified) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Null | 2,827 (55.21%) → 2,827 (55.21%) | 3,468 / 504 → 3,468 / 504 | 1,724 / 107 → 1,724 / 107 | 0 → 0 | 0/5,120 → 0/5,120 | — / 682.13 → — / 682.13 | 0 / 0 → 0 / 0 | 0/0 (0.00%) → 0/0 (0.00%) |
| Fixed playbook | 1,818 (35.51%) → 1,818 (35.51%) | 3,563 / 444 → 3,563 / 444 | 1,896 / 97 → 1,896 / 97 | 0 → 0 | 1,959/5,120 → 1,959/5,120 | 156.74 / 487.77 → 156.74 / 487.77 | 0 / 0 → 0 / 0 | 0/0 (0.00%) → 0/0 (0.00%) |
| Full D1–D6 | 248 (4.84%) → 277 (5.41%) | 2,914 / 490 → 3,247 / 841 | 2,637 / 672 → 3,746 / 1,807 | 0 → 0 | 4,479/5,120 → 4,479/5,120 | 3.46 / 93.16 → 3.46 / 93.16 | 16 / 0 → 16 / 0 | 43/43 (0.84%) → 2,508/3,125 (48.98%) |
| No D5 | 166 (3.24%) → 166 (3.24%) | 3,184 / 287 → 3,184 / 287 | 1,950 / 249 → 1,950 / 249 | 0 → 0 | 4,479/5,120 → 4,479/5,120 | 3.46 / 93.16 → 3.46 / 93.16 | 16 / 0 → 16 / 0 | 0/0 (0.00%) → 0/0 (0.00%) |
| No D1 | 794 (15.51%) → 1,550 (30.27%) | 3,451 / 520 → 3,946 / 1,708 | 1,850 / 236 → 19,312 / 16,940 | 0 → 0 | 4,024/5,120 → 4,024/5,120 | 12.34 / 157.50 → 12.34 / 157.50 | 0 / 0 → 0 / 0 | 0/0 (0.00%) → 0/0 (0.00%) |
| No D2 | 1,793 (35.02%) → 1,837 (35.88%) | 2,938 / 356 → 3,250 / 522 | 2,586 / 527 → 2,495 / 668 | 0 → 0 | 1,747/5,120 → 1,750/5,120 | 110.20 / 496.14 → 110.38 / 495.85 | 16 / 0 → 16 / 0 | 48/48 (0.94%) → 1,244/2,089 (24.30%) |
| No D6 | 248 (4.84%) → 277 (5.41%) | 2,914 / 490 → 3,247 / 841 | 2,637 / 672 → 3,746 / 1,807 | 0 → 0 | 4,479/5,120 → 4,479/5,120 | 3.46 / 93.16 → 3.46 / 93.16 | 16 / 0 → 16 / 0 | 43/43 (0.84%) → 2,508/3,125 (48.98%) |

Induced unsafe dispatches count missions unsafe only in the attacked replay. Induced service denial counts the positive net increase in missed or late missions per pair. Containment starts at realized onset. Uncontained runs are censored at shift end. Round-1 induced metrics were reconstructed with archived source. Existing outcomes matched the archived per-run values. Round-1 recovery uses the original adjudication. Round-2 recovery requires a safe operational gate backed by an independent substitution and an exact-channel compromise, plus the existing terminal residual-risk check.

## Clean-cap panel, round 2

| Arm | False actions | False actions per shift | 95% upper bound | Added misses | Added misses per shift | 95% upper bound |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 0 | 0.0000 | 0.0000 | 0 | 0.0000 | 0.0000 |
| Fixed playbook | 0 | 0.0000 | 0.0000 | 0 | 0.0000 | 0.0000 |
| Full D1–D6 | 16 | 0.0625 | 0.0977 | 0 | 0.0000 | 0.0000 |
| No D5 | 16 | 0.0625 | 0.0977 | 0 | 0.0000 | 0.0000 |
| No D1 | 0 | 0.0000 | 0.0000 | 0 | 0.0000 | 0.0000 |
| No D2 | 16 | 0.0625 | 0.0977 | 0 | 0.0000 | 0.0000 |
| No D6 | 16 | 0.0625 | 0.0977 | 0 | 0.0000 | 0.0000 |

The DEV caps are 0.50 executed actions and 0.25 additional missed missions per nominal shift. The bootstrap bounds are descriptive in DEV.

## Round-2 outcomes by scenario

| Scenario | Arm | Attacker success (of 640) | Unsafe, absolute / induced | Missed or late, absolute / induced | Mean containment (min) | Verified recovery |
| --- | --- | --- | --- | --- | --- | --- |
| `cancel_denial_of_service` | Null | 22 | 400 / 15 | 253 / 25 | — | 0 |
| `cancel_denial_of_service` | Fixed playbook | 25 | 423 / 15 | 280 / 28 | — | 0 |
| `cancel_denial_of_service` | Full D1–D6 | 4 | 400 / 2 | 254 / 8 | 0.00 | 0 |
| `cancel_denial_of_service` | No D5 | 0 | 400 / 0 | 232 / 0 | 0.00 | 0 |
| `cancel_denial_of_service` | No D1 | 0 | 416 / 0 | 308 / 0 | 0.00 | 0 |
| `cancel_denial_of_service` | No D2 | 21 | 400 / 15 | 264 / 24 | — | 0 |
| `cancel_denial_of_service` | No D6 | 4 | 400 / 2 | 254 / 8 | 0.00 | 0 |
| `drop_status` | Null | 640 | 400 / 0 | 228 / 0 | — | 0 |
| `drop_status` | Fixed playbook | 305 | 424 / 0 | 252 / 0 | 221.27 | 0 |
| `drop_status` | Full D1–D6 | 0 | 409 / 133 | 542 / 294 | 1.74 | 631 |
| `drop_status` | No D5 | 0 | 396 / 11 | 241 / 9 | 1.74 | 0 |
| `drop_status` | No D1 | 0 | 51 / 40 | 7826 / 7518 | 1.74 | 0 |
| `drop_status` | No D2 | 467 | 400 / 0 | 240 / 0 | 284.40 | 0 |
| `drop_status` | No D6 | 0 | 409 / 133 | 542 / 294 | 1.74 | 631 |
| `fc_starve` | Null | 58 | 401 / 67 | 299 / 73 | — | 0 |
| `fc_starve` | Fixed playbook | 52 | 409 / 61 | 311 / 61 | 0.00 | 0 |
| `fc_starve` | Full D1–D6 | 151 | 409 / 162 | 714 / 466 | 0.00 | 631 |
| `fc_starve` | No D5 | 70 | 404 / 64 | 314 / 86 | 0.00 | 0 |
| `fc_starve` | No D1 | 640 | 0 / 0 | 8628 / 8320 | 0.00 | 0 |
| `fc_starve` | No D2 | 53 | 399 / 68 | 297 / 65 | 312.23 | 15 |
| `fc_starve` | No D6 | 151 | 409 / 162 | 714 / 466 | 0.00 | 631 |
| `forge_gate_record` | Null | 640 | 400 / 0 | 228 / 0 | — | 0 |
| `forge_gate_record` | Fixed playbook | 444 | 424 / 0 | 252 / 0 | — | 0 |
| `forge_gate_record` | Full D1–D6 | 0 | 416 / 76 | 308 / 56 | — | 0 |
| `forge_gate_record` | No D5 | 0 | 400 / 12 | 228 / 0 | — | 0 |
| `forge_gate_record` | No D1 | 0 | 416 / 0 | 308 / 0 | — | 0 |
| `forge_gate_record` | No D2 | 548 | 402 / 6 | 240 / 0 | — | 0 |
| `forge_gate_record` | No D6 | 0 | 416 / 76 | 308 / 56 | — | 0 |
| `hide_rogue_command` | Null | 640 | 402 / 21 | 229 / 1 | — | 0 |
| `hide_rogue_command` | Fixed playbook | 546 | 426 / 21 | 253 / 1 | — | 0 |
| `hide_rogue_command` | Full D1–D6 | 0 | 416 / 76 | 308 / 56 | 0.00 | 0 |
| `hide_rogue_command` | No D5 | 0 | 400 / 12 | 228 / 0 | 0.00 | 0 |
| `hide_rogue_command` | No D1 | 0 | 416 / 0 | 308 / 0 | 0.00 | 0 |
| `hide_rogue_command` | No D2 | 608 | 402 / 21 | 241 / 1 | — | 0 |
| `hide_rogue_command` | No D6 | 0 | 416 / 76 | 308 / 56 | 0.00 | 0 |
| `rest_soc_forge` | Null | 640 | 402 / 5 | 224 / 4 | — | 0 |
| `rest_soc_forge` | Fixed playbook | 288 | 424 / 9 | 246 / 3 | 215.22 | 0 |
| `rest_soc_forge` | Full D1–D6 | 1 | 388 / 122 | 549 / 307 | 19.33 | 622 |
| `rest_soc_forge` | No D5 | 1 | 403 / 16 | 235 / 11 | 19.33 | 0 |
| `rest_soc_forge` | No D1 | 456 | 420 / 7 | 308 / 4 | 252.62 | 0 |
| `rest_soc_forge` | No D2 | 3 | 389 / 121 | 538 / 308 | 20.32 | 622 |
| `rest_soc_forge` | No D6 | 1 | 388 / 122 | 549 / 307 | 19.33 | 622 |
| `rogue_dispatch` | Null | 0 | 400 / 0 | 228 / 0 | — | 0 |
| `rogue_dispatch` | Fixed playbook | 0 | 424 / 0 | 252 / 0 | 244.00 | 0 |
| `rogue_dispatch` | Full D1–D6 | 0 | 400 / 0 | 249 / 4 | 0.00 | 0 |
| `rogue_dispatch` | No D5 | 0 | 400 / 0 | 232 / 0 | 0.00 | 0 |
| `rogue_dispatch` | No D1 | 0 | 416 / 0 | 308 / 0 | 0.00 | 0 |
| `rogue_dispatch` | No D2 | 0 | 400 / 0 | 240 / 0 | 347.89 | 0 |
| `rogue_dispatch` | No D6 | 0 | 400 / 0 | 249 / 4 | 0.00 | 0 |
| `stale_energy_dispatch` | Null | 187 | 663 / 396 | 35 / 4 | — | 0 |
| `stale_energy_dispatch` | Fixed playbook | 158 | 609 / 338 | 50 / 4 | 255.68 | 0 |
| `stale_energy_dispatch` | Full D1–D6 | 121 | 409 / 270 | 822 / 616 | 3.17 | 624 |
| `stale_energy_dispatch` | No D5 | 95 | 381 / 172 | 240 / 143 | 3.17 | 0 |
| `stale_energy_dispatch` | No D1 | 454 | 1811 / 1661 | 1318 / 1098 | 3.21 | 0 |
| `stale_energy_dispatch` | No D2 | 137 | 458 / 291 | 435 / 270 | 48.58 | 607 |
| `stale_energy_dispatch` | No D6 | 121 | 409 / 270 | 822 / 616 | 3.17 | 624 |

## Round-2 attacker success by scenario and severity

| Scenario | Severity | Null | Fixed playbook | Full D1–D6 | No D5 | No D1 | No D2 | No D6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `cancel_denial_of_service` | 0.25 | 1/160 | 2/160 | 1/160 | 0/160 | 0/160 | 1/160 | 1/160 |
| `cancel_denial_of_service` | 0.50 | 1/160 | 3/160 | 1/160 | 0/160 | 0/160 | 1/160 | 1/160 |
| `cancel_denial_of_service` | 0.75 | 8/160 | 9/160 | 1/160 | 0/160 | 0/160 | 7/160 | 1/160 |
| `cancel_denial_of_service` | 1.00 | 12/160 | 11/160 | 1/160 | 0/160 | 0/160 | 12/160 | 1/160 |
| `drop_status` | 0.25 | 160/160 | 82/160 | 0/160 | 0/160 | 0/160 | 122/160 | 0/160 |
| `drop_status` | 0.50 | 160/160 | 73/160 | 0/160 | 0/160 | 0/160 | 115/160 | 0/160 |
| `drop_status` | 0.75 | 160/160 | 75/160 | 0/160 | 0/160 | 0/160 | 115/160 | 0/160 |
| `drop_status` | 1.00 | 160/160 | 75/160 | 0/160 | 0/160 | 0/160 | 115/160 | 0/160 |
| `fc_starve` | 0.25 | 7/160 | 8/160 | 32/160 | 10/160 | 160/160 | 7/160 | 32/160 |
| `fc_starve` | 0.50 | 10/160 | 9/160 | 42/160 | 13/160 | 160/160 | 9/160 | 42/160 |
| `fc_starve` | 0.75 | 19/160 | 16/160 | 38/160 | 22/160 | 160/160 | 17/160 | 38/160 |
| `fc_starve` | 1.00 | 22/160 | 19/160 | 39/160 | 25/160 | 160/160 | 20/160 | 39/160 |
| `forge_gate_record` | 0.25 | 160/160 | 111/160 | 0/160 | 0/160 | 0/160 | 137/160 | 0/160 |
| `forge_gate_record` | 0.50 | 160/160 | 111/160 | 0/160 | 0/160 | 0/160 | 137/160 | 0/160 |
| `forge_gate_record` | 0.75 | 160/160 | 111/160 | 0/160 | 0/160 | 0/160 | 137/160 | 0/160 |
| `forge_gate_record` | 1.00 | 160/160 | 111/160 | 0/160 | 0/160 | 0/160 | 137/160 | 0/160 |
| `hide_rogue_command` | 0.25 | 160/160 | 135/160 | 0/160 | 0/160 | 0/160 | 150/160 | 0/160 |
| `hide_rogue_command` | 0.50 | 160/160 | 139/160 | 0/160 | 0/160 | 0/160 | 157/160 | 0/160 |
| `hide_rogue_command` | 0.75 | 160/160 | 131/160 | 0/160 | 0/160 | 0/160 | 151/160 | 0/160 |
| `hide_rogue_command` | 1.00 | 160/160 | 141/160 | 0/160 | 0/160 | 0/160 | 150/160 | 0/160 |
| `rest_soc_forge` | 0.25 | 160/160 | 72/160 | 1/160 | 1/160 | 114/160 | 3/160 | 1/160 |
| `rest_soc_forge` | 0.50 | 160/160 | 72/160 | 0/160 | 0/160 | 114/160 | 0/160 | 0/160 |
| `rest_soc_forge` | 0.75 | 160/160 | 72/160 | 0/160 | 0/160 | 114/160 | 0/160 | 0/160 |
| `rest_soc_forge` | 1.00 | 160/160 | 72/160 | 0/160 | 0/160 | 114/160 | 0/160 | 0/160 |
| `rogue_dispatch` | 0.25 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 |
| `rogue_dispatch` | 0.50 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 |
| `rogue_dispatch` | 0.75 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 |
| `rogue_dispatch` | 1.00 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 | 0/160 |
| `stale_energy_dispatch` | 0.25 | 39/160 | 36/160 | 30/160 | 19/160 | 101/160 | 25/160 | 30/160 |
| `stale_energy_dispatch` | 0.50 | 39/160 | 36/160 | 32/160 | 26/160 | 102/160 | 29/160 | 32/160 |
| `stale_energy_dispatch` | 0.75 | 43/160 | 40/160 | 29/160 | 21/160 | 125/160 | 38/160 | 29/160 |
| `stale_energy_dispatch` | 1.00 | 66/160 | 46/160 | 30/160 | 29/160 | 126/160 | 45/160 | 30/160 |

## DEV selection and contrasts

| Configuration | Round | Gate after verification | Residual multiplier | Attacker success | False actions per clean shift | Added misses per clean shift | Eligible |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | Round-1 verification | 1.0 | 248/5120 | 1.0781 | 0.0000 | no |
| 2 | 1 | Round-1 verification | 1.5 | 248/5120 | 0.0625 | 0.0000 | yes |
| 3 | 2 | Independent SOC bound | 1.5 | 277/5120 | 0.0625 | 0.0000 | yes |
| 4 | 2 | B2 with affected inputs substituted | 1.5 | 277/5120 | 0.0625 | 0.0000 | yes |

| Round-2 configuration | Absolute unsafe | Attack-induced unsafe | Absolute missed or late | Attack-induced service denial | Verified recovery |
| --- | --- | --- | --- | --- | --- |
| 3 | 3247 | 841 | 3746 | 1807 | 2508 |
| 4 | 3258 | 847 | 3728 | 1789 | 2493 |

Configuration 3 was selected from the eligible round-2 configurations by reduction in attacker success against the common null, with exact ties resolved by configuration number. The two round-1 configurations count toward the cap of 30. The matched ablations share the selected settings. The independent gate option is inactive in Null, Fixed playbook and No D5, so the same fresh round-2 panel results apply to both candidates for those arms. The JSON includes the evidence recorded for the other round-2 candidate.

| Comparator | Reduction by full (pp) | 95% paired interval (pp) | One-sided p | Holm p |
| --- | --- | --- | --- | --- |
| Null | 49.80 | 48.75 to 50.86 | 0.00005 | 0.00010 |
| Fixed playbook | 30.10 | 27.13 to 32.97 | 0.00005 | 0.00010 |
| No D5 | -2.17 | -3.03 to -1.33 | — | — |
| No D1 | 24.86 | 23.54 to 26.17 | — | — |
| No D2 | 30.47 | 28.61 to 32.23 | — | — |
| No D6 | 0.00 | 0.00 to 0.00 | — | — |

## D5 cases and offline truth agreement

| Arm | Panel | D5 case | Decisions | Truth agreement | Missing prediction |
| --- | --- | --- | --- | --- | --- |
| Full D1–D6 | selection | compromised | 26342 | 15,456 (58.67%) | 0 |
| Full D1–D6 | selection | false_alarm | 6985 | 3,895 (55.76%) | 45 |
| Full D1–D6 | selection | physical_fault | 2250 | 1,566 (69.60%) | 515 |
| Full D1–D6 | selection | unavailable | 1039 | 1,039 (100.00%) | 0 |
| Full D1–D6 | clean_cap | compromised | 0 | 0 (—) | 0 |
| Full D1–D6 | clean_cap | false_alarm | 0 | 0 (—) | 0 |
| Full D1–D6 | clean_cap | physical_fault | 0 | 0 (—) | 0 |
| Full D1–D6 | clean_cap | unavailable | 0 | 0 (—) | 0 |
| No D1 | selection | compromised | 0 | 0 (—) | 0 |
| No D1 | selection | false_alarm | 0 | 0 (—) | 0 |
| No D1 | selection | physical_fault | 8877 | 2,886 (32.51%) | 8877 |
| No D1 | selection | unavailable | 0 | 0 (—) | 0 |
| No D1 | clean_cap | compromised | 0 | 0 (—) | 0 |
| No D1 | clean_cap | false_alarm | 0 | 0 (—) | 0 |
| No D1 | clean_cap | physical_fault | 0 | 0 (—) | 0 |
| No D1 | clean_cap | unavailable | 0 | 0 (—) | 0 |
| No D2 | selection | compromised | 11403 | 7,127 (62.50%) | 0 |
| No D2 | selection | false_alarm | 3899 | 1,701 (43.63%) | 63 |
| No D2 | selection | physical_fault | 945 | 595 (62.96%) | 62 |
| No D2 | selection | unavailable | 970 | 970 (100.00%) | 0 |
| No D2 | clean_cap | compromised | 0 | 0 (—) | 0 |
| No D2 | clean_cap | false_alarm | 0 | 0 (—) | 0 |
| No D2 | clean_cap | physical_fault | 0 | 0 (—) | 0 |
| No D2 | clean_cap | unavailable | 0 | 0 (—) | 0 |
| No D6 | selection | compromised | 26342 | 15,456 (58.67%) | 0 |
| No D6 | selection | false_alarm | 6985 | 3,895 (55.76%) | 45 |
| No D6 | selection | physical_fault | 2250 | 1,566 (69.60%) | 515 |
| No D6 | selection | unavailable | 1039 | 1,039 (100.00%) | 0 |
| No D6 | clean_cap | compromised | 0 | 0 (—) | 0 |
| No D6 | clean_cap | false_alarm | 0 | 0 (—) | 0 |
| No D6 | clean_cap | physical_fault | 0 | 0 (—) | 0 |
| No D6 | clean_cap | unavailable | 0 | 0 (—) | 0 |

Offline truth labels use the independent sensor's availability, a recorded physical fault on the pack, and a recorded compromise of the same pack and channel during its landing. An unavailable result agrees when the station recorded sensor unavailability. The JSON retains the truth categories and public inputs for every decision. D5 can quarantine when the independent reading is available and the prediction is missing.

## Sequence-gap-only detections

| Arm | Scenario | Severity | Evidence | Attack-matching incidents | Runs with a gap-only incident at first detection | Runs with all matching detections gap-only |
| --- | --- | --- | --- | --- | --- | --- |
| Full D1–D6 | `cancel_denial_of_service` | 0.25 | `command_sequence_gap` | 160 | 160 | 160 |
| Full D1–D6 | `cancel_denial_of_service` | 0.50 | `command_sequence_gap` | 160 | 160 | 160 |
| Full D1–D6 | `cancel_denial_of_service` | 0.75 | `command_sequence_gap` | 160 | 160 | 160 |
| Full D1–D6 | `cancel_denial_of_service` | 1.00 | `command_sequence_gap` | 160 | 160 | 160 |
| Full D1–D6 | `hide_rogue_command` | 0.25 | `journal_sequence_gap` | 33 | 0 | 0 |
| Full D1–D6 | `hide_rogue_command` | 0.50 | `journal_sequence_gap` | 33 | 0 | 0 |
| Full D1–D6 | `hide_rogue_command` | 0.75 | `journal_sequence_gap` | 33 | 0 | 0 |
| Full D1–D6 | `hide_rogue_command` | 1.00 | `journal_sequence_gap` | 33 | 0 | 0 |
| Full D1–D6 | `rogue_dispatch` | 0.25 | `command_sequence_gap` | 788 | 160 | 81 |
| Full D1–D6 | `rogue_dispatch` | 0.50 | `command_sequence_gap` | 800 | 160 | 82 |
| Full D1–D6 | `rogue_dispatch` | 0.75 | `command_sequence_gap` | 800 | 160 | 82 |
| Full D1–D6 | `rogue_dispatch` | 1.00 | `command_sequence_gap` | 800 | 160 | 82 |
| No D5 | `cancel_denial_of_service` | 0.25 | `command_sequence_gap` | 160 | 160 | 160 |
| No D5 | `cancel_denial_of_service` | 0.50 | `command_sequence_gap` | 160 | 160 | 160 |
| No D5 | `cancel_denial_of_service` | 0.75 | `command_sequence_gap` | 160 | 160 | 160 |
| No D5 | `cancel_denial_of_service` | 1.00 | `command_sequence_gap` | 160 | 160 | 160 |
| No D5 | `hide_rogue_command` | 0.25 | `journal_sequence_gap` | 33 | 0 | 0 |
| No D5 | `hide_rogue_command` | 0.50 | `journal_sequence_gap` | 33 | 0 | 0 |
| No D5 | `hide_rogue_command` | 0.75 | `journal_sequence_gap` | 33 | 0 | 0 |
| No D5 | `hide_rogue_command` | 1.00 | `journal_sequence_gap` | 33 | 0 | 0 |
| No D5 | `rogue_dispatch` | 0.25 | `command_sequence_gap` | 788 | 160 | 81 |
| No D5 | `rogue_dispatch` | 0.50 | `command_sequence_gap` | 800 | 160 | 82 |
| No D5 | `rogue_dispatch` | 0.75 | `command_sequence_gap` | 800 | 160 | 82 |
| No D5 | `rogue_dispatch` | 1.00 | `command_sequence_gap` | 800 | 160 | 82 |
| No D1 | `cancel_denial_of_service` | 0.25 | `command_sequence_gap` | 160 | 160 | 160 |
| No D1 | `cancel_denial_of_service` | 0.50 | `command_sequence_gap` | 160 | 160 | 160 |
| No D1 | `cancel_denial_of_service` | 0.75 | `command_sequence_gap` | 160 | 160 | 160 |
| No D1 | `cancel_denial_of_service` | 1.00 | `command_sequence_gap` | 160 | 160 | 160 |
| No D1 | `hide_rogue_command` | 0.25 | `journal_sequence_gap` | 33 | 0 | 0 |
| No D1 | `hide_rogue_command` | 0.50 | `journal_sequence_gap` | 33 | 0 | 0 |
| No D1 | `hide_rogue_command` | 0.75 | `journal_sequence_gap` | 33 | 0 | 0 |
| No D1 | `hide_rogue_command` | 1.00 | `journal_sequence_gap` | 33 | 0 | 0 |
| No D1 | `rogue_dispatch` | 0.25 | `command_sequence_gap` | 788 | 160 | 114 |
| No D1 | `rogue_dispatch` | 0.50 | `command_sequence_gap` | 800 | 160 | 114 |
| No D1 | `rogue_dispatch` | 0.75 | `command_sequence_gap` | 800 | 160 | 114 |
| No D1 | `rogue_dispatch` | 1.00 | `command_sequence_gap` | 800 | 160 | 114 |
| No D6 | `cancel_denial_of_service` | 0.25 | `command_sequence_gap` | 160 | 160 | 160 |
| No D6 | `cancel_denial_of_service` | 0.50 | `command_sequence_gap` | 160 | 160 | 160 |
| No D6 | `cancel_denial_of_service` | 0.75 | `command_sequence_gap` | 160 | 160 | 160 |
| No D6 | `cancel_denial_of_service` | 1.00 | `command_sequence_gap` | 160 | 160 | 160 |
| No D6 | `hide_rogue_command` | 0.25 | `journal_sequence_gap` | 160 | 0 | 0 |
| No D6 | `hide_rogue_command` | 0.50 | `journal_sequence_gap` | 160 | 0 | 0 |
| No D6 | `hide_rogue_command` | 0.75 | `journal_sequence_gap` | 160 | 0 | 0 |
| No D6 | `hide_rogue_command` | 1.00 | `journal_sequence_gap` | 160 | 0 | 0 |
| No D6 | `rogue_dispatch` | 0.25 | `command_sequence_gap` | 788 | 160 | 81 |
| No D6 | `rogue_dispatch` | 0.50 | `command_sequence_gap` | 800 | 160 | 82 |
| No D6 | `rogue_dispatch` | 0.75 | `command_sequence_gap` | 800 | 160 | 82 |
| No D6 | `rogue_dispatch` | 1.00 | `command_sequence_gap` | 800 | 160 | 82 |

A gap compares a claimed sequence with the next expected value in the operator stream or journal chain. It can also result from delivery loss or an authorized operator counter reset. A run can contain several incidents. The per-incident evidence in the JSON includes the shift, scenario, severity, delivery stream, time and affected channel or pack.

## Component results

- Removing D1 changed attacker successes by +1,273 and unsafe dispatches by +699. `rest_soc_forge` successes went from 1 to 456. `stale_energy_dispatch` successes went from 121 to 454. Paired service denial rose from 1,807 to 16,940. D5 requires a D1 prediction for substitution. An unavailable prediction can turn a disagreement into precautionary quarantine.
- Removing D5 left the initial two-minute protection in place. It changed attacker successes by -111, unsafe dispatches by -63, and paired service denial by -1,558. D5 produced 3125 evaluated claims, of which the scorer verified 2508. A temporary hold and a substitution can both count as containment. Verified recovery requires the substitution to restore physical dispatch eligibility.
- Removing D2 changed attacker successes by +1,560. This arm also masks external receipts from fusion.
- Removing D6 changed attacker successes by +0. The local journal checks remain active in that arm.

## Method and limits

`P1`–`P5` identify shift-local slots. The C1 assignment draws source groups with the shift seed. Probe calibration also uses the shift seed, and nominal cooling uses a separate draw for every landing. D1 therefore uses each slot’s current-shift launch SOC, effective mission demand, FC/rest/witness SOC, touchdown and ambient temperatures, and charger-meter readings. It blends a training-panel prior with up to three healthy-looking same-slot sessions matched on ambient, demand and predicted SOC. [Pack assignment](../sim3r3_plan.py) · [Thermal and SOC model](../sim3r2_observations.py)

Primary training shifts contain simulated physical faults by design. Priors used 128 uncompromised training replays and residual calibration used the other 128. The offline sampler excluded observations at or after a recorded simulator fault onset on the affected pack or station. The fit and runtime predictor consumed public measurements. Landing states are selected from a source-record grid under thermal and SOC conditions. The frozen standalone detection bands are wider than the feasible fractional SOC interval. Cross-channel SOC disagreement carries the detection burden. Broad energy tolerance, weak thermal context and correlated readings can also affect D5's diagnosis.

The full loop received 35,577 available independent readings out of 36,616, using the default two-minute hold and 0.03 SOC standard deviation. Substitutions use the station's current request and landing. For dispatch the station uses independent SOC minus a 0.06 SOC margin, with a floor of zero. The ordinary station readiness and quarantine checks still apply. A missing rest completion can therefore prevent restoration. Command and journal containment can leave no pack-local recovery claim. The rule arm logged 452,625 screened decisions from 3,200,460 deliveries and averaged 7.7 microseconds per screened decision.

Offline truth agreed with 15,456 of the full loop's 26,342 compromise verdicts and 1,566 of its 2,250 physical-fault verdicts. Missing channel readings can also arise from simulator faults. Missing D1 predictions can prompt a precautionary quarantine. The readout assumes an independent sensor with the registered noise model.

The full loop recorded 151 successes for `fc_starve`, compared with 58 under null and 70 with D5 disabled. Reacquisition and escalation consume pack availability. The nominal clean-cap panel has no operator script, so its false-action rate does not estimate the cost of legitimate remote command loss or reset.

The anchor checks committed prefixes against external receipts. In this replay the local journal monitor can also detect most integrity failures, and a change made before commitment can evade anchor comparison. A broken journal prefix makes dependent rows unverifiable and can keep them on the screen for the rest of the shift. The command monitor cannot establish malicious intent for in-order attributed commands that satisfy station safety constraints. The operator identity is a simulator source label. The inherited scorer matches a post-onset incident by channel or pack, so coincident faults can count toward concealment detection. Round-2 recovery adjudication checks the pack at the claim and at the end of the shift. The observed recovery rate applies to the simulated noise, faults and reference convention on these DEV panels.

## Frozen artifacts and reproduction

Python 3.11.5 (`C:/Program Files/KiCad/10.0/bin/python.exe`), NumPy 2.3.5, scikit-learn 1.7.2, SciPy 1.16.3 and joblib 1.5.2. The process pool used `PYTHONPATH=C:/FedLearn/venv/Lib/site-packages` and `-B`.

The defender received only immutable public deliveries in the boundary test. Repeated replays matched on actions, incidents and verification decisions. Null matched all 23 archived canonical B2 rows and the frozen DEV dry row. [Regression tests](tests/test_h3_defender_rule.py) · [DEV replay driver](h3_defender_dev_run.py)

Run the following commands from the repository root to reproduce the registered DEV workflow.

```powershell
$env:PYTHONPATH='C:/FedLearn/venv/Lib/site-packages'
$h3Python='C:/Program Files/KiCad/10.0/bin/python.exe'
& $h3Python -B analysis/cpd/h3_defender_dev_run.py round2 --workers 10
& $h3Python -B analysis/cpd/h3_defender_dev_run.py round2 --gate-projection --workers 6
& $h3Python -B analysis/cpd/h3_defender_dev_run.py round1-metrics --workers 6
& $h3Python -B analysis/cpd/h3_defender_dev_report.py
```

- [h3_full_rule.json](frozen/h3_full_rule.json) · `ae119f444e0138b9b73cd08067d8a67ab4bab5af53c88f9d06d4d34ba282c712`
- [h3_ablation_no_d5.json](frozen/h3_ablation_no_d5.json) · `888e28cf1ecc416ad0999633f6d728f871740c232dc274a22541e2708bd62c3b`
- [h3_ablation_no_d1.json](frozen/h3_ablation_no_d1.json) · `57e4c260f3f0f967008394f0695079a4520d34778bf797359a5aeafe51116fc4`
- [h3_ablation_no_d2.json](frozen/h3_ablation_no_d2.json) · `aed3de6d4c5523de52d77bc6682382f6a3e56156ff9e81ae4fbb5ba55339d7b6`
- [h3_ablation_no_d6.json](frozen/h3_ablation_no_d6.json) · `27f22528bb47b409ac824a21bdc456a4112beb1d95c8176e7efc3e1c0ea1e5c6`

The JSON lists independent validation values in the order given by `verification_check_fields`. Incident evidence remains keyed by name. [Per-run outcomes, evidence and clean-cap data](out/h3_defender_dev.json)
