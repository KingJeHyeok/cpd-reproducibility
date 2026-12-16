# H3 D3 contextual bandit against rule

**DEV, development; not confirmatory**

Both arms use the configuration 8 screen, station state, action verifier, D5 recovery and substitution limits. The bandit groups findings by channel, evidence cue, residual magnitude and observed pack readiness. It chooses the rule playbook, an incident alone, or an incident with the configured hold where applicable. The inherited rule response handles repeated findings, and D5 handles independent readings and refreshes. A context without a positive supported training advantage uses the rule playbook.

The process pool used Python 3.11.5, NumPy 2.3.5, and scikit-learn 1.7.2. The training unit is an attacked shift and its matched uncompromised replay. Two scenarios per shift were sampled with a fixed PCG64 seed. A sampled context was tested through all its allowed response bundles. Each reward subtracts 30 per attacker success, 10 per induced unsafe dispatch, 4 per induced missed or late mission and 0.02 per false intervention. The clean member contributes its false interventions. Outcome scoring happens after each replay.

## Training curve

Each row covers the next 32 shifts. The previous checkpoint is scored only on the context tried in each new pair, with the playbook active in all other contexts. The curve measures these single-context trials.

| Shifts seen | Pairs seen | Rule mean reward | Previous checkpoint mean reward | Learned contexts |
| ---: | ---: | ---: | ---: | ---: |
| 32 | 64 | -2.2928 | -2.2928 | 0 |
| 64 | 128 | -0.2394 | -0.2394 | 1 |
| 96 | 192 | -1.4575 | -1.4453 | 3 |
| 128 | 256 | -2.3516 | -3.0372 | 2 |
| 160 | 320 | -2.7828 | -2.7828 | 3 |
| 192 | 384 | -0.5734 | -0.5100 | 3 |
| 224 | 448 | -1.4472 | -1.4472 | 3 |
| 256 | 512 | -1.1678 | -0.8553 | 3 |

## DEV selection

| Configuration | Contexts with learned responses | Attacker successes | Induced unsafe | Clean false / misses | Eligible |
| ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 3 | 150 | 286 | 0.0625 / 0.0000 | yes |
| 2 | 4 | 150 | 286 | 0.0625 / 0.0000 | yes |

Selected RL configuration 1 from 2 distinct policies. The safety cap was 444 induced unsafe dispatches. SHA-256 `11e22b188830169a575ec1d1f7dd85195f5ec2cace4d99670e144dd88be47a1e`. [Frozen policy](frozen/h3_full_rl.json)

## Overall selection-panel results

| Metric | Rule | RL |
| --- | ---: | ---: |
| runs | 5,120 | 5,120 |
| Realized attacks | 5,120 | 5,120 |
| attacker success | 150 | 150 |
| detected | 5,119 | 5,119 |
| contained | 4,479 | 4,135 |
| mean contained minutes | 3.4593 | 21.7364 |
| restricted mean uncontained minutes | 93.1597 | 151.2918 |
| recovery claims | 3,127 | 2,774 |
| verified recoveries | 1,825 | 1,496 |
| ledger failures | 1,280 | 1,280 |
| unsafe dispatches | 3,170 | 3,180 |
| energy short dispatches | 58 | 58 |
| hazardous dispatches | 3,112 | 3,122 |
| hazard releases | 0 | 0 |
| quarantine releases | 0 | 0 |
| missed missions | 1,932 | 1,891 |
| late missions | 0 | 0 |
| service denial | 228 | 183 |
| false interventions | 19,582 | 20,056 |
| hold pack minutes | 85,266.5286 | 71,798.5286 |
| independent reads | 40,059 | 33,396 |
| available independent reads | 38,126 | 31,484 |
| d3 calls | 466,259 | 455,837 |
| delivery count | 3,235,350 | 3,207,001 |
| Screened decision time (ns) | 3,100,428,800 | 3,951,880,900 |
| attack induced unsafe dispatches | 310 | 286 |
| absolute service denial | 1,932 | 1,891 |
| attack induced service denial | 228 | 183 |
| Mean screened decision (µs) | 6.6496 | 8.6695 |
| attacker success per attacked run | 2.93% | 2.93% |
| detected per attacked run | 99.98% | 99.98% |
| contained per attacked run | 87.48% | 80.76% |
| verified recoveries per attacked run | 35.64% | 29.22% |

Screened decision timing is wall clock from the common D3 entry through the action tuple, including any D5 handling on that delivery. The mean divides total elapsed time by the number of screened calls. Both arms ran in the process pool, so timing includes load variation. Independent acquisition and containment use the modeled station clock.

## Nominal clean caps

| Metric | Rule total / mean / upper 95% | RL total / mean / upper 95% |
| --- | ---: | ---: |
| false interventions | 16 / 0.0625 / 0.0977 | 16 / 0.0625 / 0.0977 |
| service cost | 0 / 0.0000 / 0.0000 | 0 / 0.0000 / 0.0000 |

## Selection results by scenario

Each cell gives rule / RL across 640 attacked runs.

| Scenario | Successes | Unsafe total | Induced unsafe | Induced denial | Hazard releases | Contained | Verified recoveries | Mean screened decision (µs) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `cancel_denial_of_service` | 0 / 0 | 400 / 400 | 1 / 1 | 0 / 0 | 0 / 0 | 640 / 640 | 0 / 0 | 9.5761 / 11.5266 |
| `drop_status` | 0 / 0 | 394 / 400 | 26 / 0 | 26 / 0 | 0 / 0 | 640 / 296 | 603 / 0 | 20.3882 / 36.6029 |
| `fc_starve` | 53 / 53 | 396 / 396 | 47 / 47 | 62 / 62 | 0 / 0 | 640 / 640 | 628 / 628 | 17.6675 / 22.4799 |
| `forge_gate_record` | 0 / 0 | 400 / 400 | 20 / 20 | 4 / 4 | 0 / 0 | 0 / 0 | 0 / 0 | 1.7946 / 3.1002 |
| `hide_rogue_command` | 0 / 0 | 400 / 400 | 20 / 20 | 4 / 4 | 0 / 0 | 640 / 640 | 0 / 0 | 2.0330 / 3.7690 |
| `rest_soc_forge` | 1 / 1 | 400 / 400 | 34 / 34 | 26 / 26 | 0 / 0 | 639 / 639 | 556 / 556 | 21.2953 / 23.8244 |
| `rogue_dispatch` | 0 / 0 | 400 / 400 | 0 / 0 | 0 / 0 | 0 / 0 | 640 / 640 | 0 / 0 | 9.4819 / 13.0999 |
| `stale_energy_dispatch` | 96 / 96 | 380 / 384 | 162 / 164 | 106 / 87 | 0 / 0 | 640 / 640 | 38 / 312 | 22.2902 / 26.8057 |

The machine-readable report includes every endpoint for each scenario and each of the four severity levels, timing counts, attack-matching evidence, sequence-gap-only detections, and D5 verdict breakdowns. [DEV results](out/h3_rl_dev.json) · [Training trials and tables](out/h3_rl_training.json)

The learned advantages are estimates for one changed context at a time. The selection replay tests their combined effect. Sparse contexts use the default playbook. The selection metrics are descriptive.
