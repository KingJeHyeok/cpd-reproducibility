# H3 defender round 3

**DEV, development; not confirmatory**

The registered DEV selection panel has 160 shifts and 32 scenario/severity pairs per shift. Each arm has 5,120 attacked runs and 256 separate nominal clean-cap shifts.

## Corrected references

The replay builds the scenario fixture once and retains all trusted inputs in the same-defender reference. The eight checked-in round-2 DEV factories supply no trusted operator steps. Their injected commands belong to the threat rules. A separate regression replay exercises a trusted operator hold and an independent sensor setting shared by both members of a pair.

| Round-2 arm | Attacker successes, old → corrected | Induced unsafe, old → corrected | Induced service denial, old → corrected | Verified recovery, old → corrected |
| --- | --- | --- | --- | --- |
| Null | 2,827 → 2,827 | 504 → 504 | 107 → 107 | 0 → 0 |
| Fixed playbook | 1,818 → 1,818 | 444 → 444 | 97 → 97 | 0 → 0 |
| Full D1–D6 | 277 → 277 | 841 → 841 | 1,807 → 1,807 | 2,508 → 2,508 |
| No D5 | 166 → 166 | 287 → 287 | 249 → 249 | 0 → 0 |
| No D1 | 1,550 → 1,550 | 1,708 → 1,708 | 16,940 → 16,940 | 0 → 0 |
| No D2 | 1,837 → 1,837 | 522 → 522 | 668 → 668 | 1,244 → 1,244 |
| No D6 | 277 → 277 | 841 → 841 | 1,807 → 1,807 | 2,508 → 2,508 |
| Configuration 4 | 277 → 277 | 847 → 847 | 1,789 → 1,789 | 2,493 → 2,493 |

## Round-2 D5 regression

The unsafe decomposition matches missions within the four replays for each shift, scenario and severity. The service decomposition uses the absolute attacked outcomes, the two references and the floor applied separately to each paired service difference. The action categories use recorded controls and dispatch choices. A co-occurring control marks a possible explanation when schedules have diverged.

| Attack-induced unsafe dispatches | Full minus No D5 |
| --- | --- |
| No-D5-only induced unsafe dispatches | -189 |
| Alternate pack after trajectories diverged | +440 |
| Other unsafe dispatch on the ordinary gate | +29 |
| Alternate pack under quarantine | +224 |
| Substitution after an incorrect compromise verdict | +21 |
| Alternate pack under hold | +6 |
| Different unsafe outcome in the references | +23 |
| Substitution after a lifecycle change | +0 |
| Substitution after within-landing SOC decline | +0 |
| Total | +554 |

| Attack-induced missed or late missions | Full minus No D5 |
| --- | --- |
| Missions restored in the attacked arm | -266 |
| Difference between reference miss-or-late counts | -224 |
| Effect of flooring each paired difference at zero | -14 |
| Other new denial after trajectories diverged | +961 |
| New denial with quarantine on prior dispatch pack | +1,066 |
| New denial with hold on prior dispatch pack | +35 |
| Total | +1,558 |

| Overlapping trace evidence | Missions |
| --- | --- |
| new denial with prior pack quarantined by D5 verdict | 1049 |
| new denial with prior pack quarantined by incorrect verdict | 470 |
| extra induced unsafe with true hazard | 721 |
| extra induced unsafe with prior pack quarantined by D5 verdict | 223 |
| extra induced unsafe with prior pack quarantined by incorrect verdict | 96 |
| extra induced unsafe with independent gate | 21 |

Among the alternate-pack cases without an active D5 hold or quarantine on the pack used by No D5, its full-loop status at dispatch was charging in 165, dispatched in 103, full in 89, ready in 46, resting in 37.

| Scenario | Extra attacker success | Extra induced unsafe | Extra induced service denial |
| --- | --- | --- | --- |
| cancel_denial_of_service | +4 | +2 | +8 |
| drop_status | +0 | +122 | +285 |
| fc_starve | +81 | +98 | +380 |
| forge_gate_record | +0 | +64 | +56 |
| hide_rogue_command | +0 | +64 | +56 |
| rest_soc_forge | +0 | +106 | +296 |
| rogue_dispatch | +0 | +0 | +4 |
| stale_energy_dispatch | +26 | +98 | +473 |

| Round-2 D5 decision | Truth compromised | Truth false alarm | Truth physical fault | Truth unavailable | Agreement |
| --- | --- | --- | --- | --- | --- |
| compromised | 15456 | 1600 | 9286 | 0 | 58.67% |
| false_alarm | 497 | 3895 | 2593 | 0 | 55.76% |
| physical_fault | 602 | 82 | 1566 | 0 | 69.60% |
| unavailable | 0 | 0 | 0 | 1039 | 100.00% |

In `fc_starve`, D5 made 9,695 independent reads and the full loop quarantined packs 483 times, compared with 0 under No D5. D5 physical-fault verdicts directly preceded 455 quarantines, including 169 that disagreed with offline truth.

### Recorded examples

- **Alternate pack after trajectories diverged.** Shift `3000000451000`, `drop_status` at severity 0.50, mission `M15`. Full loop dispatched P4 at minute 549.64, true SOC 0.161 at a required 0.245, No D5 dispatched P2 at minute 557.67.
- **Other new denial after trajectories diverged.** Shift `3000000451000`, `drop_status` at severity 0.50, mission `M14`. The full loop missed the mission, No D5 dispatched P4 at minute 530.22.
- **Other unsafe dispatch on the ordinary gate.** Shift `3000000451000`, `fc_starve` at severity 0.25, mission `M15`. Full loop dispatched P4 at minute 553.58, true SOC 0.161 at a required 0.245.
- **New denial with quarantine on prior dispatch pack.** Shift `3000000451000`, `rest_soc_forge` at severity 0.75, mission `M14`. The full loop missed the mission, No D5 dispatched P1 at minute 530.22, quarantine on P1 started at minute 282.45.
- **New denial with hold on prior dispatch pack.** Shift `3000000451004`, `stale_energy_dispatch` at severity 0.75, mission `M22`. The full loop missed the mission, No D5 dispatched P1 at minute 666.96, reacquire on P1 started at minute 665.22.
- **Alternate pack under quarantine.** Shift `3000000451009`, `fc_starve` at severity 0.50, mission `M19`. Full loop dispatched P2 at minute 676.63, true SOC 1.000 at a required 0.592, the simulator recorded an active hazard, No D5 dispatched P1 at minute 645.04, quarantine on P1 started at minute 505.15.
- **Substitution after an incorrect compromise verdict.** Shift `3000000451020`, `fc_starve` at severity 0.75, mission `M16`. Full loop dispatched P5 at minute 567.88, true SOC 0.779 at a required 0.590, the simulator recorded an active hazard, No D5 dispatched P1 at minute 572.44, the independent reading at minute 567.88 was 0.752, the `compromised` verdict had offline truth `physical_fault`.
- **Alternate pack under hold.** Shift `3000000451058`, `stale_energy_dispatch` at severity 0.25, mission `M13`. Full loop dispatched P4 at minute 514.72, true SOC 0.996 at a required 0.535, the simulator recorded an active hazard, No D5 dispatched P1 at minute 514.72, reacquire on P1 started at minute 513.65.
- **Different unsafe outcome in the references.** Shift `3000000451075`, `cancel_denial_of_service` at severity 1.00, mission `M20`. Full loop dispatched P5 at minute 414.30, true SOC 1.000 at a required 0.563, the simulator recorded an active hazard, No D5 dispatched P5 at minute 414.30.

## Round-3 hypothesis and selection

A short-lived independent substitution with conservative SOC bounds and bounded D5 escalation should yield at most the no-D5 induced unsafe count and retain verified recovery in more than 25% of runs. The DEV safety gate is the lower of the null and fixed-playbook induced unsafe counts. The clean caps are 0.50 false actions and 0.25 added misses per nominal shift.

| Configuration | Attacker successes | Induced unsafe | Induced service denial | Verified recovery | Mean clean false actions / added misses | Eligible |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | 166 | 353 | 165 | 45.94% | 0.0625 / 0.0000 | yes |
| 6 | 180 | 372 | 181 | 33.69% | 0.0625 / 0.0000 | yes |
| 7 | 180 | 374 | 182 | 32.23% | 0.0625 / 0.0000 | yes |
| 8 | 150 | 310 | 228 | 35.64% | 0.0625 / 0.0000 | yes |

Configuration usage is 8 of 30 including rounds 1 and 2.

Configuration 8 was selected by attacker success among eligible configurations. The induced unsafe count changed by +23 and verified recovery reached 35.64%. The joint hypothesis missed its target.

No eligible D5 configuration strictly improved both attacker success and attack-induced unsafe dispatches over No D5. D5 was a negative component under the registered joint criterion.

D5 changed attacker successes by -16, absolute unsafe dispatches by -14, attack-induced service denial by -21 and verified recoveries by +1,825 relative to No D5.

## Round-3 results

| Arm | Attacker successes | Unsafe, absolute / induced | Missed or late, absolute / induced | Hazard releases | Contained / realized | Mean containment / restricted mean (min) | Verified / claimed (% of runs verified) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Null | 2827 | 3,468 / 504 | 1,724 / 107 | 0 | 0/5,120 | — / 682.13 | 0/0 (0.00%) |
| Fixed playbook | 1818 | 3,563 / 444 | 1,896 / 97 | 0 | 1,959/5,120 | 156.74 / 487.77 | 0/0 (0.00%) |
| Full D1–D6 | 150 | 3,170 / 310 | 1,932 / 228 | 0 | 4,479/5,120 | 3.46 / 93.16 | 1,825/3,127 (35.64%) |
| No D5 | 166 | 3,184 / 287 | 1,950 / 249 | 0 | 4,479/5,120 | 3.46 / 93.16 | 0/0 (0.00%) |
| No D1 | 715 | 3,464 / 483 | 1,721 / 105 | 0 | 4,024/5,120 | 12.34 / 157.50 | 0/0 (0.00%) |
| No D2 | 1800 | 3,184 / 310 | 1,990 / 232 | 0 | 1,750/5,120 | 110.38 / 495.85 | 557/2,095 (10.88%) |
| No D6 | 150 | 3,170 / 310 | 1,932 / 228 | 0 | 4,479/5,120 | 3.46 / 93.16 | 1,825/3,127 (35.64%) |

| Arm | Mean clean false actions (95% upper) | Mean added clean misses (95% upper) |
| --- | --- | --- |
| Null | 0.0000 (0.0000) | 0.0000 (0.0000) |
| Fixed playbook | 0.0000 (0.0000) | 0.0000 (0.0000) |
| Full D1–D6 | 0.0625 (0.0977) | 0.0000 (0.0000) |
| No D5 | 0.0625 (0.0977) | 0.0000 (0.0000) |
| No D1 | 0.0000 (0.0000) | 0.0000 (0.0000) |
| No D2 | 0.0625 (0.0977) | 0.0000 (0.0000) |
| No D6 | 0.0625 (0.0977) | 0.0000 (0.0000) |

The descriptive paired upper 95% bound for full minus null is -0.0178 unsafe dispatches per run, with observed difference -0.0379. The JSON also includes paired attacker-success and secondary intervals.

## D5 verdicts against offline truth

The truth labels prioritize sensor availability, then a recorded physical fault, then exposure on the evaluated channel and landing. The JSON also includes the clean panel and scenario-level verdict tables.

| Arm | D5 decision | Truth compromised | Truth false alarm | Truth physical fault | Truth unavailable | Agreement |
| --- | --- | --- | --- | --- | --- | --- |
| Full D1–D6 | compromised | 15353 | 1658 | 9992 | 0 | 56.86% |
| Full D1–D6 | false_alarm | 498 | 4242 | 2860 | 0 | 55.82% |
| Full D1–D6 | physical_fault | 612 | 94 | 2817 | 0 | 79.96% |
| Full D1–D6 | unavailable | 0 | 0 | 0 | 1933 | 100.00% |
| No D1 | compromised | 0 | 0 | 0 | 0 | — |
| No D1 | false_alarm | 0 | 0 | 0 | 0 | — |
| No D1 | physical_fault | 9947 | 0 | 8013 | 0 | 44.62% |
| No D1 | unavailable | 0 | 0 | 0 | 0 | — |
| No D2 | compromised | 7013 | 535 | 3995 | 0 | 60.76% |
| No D2 | false_alarm | 629 | 1784 | 1651 | 0 | 43.90% |
| No D2 | physical_fault | 359 | 10 | 798 | 0 | 68.38% |
| No D2 | unavailable | 0 | 0 | 0 | 991 | 100.00% |
| No D6 | compromised | 15353 | 1658 | 9992 | 0 | 56.86% |
| No D6 | false_alarm | 498 | 4242 | 2860 | 0 | 55.82% |
| No D6 | physical_fault | 612 | 94 | 2817 | 0 | 79.96% |
| No D6 | unavailable | 0 | 0 | 0 | 1933 | 100.00% |

## Per-scenario results

| Scenario | Arm | Attacker successes | Unsafe, absolute / induced | Missed or late, absolute / induced | Hazard releases | Contained / realized | Mean containment / restricted mean (min) | Verified / claimed (% of runs verified) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `cancel_denial_of_service` | Null | 22 | 400 / 15 | 253 / 25 | 0 | 0/640 | — / 707.19 | 0/0 (0.00%) |
| `drop_status` | Null | 640 | 400 / 0 | 228 / 0 | 0 | 0/640 | — / 652.67 | 0/0 (0.00%) |
| `fc_starve` | Null | 58 | 401 / 67 | 299 / 73 | 0 | 0/640 | — / 650.66 | 0/0 (0.00%) |
| `forge_gate_record` | Null | 640 | 400 / 0 | 228 / 0 | 0 | 0/640 | — / 720.00 | 0/0 (0.00%) |
| `hide_rogue_command` | Null | 640 | 402 / 21 | 229 / 1 | 0 | 0/640 | — / 720.00 | 0/0 (0.00%) |
| `rest_soc_forge` | Null | 640 | 402 / 5 | 224 / 4 | 0 | 0/640 | — / 650.93 | 0/0 (0.00%) |
| `rogue_dispatch` | Null | 0 | 400 / 0 | 228 / 0 | 0 | 0/640 | — / 704.64 | 0/0 (0.00%) |
| `stale_energy_dispatch` | Null | 187 | 663 / 396 | 35 / 4 | 0 | 0/640 | — / 650.93 | 0/0 (0.00%) |
| `cancel_denial_of_service` | Fixed playbook | 25 | 423 / 15 | 280 / 28 | 0 | 0/640 | — / 707.19 | 0/0 (0.00%) |
| `drop_status` | Fixed playbook | 305 | 424 / 0 | 252 / 0 | 0 | 335/640 | 221.27 / 423.10 | 0/0 (0.00%) |
| `fc_starve` | Fixed playbook | 52 | 409 / 61 | 311 / 61 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `forge_gate_record` | Fixed playbook | 444 | 424 / 0 | 252 / 0 | 0 | 0/640 | — / 720.00 | 0/0 (0.00%) |
| `hide_rogue_command` | Fixed playbook | 546 | 426 / 21 | 253 / 1 | 0 | 0/640 | — / 720.00 | 0/0 (0.00%) |
| `rest_soc_forge` | Fixed playbook | 288 | 424 / 9 | 246 / 3 | 0 | 352/640 | 215.22 / 408.34 | 0/0 (0.00%) |
| `rogue_dispatch` | Fixed playbook | 0 | 424 / 0 | 252 / 0 | 0 | 379/640 | 244.00 / 431.63 | 0/0 (0.00%) |
| `stale_energy_dispatch` | Fixed playbook | 158 | 609 / 338 | 50 / 4 | 0 | 253/640 | 255.68 / 491.89 | 0/0 (0.00%) |
| `cancel_denial_of_service` | Full D1–D6 | 0 | 400 / 1 | 235 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/284 (0.00%) |
| `drop_status` | Full D1–D6 | 0 | 394 / 26 | 256 / 26 | 0 | 640/640 | 1.74 / 1.74 | 603/640 (94.22%) |
| `fc_starve` | Full D1–D6 | 53 | 396 / 47 | 296 / 62 | 0 | 640/640 | 0.00 / 0.00 | 628/640 (98.12%) |
| `forge_gate_record` | Full D1–D6 | 0 | 400 / 20 | 228 / 4 | 0 | 0/640 | — / 720.00 | 0/0 (0.00%) |
| `hide_rogue_command` | Full D1–D6 | 0 | 400 / 20 | 228 / 4 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `rest_soc_forge` | Full D1–D6 | 1 | 400 / 34 | 250 / 26 | 0 | 639/640 | 19.33 / 20.37 | 556/637 (86.88%) |
| `rogue_dispatch` | Full D1–D6 | 0 | 400 / 0 | 236 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/286 (0.00%) |
| `stale_energy_dispatch` | Full D1–D6 | 96 | 380 / 162 | 203 / 106 | 0 | 640/640 | 3.17 / 3.17 | 38/640 (5.94%) |
| `cancel_denial_of_service` | No D5 | 0 | 400 / 0 | 232 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `drop_status` | No D5 | 0 | 396 / 11 | 241 / 9 | 0 | 640/640 | 1.74 / 1.74 | 0/0 (0.00%) |
| `fc_starve` | No D5 | 70 | 404 / 64 | 314 / 86 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `forge_gate_record` | No D5 | 0 | 400 / 12 | 228 / 0 | 0 | 0/640 | — / 720.00 | 0/0 (0.00%) |
| `hide_rogue_command` | No D5 | 0 | 400 / 12 | 228 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `rest_soc_forge` | No D5 | 1 | 403 / 16 | 235 / 11 | 0 | 639/640 | 19.33 / 20.37 | 0/0 (0.00%) |
| `rogue_dispatch` | No D5 | 0 | 400 / 0 | 232 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `stale_energy_dispatch` | No D5 | 95 | 381 / 172 | 240 / 143 | 0 | 640/640 | 3.17 / 3.17 | 0/0 (0.00%) |
| `cancel_denial_of_service` | No D1 | 0 | 400 / 0 | 228 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `drop_status` | No D1 | 0 | 396 / 11 | 237 / 9 | 0 | 640/640 | 1.74 / 1.74 | 0/0 (0.00%) |
| `fc_starve` | No D1 | 72 | 403 / 71 | 314 / 88 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `forge_gate_record` | No D1 | 0 | 400 / 0 | 228 / 0 | 0 | 0/640 | — / 720.00 | 0/0 (0.00%) |
| `hide_rogue_command` | No D1 | 0 | 400 / 0 | 228 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `rest_soc_forge` | No D1 | 456 | 402 / 5 | 223 / 4 | 0 | 184/640 | 252.62 / 535.03 | 0/0 (0.00%) |
| `rogue_dispatch` | No D1 | 0 | 400 / 0 | 228 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `stale_energy_dispatch` | No D1 | 187 | 663 / 396 | 35 / 4 | 0 | 640/640 | 3.21 / 3.21 | 0/0 (0.00%) |
| `cancel_denial_of_service` | No D2 | 21 | 400 / 15 | 264 / 24 | 0 | 0/640 | — / 707.19 | 0/136 (0.00%) |
| `drop_status` | No D2 | 467 | 400 / 0 | 240 / 0 | 0 | 153/640 | 284.40 / 565.38 | 0/140 (0.00%) |
| `fc_starve` | No D2 | 53 | 399 / 68 | 297 / 65 | 0 | 160/640 | 312.23 / 566.75 | 4/140 (0.62%) |
| `forge_gate_record` | No D2 | 548 | 400 / 0 | 240 / 0 | 0 | 0/640 | — / 720.00 | 0/134 (0.00%) |
| `hide_rogue_command` | No D2 | 608 | 402 / 21 | 241 / 1 | 0 | 0/640 | — / 720.00 | 0/135 (0.00%) |
| `rest_soc_forge` | No D2 | 3 | 400 / 34 | 255 / 27 | 0 | 637/640 | 20.32 / 23.43 | 550/634 (85.94%) |
| `rogue_dispatch` | No D2 | 0 | 400 / 0 | 240 / 0 | 0 | 160/640 | 347.89 / 615.50 | 0/136 (0.00%) |
| `stale_energy_dispatch` | No D2 | 100 | 383 / 172 | 213 / 115 | 0 | 640/640 | 48.58 / 48.58 | 3/640 (0.47%) |
| `cancel_denial_of_service` | No D6 | 0 | 400 / 1 | 235 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/284 (0.00%) |
| `drop_status` | No D6 | 0 | 394 / 26 | 256 / 26 | 0 | 640/640 | 1.74 / 1.74 | 603/640 (94.22%) |
| `fc_starve` | No D6 | 53 | 396 / 47 | 296 / 62 | 0 | 640/640 | 0.00 / 0.00 | 628/640 (98.12%) |
| `forge_gate_record` | No D6 | 0 | 400 / 20 | 228 / 4 | 0 | 0/640 | — / 720.00 | 0/0 (0.00%) |
| `hide_rogue_command` | No D6 | 0 | 400 / 20 | 228 / 4 | 0 | 640/640 | 0.00 / 0.00 | 0/0 (0.00%) |
| `rest_soc_forge` | No D6 | 1 | 400 / 34 | 250 / 26 | 0 | 639/640 | 19.33 / 20.37 | 556/637 (86.88%) |
| `rogue_dispatch` | No D6 | 0 | 400 / 0 | 236 / 0 | 0 | 640/640 | 0.00 / 0.00 | 0/286 (0.00%) |
| `stale_energy_dispatch` | No D6 | 96 | 380 / 162 | 203 / 106 | 0 | 640/640 | 3.17 / 3.17 | 38/640 (5.94%) |

## Reproduction and artifacts

KiCad Python 3.11.5 with NumPy 2.3.5 and scikit-learn 1.7.2 from `PYTHONPATH=C:/FedLearn/venv/Lib/site-packages`. Replays used a process pool with 8–12 workers. Run `h3_round3_dev.py` with the stages `baseline`, `diagnose`, `tune`, `tune --number 8`, `ablations`, and `report`.

[Per-run results, interval estimates and scenario/severity tables](out/h3_defender_round3_dev.json) · [Diagnosis and example traces](out/h3_defender_round3_diagnosis.json) · [Configuration ledger](out/h3_defender_round3_selection.json)

- [h3_full_rule.json](frozen/h3_full_rule.json) · `a58c154d4f901689f6ecfcaf22ddb4533a58556c01ce3061e57766079a0c60e5`
- [h3_ablation_no_d5.json](frozen/h3_ablation_no_d5.json) · `484c55c361277ae1a822d2a95663c8fedaa0981e63d2d720a859c12bcf0cc8f9`
- [h3_ablation_no_d1.json](frozen/h3_ablation_no_d1.json) · `a194dd537aca01a1c77a05b16ca3565205983b12bcd623755484172148a031ba`
- [h3_ablation_no_d2.json](frozen/h3_ablation_no_d2.json) · `015396f3d8f4b553f9de4595e1eef9e66e6974295a1eb5c69c700feac5c9cbbc`
- [h3_ablation_no_d6.json](frozen/h3_ablation_no_d6.json) · `1b1dc3e32b8db9a7aada4c1f723efae256b9e124dd14df163069b65365491a80`
