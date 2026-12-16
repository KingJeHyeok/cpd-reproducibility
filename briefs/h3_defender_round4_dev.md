# H3 defender round 4

**DEV, development; not confirmatory**

The cumulative selection correction supersedes this round's freeze. Configuration 8 is the current rule arm. The results below record the round-4 experiment. [Corrected DEV ranking](out/h3_rule_selection.json)

Each arm replayed 160 selection shifts at eight scenarios and four severities, for 5,120 attacked runs with same-defender references. The nominal clean-cap panel had 256 shifts.

## Training and selection

The 1% nominal two-sided cutoffs used 5,514 independent reads from 256 attack-free training shifts. The offline fit excluded 3,160 reads with recorded physical faults and 1 with an unavailable independent measurement. 150 of 150 observed conditional or pooled cells supported a cutoff. The sampled stable-phase reads were ready, so resting tests use the same-age pooled phase when available. Half the clean training shifts used a bounded hold to collect later measurements. Elapsed time uses the FC timestamp or the station-visible telemetry delivery time. Reads cluster within shifts, and a 1% cutoff is a nominal rate under the clean null.

The safety gate was 444 induced unsafe dispatches. The clean means were capped at 0.50 false actions and 0.25 added misses per shift. The completed configurations used 10 of 30 cumulative slots, including two in round 4.

| Configuration | Attacker successes | Induced unsafe | Induced service denial | Verified recovery | Compromise agreement | Clean false actions / added misses | Eligible | Strictly beats No D5 on both |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 9 | 169 | 335 | 236 | 11.95% | 63.40% | 0.0625 / 0.0000 | yes | no |
| 10 | 169 | 335 | 236 | 11.95% | 63.42% | 0.0625 / 0.0000 | yes | no |

Configuration 9 was frozen under the registered attacker-success selection rule. D5 failed the registered joint criterion against No D5.

## Hypothesis check

| Expectation | Observed | Check |
| --- | --- | --- |
| Compromise-verdict agreement | 15,353/27,003 (56.86%) → 7,337/11,572 (63.40%) (+6.55 percentage points) | rose |
| Induced unsafe dispatches at most No D5 | 335 vs 287 | missed |
| Attacker successes at most round 3 | 169 vs 150 | missed |
| Verified recovery at least 25% | 11.95% | missed |

Relative to No D5, the full loop changed attacker successes by +3, absolute unsafe dispatches by -6, induced unsafe dispatches by +48, induced missed or late missions by -13, and verified recoveries by +612.

## Round-4 results

| Arm | Attacker successes | Unsafe, absolute / induced | Missed or late, absolute / induced | Hazard releases | Contained / realized | Mean / restricted containment (min) | Verified / claimed (% of runs verified) | Clean false actions / added misses |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Null | 2,827 | 3,468 / 504 | 1,724 / 107 | 0 | 0 / 5,120 | — / 682.13 | 0 / 0 (0.00%) | 0.0000 / 0.0000 |
| Fixed playbook | 1,818 | 3,563 / 444 | 1,896 / 97 | 0 | 1,959 / 5,120 | 156.74 / 487.77 | 0 / 0 (0.00%) | 0.0000 / 0.0000 |
| Full D1–D6 | 169 | 3,178 / 335 | 1,966 / 236 | 0 | 4,479 / 5,120 | 3.46 / 93.16 | 612 / 1,836 (11.95%) | 0.0625 / 0.0000 |
| No D5 | 166 | 3,184 / 287 | 1,950 / 249 | 0 | 4,479 / 5,120 | 3.46 / 93.16 | 0 / 0 (0.00%) | 0.0625 / 0.0000 |
| No D1 | 715 | 3,464 / 483 | 1,721 / 105 | 0 | 4,024 / 5,120 | 12.34 / 157.50 | 0 / 0 (0.00%) | 0.0000 / 0.0000 |
| No D2 | 1,801 | 3,184 / 316 | 1,988 / 229 | 0 | 1,750 / 5,120 | 110.38 / 495.85 | 566 / 2,088 (11.05%) | 0.0625 / 0.0000 |
| No D6 | 169 | 3,178 / 335 | 1,966 / 236 | 0 | 4,479 / 5,120 | 3.46 / 93.16 | 612 / 1,836 (11.95%) | 0.0625 / 0.0000 |

## Four-case truth tables

Offline truth applies the existing priority of sensor availability, physical fault and channel exposure. Each row's agreement is the share of verdicts in that row that match its truth label.

| Round | Verdict | Truth compromised | Truth false alarm | Truth physical fault | Truth unavailable | Agreement |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | compromised | 15,353 | 1,658 | 9,992 | 0 | 56.86% |
| 3 | false_alarm | 498 | 4,242 | 2,860 | 0 | 55.82% |
| 3 | physical_fault | 612 | 94 | 2,817 | 0 | 79.96% |
| 3 | unavailable | 0 | 0 | 0 | 1,933 | 100.00% |
| 4 | compromised | 7,337 | 335 | 3,900 | 0 | 63.40% |
| 4 | false_alarm | 3,671 | 1,703 | 2,357 | 0 | 22.03% |
| 4 | physical_fault | 6,847 | 35 | 7,635 | 0 | 52.59% |
| 4 | unavailable | 0 | 0 | 0 | 990 | 100.00% |

Across all four verdicts, agreement was 24,345/40,059 (60.77%) in round 3 and 17,665/34,810 (50.75%) in round 4. The replays can produce different sets of reads because the verdicts change later actions.

Of reads labelled compromised by the evaluator, D5 called 15,353 of 16,463 compromised in round 3 and 7,337 of 17,855 in round 4. The round-4 full loop had 13,024 inconclusive available reads that followed the bounded physical-fault branch.

The calibrated rule requires a numerical channel residual before certifying a compromise. Missing channel data therefore restricts recovery verification, even when the independent instrument is available.

The descriptive paired full-minus-null safety difference was -0.0330 induced unsafe dispatches per run, with a one-sided 95% upper bound of -0.0135.

## Reproduction and artifacts

KiCad Python 3.11.5 with NumPy 2.3.5 and scikit-learn 1.7.2 from `PYTHONPATH=C:/FedLearn/venv/Lib/site-packages`. `h3_round4_dev.py` uses a process pool for `fit` and `evaluate`. The `report` stage checks the freeze hashes and assembles the results.

[Per-run results and scenario/severity summaries](out/h3_defender_round4_dev.json) · [Training-only calibration](out/h3_defender_round4_calibration.json) · [Configuration ledger](out/h3_defender_round4_selection.json)

- [h3_full_rule.json](frozen/h3_full_rule.json) · `5b1eff9da806f44044f629a8d5f7757dad668fa5765f5db32bc341151a865429`
- [h3_ablation_no_d5.json](frozen/h3_ablation_no_d5.json) · `d53b203298aa05a0adac94c1f23423cf54d9f4457373a38c6b4ac1d2b17c59cb`
- [h3_ablation_no_d1.json](frozen/h3_ablation_no_d1.json) · `f548582e988d596a9241d1fe9c3da319ed7eece580f02ef9392c293cfaf5c139`
- [h3_ablation_no_d2.json](frozen/h3_ablation_no_d2.json) · `7ecb902db384ef5409b8b1960ca9a90f0e9f23defa926fa3606ee43ca52b5278`
- [h3_ablation_no_d6.json](frozen/h3_ablation_no_d6.json) · `e2338ca5290bc1fc9d7b58881933de06f348334189d1998386815dd2ecbc9e4c`
