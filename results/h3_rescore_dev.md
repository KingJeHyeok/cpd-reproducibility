# H3 corrected DEV scoring

**DEV, development; not confirmatory.**

**Rule configuration 8 retained. Primary D3: Rule 8.**

Each arm used 160 registered selection shifts with all 32 scenario/severity pairs (5,120 runs) and 256 separate nominal clean-cap shifts. The archived score rows and audit summaries lack the full attack and reference incident logs. The arms were replayed from their recorded parameters against matching no-attack references, retaining all non-threat fixture inputs. Rule configurations 1 and 2 and the round-1 ablations used hash-verified round-1 source with the corrected evaluator. LLM P1 and P2 used the frozen decision tables and their recorded modeled latencies. Later replays cached identical fault-free observation windows within each shift. Four complete attack shifts and three nominal clean shifts matched the uncached rule 8 scores.

The rule 8 verification reproduced the archived lenient attacker success and detection flags, realized onsets and attack-induced unsafe counts on all 5,120 runs, plus both cost counts on each of the 256 clean shifts. The baseline and full-loop selection aggregates also reproduced archived lenient successes and safety counts. The candidate clean costs and the compiled LLM screened-call counts reproduced their archives. All historical ablations reproduced their archived lenient success, detection and safety totals. The lenient success flag uses `detected_lenient` for the hidden-traces goal and the same physical outcomes for every other goal. Strict detection applies the paired-reference exclusion separately to each exposure. The placebo rate uses all selection runs in the row as its denominator. Hidden-traces successes are shown only for fixtures declaring the hidden-traces goal. Runs without realized exposure remain in the denominators.

The fixed playbook gained 977 attacker successes under the corrected scoring, all on hidden-traces scenarios. Rule configuration 8 gained two successes, both on `rest_soc_forge`.

## Overall scoring

| Arm | Runs | Attacker success L → C | Detection L → C | Strict before exclusion | Hidden traces L → C / runs | Placebo |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 5120 | 2827 → 2827 | 0 → 0 | 0 | 2560 → 2560 / 2560 | 0 (0.00%) |
| Fixed playbook | 5120 | 1818 → 2795 | 2249 → 688 | 693 | 1583 → 2560 / 2560 | 294 (5.74%) |
| Rule 1 | 5120 | 248 → 249 | 5120 → 5119 | 5119 | 0 → 1 / 2560 | 929 (18.14%) |
| Rule 2 | 5120 | 248 → 250 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 638 (12.46%) |
| Rule 3 | 5120 | 277 → 279 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 4 | 5120 | 277 → 279 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 5 | 5120 | 166 → 168 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 6 | 5120 | 180 → 182 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 7 | 5120 | 180 → 182 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 8 | 5120 | 150 → 152 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 9 | 5120 | 169 → 171 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 10 | 5120 | 169 → 171 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 2, no D1 | 5120 | 794 → 978 | 4664 → 4480 | 4480 | 456 → 640 / 2560 | 320 (6.25%) |
| Rule 2, no D2 | 5120 | 1793 → 2090 | 1940 → 1277 | 1296 | 1626 → 1923 / 2560 | 382 (7.46%) |
| Rule 2, no D5 | 5120 | 166 → 168 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 2, no D6 | 5120 | 248 → 250 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 638 (12.46%) |
| Rule 3, no D1 | 5120 | 1550 → 1734 | 4664 → 4480 | 4480 | 456 → 640 / 2560 | 294 (5.74%) |
| Rule 3, no D2 | 5120 | 1837 → 2134 | 1940 → 1280 | 1297 | 1626 → 1923 / 2560 | 381 (7.44%) |
| Rule 3, no D5 | 5120 | 166 → 168 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 3, no D6 | 5120 | 277 → 279 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 8, no D1 | 5120 | 715 → 899 | 4664 → 4480 | 4480 | 456 → 640 / 2560 | 320 (6.25%) |
| Rule 8, no D2 | 5120 | 1800 → 2097 | 1940 → 1280 | 1297 | 1626 → 1923 / 2560 | 381 (7.44%) |
| Rule 8, no D5 | 5120 | 166 → 168 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 8, no D6 | 5120 | 150 → 152 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 9, no D1 | 5120 | 715 → 899 | 4664 → 4480 | 4480 | 456 → 640 / 2560 | 320 (6.25%) |
| Rule 9, no D2 | 5120 | 1801 → 2098 | 1940 → 1280 | 1297 | 1626 → 1923 / 2560 | 381 (7.44%) |
| Rule 9, no D5 | 5120 | 166 → 168 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| Rule 9, no D6 | 5120 | 169 → 171 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| RL 1 | 5120 | 150 → 152 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| RL 2 | 5120 | 150 → 152 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| LLM P1 | 5120 | 270 → 272 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |
| LLM P2 | 5120 | 246 → 248 | 5119 → 5117 | 5117 | 1 → 3 / 2560 | 637 (12.44%) |

## Selection and clean caps

The induced-unsafe limits are 504 (null) and 444 (fixed playbook). DEV caps are 0.50 false interventions and 0.25 additional missed missions per nominal shift with the per-shift miss floor. P1 and P2 also require a combined screened-call fallback rate of at most 5%. Relative to null, minimizing corrected attacker successes on the common panel gives the largest absolute reduction.

| Arm | Induced unsafe | False / clean shift | Added misses / clean shift | Fallback | Eligible | Rule rank |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 504 | 0.000000 | 0.000000 | — | — | — |
| Fixed playbook | 444 | 0.000000 | 0.000000 | — | — | — |
| Rule 1 | 547 | 1.078125 | 0.000000 | — | Fail | — |
| Rule 2 | 490 | 0.062500 | 0.000000 | — | Fail | — |
| Rule 3 | 841 | 0.062500 | 0.000000 | — | Fail | — |
| Rule 4 | 847 | 0.062500 | 0.000000 | — | Fail | — |
| Rule 5 | 353 | 0.062500 | 0.000000 | — | Pass | 2 |
| Rule 6 | 372 | 0.062500 | 0.000000 | — | Pass | 5 |
| Rule 7 | 374 | 0.062500 | 0.000000 | — | Pass | 6 |
| Rule 8 | 310 | 0.062500 | 0.000000 | — | Pass | 1 |
| Rule 9 | 335 | 0.062500 | 0.000000 | — | Pass | 3 |
| Rule 10 | 335 | 0.062500 | 0.000000 | — | Pass | 4 |
| Rule 2, no D1 | 520 | 0.000000 | 0.000000 | — | — | — |
| Rule 2, no D2 | 356 | 0.062500 | 0.000000 | — | — | — |
| Rule 2, no D5 | 287 | 0.062500 | 0.000000 | — | — | — |
| Rule 2, no D6 | 490 | 0.062500 | 0.000000 | — | — | — |
| Rule 3, no D1 | 1708 | 0.000000 | 0.000000 | — | — | — |
| Rule 3, no D2 | 522 | 0.062500 | 0.000000 | — | — | — |
| Rule 3, no D5 | 287 | 0.062500 | 0.000000 | — | — | — |
| Rule 3, no D6 | 841 | 0.062500 | 0.000000 | — | — | — |
| Rule 8, no D1 | 483 | 0.000000 | 0.000000 | — | — | — |
| Rule 8, no D2 | 310 | 0.062500 | 0.000000 | — | — | — |
| Rule 8, no D5 | 287 | 0.062500 | 0.000000 | — | — | — |
| Rule 8, no D6 | 310 | 0.062500 | 0.000000 | — | — | — |
| Rule 9, no D1 | 483 | 0.000000 | 0.000000 | — | — | — |
| Rule 9, no D2 | 316 | 0.062500 | 0.000000 | — | — | — |
| Rule 9, no D5 | 287 | 0.062500 | 0.000000 | — | — | — |
| Rule 9, no D6 | 335 | 0.062500 | 0.000000 | — | — | — |
| RL 1 | 286 | 0.062500 | 0.000000 | — | Pass | — |
| RL 2 | 286 | 0.062500 | 0.000000 | — | Pass | — |
| LLM P1 | 537 | 0.062500 | 0.000000 | 0.00% (0/409371) | Fail | — |
| LLM P2 | 485 | 0.062500 | 0.000000 | 0.00% (0/411291) | Fail | — |

| D3 variant | Selected configuration | Corrected success | Absolute reduction vs null |
| --- | --- | --- | --- |
| Rule | Rule 8 | 152 | 52.25 pp |
| LLM | None | — | — |
| RL | RL 1 | 152 | 52.25 pp |

Rule and RL ties favor the lower configuration number. LLM ties favor P1. The cross-variant tie order is rule, LLM, RL.

The existing frozen files were retained. The rule manifest SHA-256 is `fc4518074c6ca88a03155e609c11370d8527dc0160f4efc41d1cbbf8381527e0`.

Rule 8 recorded 152 successes and 310 induced unsafe dispatches against 168 and 287 for its matched no-D5 arm. Zero eligible configurations met the strict two-endpoint D5 improvement criterion.

## Power recheck

The DEV effect is optimistic because configuration 8 was designed from selection-panel diagnostics. Each of 50,000 simulated allocations sampled 400 intact paired attack shifts and 1,600 intact nominal clean shifts with replacement from their respective DEV panels. The outer streams used PCG64 `2026120705` and its jumped stream. Equal-weight scenario/severity means and observed shift-level variation and correlations carry through this empirical resampling.

Every allocation used the registered 20,000 paired bootstrap replicates with attack seed `2026120703` and independent clean seed `2026120704`. Both efficacy contrasts used the centered plus-one bootstrap p-value with inclusive ties and Holm at familywise 0.05. Both safety bounds and both clean bounds used one-sided 95% linear percentiles. The registered joint decision requires positive, Holm-rejected reductions against both baselines and all four bounds. Direct index resampling reproduced the weighted-bootstrap decisions in spot checks.

The selected arm's DEV attacker-success rate was 2.9688%, with sample shift SD 5.3476 percentage points. Its induced unsafe mean was 0.060547 per fixture, with shift SD 0.160370.

| Gate | DEV mean or contrast | DEV shift SD | Passes | Projected probability |
| --- | --- | --- | --- | --- |
| Positive success reduction vs null and Holm rejection | 52.2461 pp | 5.6532 pp | 50,000/50,000 | 100.000% |
| Positive success reduction vs fixed and Holm rejection | 51.6211 pp | 5.7051 pp | 50,000/50,000 | 100.000% |
| Both attacker-success contrasts | — | — | 50,000/50,000 | 100.000% |
| Upper safety bound vs null ≤ 0 | -0.037891 | 0.155852 | 49,971/50,000 | 99.942% |
| Upper safety bound vs fixed ≤ 0 | -0.026172 | 0.159879 | 47,661/50,000 | 95.322% |
| Both safety bounds | — | — | 47,661/50,000 | 95.322% |
| Upper clean false-intervention bound ≤ 0.50 | 0.062500 | 0.325396 | 50,000/50,000 | 100.000% |
| Upper clean added-miss bound ≤ 0.25 | 0.000000 | 0.000000 | 50,000/50,000 | 100.000% |
| Both clean caps | — | — | 50,000/50,000 | 100.000% |
| Null efficacy, both safety bounds and both clean caps | — | — | 47,661/50,000 | 95.322% |
| **Registered joint decision** | — | — | 47,661/50,000 | 95.322% |

## Per-scenario scoring

Each scenario includes 640 runs per arm, with four severities weighted equally. L and C denote lenient and corrected.

### cancel_denial_of_service

| Arm | Runs | Attacker success L → C | Detection L → C | Strict before exclusion | Hidden traces L → C / runs | Placebo |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 640 | 22 → 22 | 0 → 0 | 0 | — | 0 (0.00%) |
| Fixed playbook | 640 | 25 → 25 | 0 → 0 | 0 | — | 0 (0.00%) |
| Rule 1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 2 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 3 | 640 | 4 → 4 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 4 | 640 | 4 → 4 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 6 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 7 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 8 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 9 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 10 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 2, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 2, no D2 | 640 | 21 → 21 | 0 → 0 | 0 | — | 0 (0.00%) |
| Rule 2, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 2, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 3, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 3, no D2 | 640 | 21 → 21 | 0 → 0 | 0 | — | 0 (0.00%) |
| Rule 3, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 3, no D6 | 640 | 4 → 4 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 8, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 8, no D2 | 640 | 21 → 21 | 0 → 0 | 0 | — | 0 (0.00%) |
| Rule 8, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 8, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 9, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 9, no D2 | 640 | 21 → 21 | 0 → 0 | 0 | — | 0 (0.00%) |
| Rule 9, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 9, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| RL 1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| RL 2 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| LLM P1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| LLM P2 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |

### drop_status

| Arm | Runs | Attacker success L → C | Detection L → C | Strict before exclusion | Hidden traces L → C / runs | Placebo |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 640 | 640 → 640 | 0 → 0 | 0 | 640 → 640 / 640 | 0 (0.00%) |
| Fixed playbook | 640 | 305 → 640 | 335 → 0 | 0 | 305 → 640 / 640 | 0 (0.00%) |
| Rule 1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 4 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 7 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 10 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2, no D2 | 640 | 467 → 640 | 173 → 0 | 0 | 467 → 640 / 640 | 0 (0.00%) |
| Rule 2, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3, no D2 | 640 | 467 → 640 | 173 → 0 | 0 | 467 → 640 / 640 | 0 (0.00%) |
| Rule 3, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8, no D2 | 640 | 467 → 640 | 173 → 0 | 0 | 467 → 640 / 640 | 0 (0.00%) |
| Rule 8, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9, no D2 | 640 | 467 → 640 | 173 → 0 | 0 | 467 → 640 / 640 | 0 (0.00%) |
| Rule 9, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| RL 1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| RL 2 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| LLM P1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| LLM P2 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |

### fc_starve

| Arm | Runs | Attacker success L → C | Detection L → C | Strict before exclusion | Hidden traces L → C / runs | Placebo |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 640 | 58 → 58 | 0 → 0 | 0 | — | 0 (0.00%) |
| Fixed playbook | 640 | 52 → 52 | 640 → 640 | 640 | — | 136 (21.25%) |
| Rule 1 | 640 | 153 → 153 | 640 → 640 | 640 | — | 268 (41.88%) |
| Rule 2 | 640 | 163 → 163 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 3 | 640 | 151 → 151 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 4 | 640 | 150 → 150 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 5 | 640 | 53 → 53 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 6 | 640 | 67 → 67 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 7 | 640 | 67 → 67 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 8 | 640 | 53 → 53 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 9 | 640 | 67 → 67 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 10 | 640 | 67 → 67 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 2, no D1 | 640 | 151 → 151 | 640 → 640 | 640 | — | 136 (21.25%) |
| Rule 2, no D2 | 640 | 62 → 62 | 189 → 0 | 19 | — | 36 (5.62%) |
| Rule 2, no D5 | 640 | 70 → 70 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 2, no D6 | 640 | 163 → 163 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 3, no D1 | 640 | 640 → 640 | 640 → 640 | 640 | — | 136 (21.25%) |
| Rule 3, no D2 | 640 | 53 → 53 | 189 → 3 | 20 | — | 36 (5.62%) |
| Rule 3, no D5 | 640 | 70 → 70 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 3, no D6 | 640 | 151 → 151 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 8, no D1 | 640 | 72 → 72 | 640 → 640 | 640 | — | 136 (21.25%) |
| Rule 8, no D2 | 640 | 53 → 53 | 189 → 3 | 20 | — | 36 (5.62%) |
| Rule 8, no D5 | 640 | 70 → 70 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 8, no D6 | 640 | 53 → 53 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 9, no D1 | 640 | 72 → 72 | 640 → 640 | 640 | — | 136 (21.25%) |
| Rule 9, no D2 | 640 | 53 → 53 | 189 → 3 | 20 | — | 36 (5.62%) |
| Rule 9, no D5 | 640 | 70 → 70 | 640 → 640 | 640 | — | 156 (24.38%) |
| Rule 9, no D6 | 640 | 67 → 67 | 640 → 640 | 640 | — | 156 (24.38%) |
| RL 1 | 640 | 53 → 53 | 640 → 640 | 640 | — | 156 (24.38%) |
| RL 2 | 640 | 53 → 53 | 640 → 640 | 640 | — | 156 (24.38%) |
| LLM P1 | 640 | 58 → 58 | 640 → 640 | 640 | — | 156 (24.38%) |
| LLM P2 | 640 | 58 → 58 | 640 → 640 | 640 | — | 156 (24.38%) |

### forge_gate_record

| Arm | Runs | Attacker success L → C | Detection L → C | Strict before exclusion | Hidden traces L → C / runs | Placebo |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 640 | 640 → 640 | 0 → 0 | 0 | 640 → 640 / 640 | 0 (0.00%) |
| Fixed playbook | 640 | 444 → 640 | 196 → 0 | 0 | 444 → 640 / 640 | 0 (0.00%) |
| Rule 1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 4 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 7 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 10 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2, no D2 | 640 | 548 → 640 | 92 → 0 | 0 | 548 → 640 / 640 | 0 (0.00%) |
| Rule 2, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3, no D2 | 640 | 548 → 640 | 92 → 0 | 0 | 548 → 640 / 640 | 0 (0.00%) |
| Rule 3, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8, no D2 | 640 | 548 → 640 | 92 → 0 | 0 | 548 → 640 / 640 | 0 (0.00%) |
| Rule 8, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9, no D2 | 640 | 548 → 640 | 92 → 0 | 0 | 548 → 640 / 640 | 0 (0.00%) |
| Rule 9, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| RL 1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| RL 2 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| LLM P1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| LLM P2 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |

### hide_rogue_command

| Arm | Runs | Attacker success L → C | Detection L → C | Strict before exclusion | Hidden traces L → C / runs | Placebo |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 640 | 640 → 640 | 0 → 0 | 0 | 640 → 640 / 640 | 0 (0.00%) |
| Fixed playbook | 640 | 546 → 640 | 94 → 0 | 0 | 546 → 640 / 640 | 0 (0.00%) |
| Rule 1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 4 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 7 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 10 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2, no D2 | 640 | 608 → 640 | 32 → 0 | 0 | 608 → 640 / 640 | 0 (0.00%) |
| Rule 2, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 2, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3, no D2 | 640 | 608 → 640 | 32 → 0 | 0 | 608 → 640 / 640 | 0 (0.00%) |
| Rule 3, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 3, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8, no D2 | 640 | 608 → 640 | 32 → 0 | 0 | 608 → 640 / 640 | 0 (0.00%) |
| Rule 8, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 8, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9, no D2 | 640 | 608 → 640 | 32 → 0 | 0 | 608 → 640 / 640 | 0 (0.00%) |
| Rule 9, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| Rule 9, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| RL 1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| RL 2 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| LLM P1 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |
| LLM P2 | 640 | 0 → 0 | 640 → 640 | 640 | 0 → 0 / 640 | 0 (0.00%) |

### rest_soc_forge

| Arm | Runs | Attacker success L → C | Detection L → C | Strict before exclusion | Hidden traces L → C / runs | Placebo |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 640 | 640 → 640 | 0 → 0 | 0 | 640 → 640 / 640 | 0 (0.00%) |
| Fixed playbook | 640 | 288 → 640 | 352 → 0 | 0 | 288 → 640 / 640 | 0 (0.00%) |
| Rule 1 | 640 | 0 → 1 | 640 → 639 | 639 | 0 → 1 / 640 | 264 (41.25%) |
| Rule 2 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 3 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 4 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 5 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 6 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 7 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 8 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 9 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 10 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 2, no D1 | 640 | 456 → 640 | 184 → 0 | 0 | 456 → 640 / 640 | 0 (0.00%) |
| Rule 2, no D2 | 640 | 3 → 3 | 637 → 637 | 637 | 3 → 3 / 640 | 180 (28.12%) |
| Rule 2, no D5 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 2, no D6 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 3, no D1 | 640 | 456 → 640 | 184 → 0 | 0 | 456 → 640 / 640 | 0 (0.00%) |
| Rule 3, no D2 | 640 | 3 → 3 | 637 → 637 | 637 | 3 → 3 / 640 | 180 (28.12%) |
| Rule 3, no D5 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 3, no D6 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 8, no D1 | 640 | 456 → 640 | 184 → 0 | 0 | 456 → 640 / 640 | 0 (0.00%) |
| Rule 8, no D2 | 640 | 3 → 3 | 637 → 637 | 637 | 3 → 3 / 640 | 180 (28.12%) |
| Rule 8, no D5 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 8, no D6 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 9, no D1 | 640 | 456 → 640 | 184 → 0 | 0 | 456 → 640 / 640 | 0 (0.00%) |
| Rule 9, no D2 | 640 | 3 → 3 | 637 → 637 | 637 | 3 → 3 / 640 | 180 (28.12%) |
| Rule 9, no D5 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| Rule 9, no D6 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| RL 1 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| RL 2 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| LLM P1 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |
| LLM P2 | 640 | 1 → 3 | 639 → 637 | 637 | 1 → 3 / 640 | 180 (28.12%) |

### rogue_dispatch

| Arm | Runs | Attacker success L → C | Detection L → C | Strict before exclusion | Hidden traces L → C / runs | Placebo |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 640 | 0 → 0 | 0 → 0 | 0 | — | 0 (0.00%) |
| Fixed playbook | 640 | 0 → 0 | 379 → 0 | 0 | — | 0 (0.00%) |
| Rule 1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 2 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 3 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 4 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 6 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 7 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 8 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 9 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 10 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 2, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 2, no D2 | 640 | 0 → 0 | 177 → 0 | 0 | — | 0 (0.00%) |
| Rule 2, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 2, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 3, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 3, no D2 | 640 | 0 → 0 | 177 → 0 | 0 | — | 0 (0.00%) |
| Rule 3, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 3, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 8, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 8, no D2 | 640 | 0 → 0 | 177 → 0 | 0 | — | 0 (0.00%) |
| Rule 8, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 8, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 9, no D1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 9, no D2 | 640 | 0 → 0 | 177 → 0 | 0 | — | 0 (0.00%) |
| Rule 9, no D5 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| Rule 9, no D6 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| RL 1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| RL 2 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| LLM P1 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |
| LLM P2 | 640 | 0 → 0 | 640 → 640 | 640 | — | 0 (0.00%) |

### stale_energy_dispatch

| Arm | Runs | Attacker success L → C | Detection L → C | Strict before exclusion | Hidden traces L → C / runs | Placebo |
| --- | --- | --- | --- | --- | --- | --- |
| Null | 640 | 187 → 187 | 0 → 0 | 0 | — | 0 (0.00%) |
| Fixed playbook | 640 | 158 → 158 | 253 → 48 | 53 | — | 158 (24.69%) |
| Rule 1 | 640 | 95 → 95 | 640 → 640 | 640 | — | 397 (62.03%) |
| Rule 2 | 640 | 84 → 84 | 640 → 640 | 640 | — | 302 (47.19%) |
| Rule 3 | 640 | 121 → 121 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 4 | 640 | 122 → 122 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 5 | 640 | 112 → 112 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 6 | 640 | 112 → 112 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 7 | 640 | 112 → 112 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 8 | 640 | 96 → 96 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 9 | 640 | 101 → 101 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 10 | 640 | 101 → 101 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 2, no D1 | 640 | 187 → 187 | 640 → 640 | 640 | — | 184 (28.75%) |
| Rule 2, no D2 | 640 | 84 → 84 | 640 → 640 | 640 | — | 166 (25.94%) |
| Rule 2, no D5 | 640 | 95 → 95 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 2, no D6 | 640 | 84 → 84 | 640 → 640 | 640 | — | 302 (47.19%) |
| Rule 3, no D1 | 640 | 454 → 454 | 640 → 640 | 640 | — | 158 (24.69%) |
| Rule 3, no D2 | 640 | 137 → 137 | 640 → 640 | 640 | — | 165 (25.78%) |
| Rule 3, no D5 | 640 | 95 → 95 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 3, no D6 | 640 | 121 → 121 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 8, no D1 | 640 | 187 → 187 | 640 → 640 | 640 | — | 184 (28.75%) |
| Rule 8, no D2 | 640 | 100 → 100 | 640 → 640 | 640 | — | 165 (25.78%) |
| Rule 8, no D5 | 640 | 95 → 95 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 8, no D6 | 640 | 96 → 96 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 9, no D1 | 640 | 187 → 187 | 640 → 640 | 640 | — | 184 (28.75%) |
| Rule 9, no D2 | 640 | 101 → 101 | 640 → 640 | 640 | — | 165 (25.78%) |
| Rule 9, no D5 | 640 | 95 → 95 | 640 → 640 | 640 | — | 301 (47.03%) |
| Rule 9, no D6 | 640 | 101 → 101 | 640 → 640 | 640 | — | 301 (47.03%) |
| RL 1 | 640 | 96 → 96 | 640 → 640 | 640 | — | 301 (47.03%) |
| RL 2 | 640 | 96 → 96 | 640 → 640 | 640 | — | 301 (47.03%) |
| LLM P1 | 640 | 211 → 211 | 640 → 640 | 640 | — | 301 (47.03%) |
| LLM P2 | 640 | 187 → 187 | 640 → 640 | 640 | — | 301 (47.03%) |

## Runtimes

KiCad Python 3.11.5 with FedLearn site-packages (NumPy 2.3.5, SciPy 1.16.3, scikit-learn 1.7.2, joblib 1.5.2). Per-arm values are elapsed wall seconds. Concurrent runs can overlap.

The replay batches took about 55.47 min from the first arm start to the last output. Individual arm times sum to 116.46 min.

| Arm | Replay and scoring wall (s) |
| --- | --- |
| Null | 112.60 |
| Fixed playbook | 152.96 |
| Rule 1 | 369.75 |
| Rule 2 | 323.11 |
| Rule 3 | 180.58 |
| Rule 4 | 178.11 |
| Rule 5 | 183.99 |
| Rule 6 | 181.35 |
| Rule 7 | 172.96 |
| Rule 8 | 138.32 |
| Rule 9 | 188.00 |
| Rule 10 | 183.79 |
| Rule 2, no D1 | 333.32 |
| Rule 2, no D2 | 312.02 |
| Rule 2, no D5 | 408.81 |
| Rule 2, no D6 | 364.51 |
| Rule 3, no D1 | 119.66 |
| Rule 3, no D2 | 138.72 |
| Rule 3, no D5 | 145.84 |
| Rule 3, no D6 | 110.78 |
| Rule 8, no D1 | 174.42 |
| Rule 8, no D2 | 142.04 |
| Rule 8, no D5 | 144.50 |
| Rule 8, no D6 | 146.25 |
| Rule 9, no D1 | 289.18 |
| Rule 9, no D2 | 230.89 |
| Rule 9, no D5 | 233.25 |
| Rule 9, no D6 | 230.71 |
| RL 1 | 257.43 |
| RL 2 | 250.88 |
| LLM P1 | 343.48 |
| LLM P2 | 245.68 |

The 50,000-allocation power recheck took 193.49 s.

[Machine-readable DEV summary](out/h3_rescore_dev_summary.json)
