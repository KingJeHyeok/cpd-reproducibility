# H1 DEV design and tuning log

DEV, development; not confirmatory

Candidates use the pre-specified cell-grouped split. The objective is family-macro TPR at severity 0.5 and the 5% calibration threshold. The earliest candidate wins ties.

## D1 design iterations

- **Initial matched retrieval.** Weighted trajectory bands, four physics components, walk-forward p-values and mean negative log p. Best 28.50%.
- **Sparse-evidence aggregation.** Test min-p and the mean of the three largest negative log p-values. A change confined to one or two channels can get diluted by a whole-mission average. Best 59.79%. Change versus the previous best +31.29 percentage points.
- **Localized departures.** Test upper-tail trajectory residuals and a voltage second-difference component. Broad-grid interpolation can attenuate sample-level variation and short deviations. Best 61.79%. Change versus the previous best +2.00 percentage points.
- **Refine the winning design.** Vary the number and recency of neighbors and the length of each cell's calibration history. These choices trade off coverage of past behavior against drift and empirical p-value resolution. Best 68.31%. Change versus the previous best +6.52 percentage points.

Stopped at the 30-configuration budget. The last sweep still improved DEV TPR.

## Every candidate

| Method | Run | Design | Parameters | DEV selection TPR at 5% | Chosen |
| --- | ---: | ---: | --- | ---: | --- |
| D1 | 1 | 1 | `{"calibration": 200, "combine": "mean", "k": 12, "match": true, "method": "D1", "physics": true, "window": 70}` | 26.7381% |  |
| D1 | 2 | 1 | `{"calibration": 200, "combine": "mean", "k": 24, "match": true, "method": "D1", "physics": true, "window": 140}` | 28.5000% |  |
| D1 | 3 | 1 | `{"calibration": 200, "combine": "mean", "k": 40, "match": true, "method": "D1", "physics": true, "window": 220}` | 26.9762% |  |
| D1 | 4 | 1 | `{"calibration": 200, "combine": "mean", "k": 12, "match": true, "method": "D1", "physics": true, "window": 140}` | 20.8810% |  |
| D1 | 5 | 2 | `{"calibration": 200, "combine": "top3", "k": 12, "match": true, "method": "D1", "physics": true, "window": 70}` | 39.8571% |  |
| D1 | 6 | 2 | `{"calibration": 200, "combine": "top3", "k": 24, "match": true, "method": "D1", "physics": true, "window": 140}` | 43.1429% |  |
| D1 | 7 | 2 | `{"calibration": 200, "combine": "top3", "k": 40, "match": true, "method": "D1", "physics": true, "window": 220}` | 46.5238% |  |
| D1 | 8 | 2 | `{"calibration": 200, "combine": "max", "k": 12, "match": true, "method": "D1", "physics": true, "window": 70}` | 59.7857% |  |
| D1 | 9 | 2 | `{"calibration": 200, "combine": "max", "k": 24, "match": true, "method": "D1", "physics": true, "window": 140}` | 59.3571% |  |
| D1 | 10 | 2 | `{"calibration": 200, "combine": "max", "k": 40, "match": true, "method": "D1", "physics": true, "window": 220}` | 58.7857% |  |
| D1 | 11 | 3 | `{"calibration": 200, "combine": "top3", "k": 12, "localized": true, "match": true, "method": "D1", "noise": false, "physics": true, "window": 70}` | 45.0952% |  |
| D1 | 12 | 3 | `{"calibration": 200, "combine": "top3", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 44.5476% |  |
| D1 | 13 | 3 | `{"calibration": 200, "combine": "top3", "k": 12, "localized": false, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 39.0238% |  |
| D1 | 14 | 3 | `{"calibration": 200, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": false, "physics": true, "window": 70}` | 61.1190% |  |
| D1 | 15 | 3 | `{"calibration": 200, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 61.7857% |  |
| D1 | 16 | 3 | `{"calibration": 200, "combine": "max", "k": 12, "localized": false, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 60.4524% |  |
| D1 | 17 | 3 | `{"calibration": 200, "combine": "top3", "k": 24, "localized": true, "match": true, "method": "D1", "noise": false, "physics": true, "window": 140}` | 45.4762% |  |
| D1 | 18 | 3 | `{"calibration": 200, "combine": "top3", "k": 24, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 140}` | 46.5000% |  |
| D1 | 19 | 3 | `{"calibration": 200, "combine": "top3", "k": 24, "localized": false, "match": true, "method": "D1", "noise": true, "physics": true, "window": 140}` | 44.5476% |  |
| D1 | 20 | 3 | `{"calibration": 200, "combine": "max", "k": 24, "localized": true, "match": true, "method": "D1", "noise": false, "physics": true, "window": 140}` | 59.5952% |  |
| D1 | 21 | 3 | `{"calibration": 200, "combine": "max", "k": 24, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 140}` | 60.1429% |  |
| D1 | 22 | 3 | `{"calibration": 200, "combine": "max", "k": 24, "localized": false, "match": true, "method": "D1", "noise": true, "physics": true, "window": 140}` | 59.0952% |  |
| D1 | 23 | 4 | `{"calibration": 200, "combine": "max", "k": 8, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 45}` | 62.4286% |  |
| D1 | 24 | 4 | `{"calibration": 200, "combine": "max", "k": 16, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 90}` | 65.7143% |  |
| D1 | 25 | 4 | `{"calibration": 200, "combine": "max", "k": 20, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 115}` | 59.8571% |  |
| D1 | 26 | 4 | `{"calibration": 200, "combine": "max", "k": 32, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 180}` | 61.2381% |  |
| D1 | 27 | 4 | `{"calibration": 80, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 0.0000% |  |
| D1 | 28 | 4 | `{"calibration": 120, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 59.0000% |  |
| D1 | 29 | 4 | `{"calibration": 300, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 65.9762% |  |
| D1 | 30 | 4 | `{"calibration": 400, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 68.3095% | yes |
| B1 | 1 |  | `{}` | 0.0000% | yes |
| B2 | 1 |  | `{"calibration": 200, "combine": "mean", "fleet": true, "k": 12, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 70}` | 21.0714% |  |
| B2 | 2 |  | `{"calibration": 200, "combine": "top3", "fleet": true, "k": 12, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 70}` | 26.0714% |  |
| B2 | 3 |  | `{"calibration": 200, "combine": "max", "fleet": true, "k": 12, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 70}` | 34.0000% |  |
| B2 | 4 |  | `{"calibration": 200, "combine": "mean", "fleet": true, "k": 24, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 140}` | 17.8095% |  |
| B2 | 5 |  | `{"calibration": 200, "combine": "top3", "fleet": true, "k": 24, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 140}` | 25.1190% |  |
| B2 | 6 |  | `{"calibration": 200, "combine": "max", "fleet": true, "k": 24, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 140}` | 36.3571% |  |
| B2 | 7 |  | `{"calibration": 200, "combine": "mean", "fleet": true, "k": 40, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 220}` | 21.3333% |  |
| B2 | 8 |  | `{"calibration": 200, "combine": "top3", "fleet": true, "k": 40, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 220}` | 27.8333% |  |
| B2 | 9 |  | `{"calibration": 200, "combine": "max", "fleet": true, "k": 40, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 220}` | 40.4048% | yes |
| B3 | 1 |  | `{"calibration": 0, "combine": "mean", "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 48.0238% |  |
| B3 | 2 |  | `{"calibration": 200, "combine": "mean", "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 14.3571% |  |
| B3 | 3 |  | `{"calibration": 0, "combine": "max", "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 64.3095% |  |
| B3 | 4 |  | `{"calibration": 200, "combine": "max", "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 38.2619% |  |
| B3 | 5 |  | `{"calibration": 0, "combine": "mean", "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 48.4048% |  |
| B3 | 6 |  | `{"calibration": 200, "combine": "mean", "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 15.3333% |  |
| B3 | 7 |  | `{"calibration": 0, "combine": "max", "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 67.3571% | yes |
| B3 | 8 |  | `{"calibration": 200, "combine": "max", "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 35.7381% |  |
| B3 | 9 |  | `{"calibration": 0, "combine": "mean", "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 45.0000% |  |
| B3 | 10 |  | `{"calibration": 200, "combine": "mean", "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 11.6429% |  |
| B3 | 11 |  | `{"calibration": 0, "combine": "max", "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 66.0238% |  |
| B3 | 12 |  | `{"calibration": 200, "combine": "max", "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 35.4048% |  |
| B4 | 1 |  | `{"drift": 0.35, "method": "B4", "tau": 120, "window": 20}` | 9.7381% |  |
| B4 | 2 |  | `{"drift": 0.75, "method": "B4", "tau": 120, "window": 20}` | 17.1190% |  |
| B4 | 3 |  | `{"drift": 1.25, "method": "B4", "tau": 120, "window": 20}` | 19.5238% | yes |
| B4 | 4 |  | `{"drift": 0.35, "method": "B4", "tau": 300, "window": 30}` | 1.7857% |  |
| B4 | 5 |  | `{"drift": 0.75, "method": "B4", "tau": 300, "window": 30}` | 5.8571% |  |
| B4 | 6 |  | `{"drift": 1.25, "method": "B4", "tau": 300, "window": 30}` | 10.6190% |  |
| B4 | 7 |  | `{"drift": 0.35, "method": "B4", "tau": 600, "window": 45}` | 0.0714% |  |
| B4 | 8 |  | `{"drift": 0.75, "method": "B4", "tau": 600, "window": 45}` | 0.7619% |  |
| B4 | 9 |  | `{"drift": 1.25, "method": "B4", "tau": 600, "window": 45}` | 2.3571% |  |
| B5 | 1 |  | `{"method": "B5", "sample_size": 64, "seed": 2026120601, "trees": 64}` | 13.5476% | yes |
| B5 | 2 |  | `{"method": "B5", "sample_size": 64, "seed": 2026120601, "trees": 128}` | 7.3333% |  |
| B5 | 3 |  | `{"method": "B5", "sample_size": 128, "seed": 2026120601, "trees": 64}` | 4.4286% |  |
| B5 | 4 |  | `{"method": "B5", "sample_size": 128, "seed": 2026120601, "trees": 128}` | 5.6667% |  |
| B5 | 5 |  | `{"method": "B5", "sample_size": 256, "seed": 2026120601, "trees": 64}` | 10.9048% |  |
| B5 | 6 |  | `{"method": "B5", "sample_size": 256, "seed": 2026120601, "trees": 128}` | 9.3333% |  |

## Round 2

DEV, development; not confirmatory

Round 2 uses the original fit, calibration and selection cells. All tuning results below use family-macro TPR at severity 0.5 at the 1% DEV-FPR threshold. Ties favor the earliest logged configuration. Round-1 baseline configurations were rescored at the new primary endpoint and count once toward each budget.

- **Iteration 5 (Causal calibration and aggregation).** Rank the combined score against earlier walk-forward scores from the same cell. Sweep the history length, upper-tail extension and number of components contributing to the score. Best candidate 46 reached 44.21% with selection clean FPR 2.00% at 1% and 4.50% at 5%.
- **Iteration 6 (Retrieval and matching).** Sweep neighbor counts and ages, compare all matching features with landing or flight-only subsets, and test a median reference center. Use the calibration and aggregation of the best iteration-5 candidate. Best candidate 53 reached 44.19% with selection clean FPR 2.00% at 1% and 4.50% at 5%.
- **Iteration 7 (Physics and localized response).** Compare grouped physics departures with the voltage and thermal consistency residuals, test the role of voltage noise and localized trajectory deviations, and vary aggregation around the best prior candidate. Best candidate 58 reached 43.83% with selection clean FPR 2.17% at 1% and 4.33% at 5%.

| Method | Config | Round | Iteration | Parameters | TPR at 1% | Clean FPR at 1% | Clean FPR at 5% | Chosen |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | --- |
| D1 | 31 | 2 | 5 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 400, "mission_tail": 0.0, "missions": 400}, "physics": true, "window": 70}` | 18.1905% | 1.1667% | 3.0000% |  |
| D1 | 32 | 2 | 5 | `{"calibration": 0, "combine": "top2", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 400, "mission_tail": 0.0, "missions": 400}, "physics": true, "window": 70}` | 6.2381% | 0.6667% | 3.6667% |  |
| D1 | 33 | 2 | 5 | `{"calibration": 0, "combine": "top3", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 400, "mission_tail": 0.0, "missions": 400}, "physics": true, "window": 70}` | 2.7381% | 0.6667% | 4.1667% |  |
| D1 | 34 | 2 | 5 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 400, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 42.1905% | 1.5000% | 4.5000% |  |
| D1 | 35 | 2 | 5 | `{"calibration": 0, "combine": "top2", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 400, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 17.3810% | 0.8333% | 4.5000% |  |
| D1 | 36 | 2 | 5 | `{"calibration": 0, "combine": "top3", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 400, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 8.9048% | 0.8333% | 4.1667% |  |
| D1 | 37 | 2 | 5 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 240, "mission_tail": 0.0, "missions": 240}, "physics": true, "window": 70}` | 6.5000% | 0.3333% | 3.3333% |  |
| D1 | 38 | 2 | 5 | `{"calibration": 0, "combine": "top2", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 240, "mission_tail": 0.0, "missions": 240}, "physics": true, "window": 70}` | 2.1190% | 0.0000% | 3.6667% |  |
| D1 | 39 | 2 | 5 | `{"calibration": 0, "combine": "top3", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 240, "mission_tail": 0.0, "missions": 240}, "physics": true, "window": 70}` | 1.8810% | 0.3333% | 4.0000% |  |
| D1 | 40 | 2 | 5 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 240, "mission_tail": 1.0, "missions": 240}, "physics": true, "window": 70}` | 36.5000% | 1.1667% | 4.1667% |  |
| D1 | 41 | 2 | 5 | `{"calibration": 0, "combine": "top2", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 240, "mission_tail": 1.0, "missions": 240}, "physics": true, "window": 70}` | 17.2619% | 0.5000% | 4.0000% |  |
| D1 | 42 | 2 | 5 | `{"calibration": 0, "combine": "top3", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 240, "mission_tail": 1.0, "missions": 240}, "physics": true, "window": 70}` | 6.1905% | 0.6667% | 4.0000% |  |
| D1 | 43 | 2 | 5 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 120, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 34.9524% | 1.1667% | 4.3333% |  |
| D1 | 44 | 2 | 5 | `{"calibration": 0, "combine": "top2", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 120, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 20.4048% | 0.5000% | 3.8333% |  |
| D1 | 45 | 2 | 5 | `{"calibration": 0, "combine": "top3", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 120, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 11.3571% | 0.6667% | 3.3333% |  |
| D1 | 46 | 2 | 5 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 44.2143% | 2.0000% | 4.5000% | yes |
| D1 | 47 | 2 | 5 | `{"calibration": 0, "combine": "top2", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 17.4048% | 0.8333% | 4.3333% |  |
| D1 | 48 | 2 | 5 | `{"calibration": 0, "combine": "top3", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 7.0952% | 0.8333% | 4.3333% |  |
| D1 | 49 | 2 | 6 | `{"calibration": 0, "combine": "max", "k": 8, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 45}` | 36.6190% | 1.1667% | 4.1667% |  |
| D1 | 50 | 2 | 6 | `{"calibration": 0, "combine": "max", "k": 16, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 100}` | 37.3095% | 1.3333% | 4.5000% |  |
| D1 | 51 | 2 | 6 | `{"calibration": 0, "combine": "max", "k": 24, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 140}` | 38.4048% | 1.5000% | 4.3333% |  |
| D1 | 52 | 2 | 6 | `{"calibration": 0, "combine": "max", "k": 40, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 200}` | 43.3810% | 2.1667% | 4.1667% |  |
| D1 | 53 | 2 | 6 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "matching": "landing", "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 44.1905% | 2.0000% | 4.5000% |  |
| D1 | 54 | 2 | 6 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "matching": "flight", "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 39.1429% | 1.5000% | 4.6667% |  |
| D1 | 55 | 2 | 6 | `{"calibration": 0, "center": "median", "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 39.2857% | 1.3333% | 3.8333% |  |
| D1 | 56 | 2 | 7 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "physics_mode": "consistency", "window": 70}` | 34.1905% | 0.8333% | 3.8333% |  |
| D1 | 57 | 2 | 7 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": false, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 43.2143% | 2.0000% | 4.1667% |  |
| D1 | 58 | 2 | 7 | `{"calibration": 0, "combine": "max", "k": 12, "localized": false, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 43.8333% | 2.1667% | 4.3333% |  |
| D1 | 59 | 2 | 7 | `{"calibration": 0, "combine": "max", "k": 12, "localized": true, "match": true, "method": "D1", "noise": false, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "physics_mode": "consistency", "window": 70}` | 29.5714% | 0.8333% | 3.5000% |  |
| D1 | 60 | 2 | 7 | `{"calibration": 0, "combine": "mean", "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 10.1667% | 1.5000% | 3.6667% |  |
| B1 | 1 | 1 |  | `{}` | 0.0000% | 0.0000% | 0.0000% | yes |
| B2 | 1 | 1 |  | `{"calibration": 200, "combine": "mean", "fleet": true, "k": 12, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 70}` | 8.1905% | 2.3333% | 8.3333% |  |
| B2 | 2 | 1 |  | `{"calibration": 200, "combine": "top3", "fleet": true, "k": 12, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 70}` | 9.2381% | 2.3333% | 7.8333% |  |
| B2 | 3 | 1 |  | `{"calibration": 200, "combine": "max", "fleet": true, "k": 12, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 70}` | 0.0000% | 0.0000% | 6.6667% |  |
| B2 | 4 | 1 |  | `{"calibration": 200, "combine": "mean", "fleet": true, "k": 24, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 140}` | 8.9762% | 1.5000% | 4.5000% |  |
| B2 | 5 | 1 |  | `{"calibration": 200, "combine": "top3", "fleet": true, "k": 24, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 140}` | 12.8095% | 2.5000% | 5.3333% |  |
| B2 | 6 | 1 |  | `{"calibration": 200, "combine": "max", "fleet": true, "k": 24, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 140}` | 0.0000% | 0.0000% | 6.8333% |  |
| B2 | 7 | 1 |  | `{"calibration": 200, "combine": "mean", "fleet": true, "k": 40, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 220}` | 6.7619% | 1.8333% | 5.8333% |  |
| B2 | 8 | 1 |  | `{"calibration": 200, "combine": "top3", "fleet": true, "k": 40, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 220}` | 9.5238% | 1.3333% | 6.1667% |  |
| B2 | 9 | 1 |  | `{"calibration": 200, "combine": "max", "fleet": true, "k": 40, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 220}` | 0.0000% | 0.0000% | 9.5000% |  |
| B2 | 10 | 2 |  | `{"calibration": 200, "combine": "top2", "fleet": true, "k": 8, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 45}` | 14.3810% | 1.6667% | 5.6667% |  |
| B2 | 11 | 2 |  | `{"calibration": 0, "combine": "max", "fleet": true, "k": 8, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 45}` | 0.1429% | 0.0000% | 0.0000% |  |
| B2 | 12 | 2 |  | `{"combine": "max", "fleet": true, "k": 8, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 45}` | 17.3571% | 1.0000% | 2.6667% |  |
| B2 | 13 | 2 |  | `{"calibration": 200, "combine": "top2", "fleet": true, "k": 12, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 70}` | 14.5714% | 1.5000% | 4.0000% |  |
| B2 | 14 | 2 |  | `{"calibration": 0, "combine": "max", "fleet": true, "k": 12, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 70}` | 0.0000% | 0.0000% | 0.0000% |  |
| B2 | 15 | 2 |  | `{"combine": "max", "fleet": true, "k": 12, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 17.4048% | 1.3333% | 2.0000% |  |
| B2 | 16 | 2 |  | `{"calibration": 200, "combine": "top2", "fleet": true, "k": 24, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 140}` | 12.3095% | 0.6667% | 3.3333% |  |
| B2 | 17 | 2 |  | `{"calibration": 0, "combine": "max", "fleet": true, "k": 24, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 140}` | 0.0000% | 0.0000% | 0.0000% |  |
| B2 | 18 | 2 |  | `{"combine": "max", "fleet": true, "k": 24, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 140}` | 18.7619% | 1.1667% | 2.1667% |  |
| B2 | 19 | 2 |  | `{"calibration": 200, "combine": "top2", "fleet": true, "k": 40, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 220}` | 13.5476% | 1.5000% | 4.3333% |  |
| B2 | 20 | 2 |  | `{"calibration": 0, "combine": "max", "fleet": true, "k": 40, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 220}` | 0.0476% | 0.0000% | 0.3333% |  |
| B2 | 21 | 2 |  | `{"combine": "max", "fleet": true, "k": 40, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 220}` | 19.7857% | 1.6667% | 3.8333% |  |
| B2 | 22 | 2 |  | `{"calibration": 200, "combine": "top2", "fleet": true, "k": 60, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 300}` | 0.0000% | 0.0000% | 3.1667% |  |
| B2 | 23 | 2 |  | `{"calibration": 0, "combine": "max", "fleet": true, "k": 60, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 300}` | 0.5714% | 0.6667% | 0.6667% |  |
| B2 | 24 | 2 |  | `{"combine": "max", "fleet": true, "k": 60, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 300}` | 18.7619% | 1.6667% | 3.3333% |  |
| B2 | 25 | 2 |  | `{"calibration": 200, "combine": "top2", "fleet": true, "k": 16, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 45}` | 14.1190% | 1.5000% | 5.3333% |  |
| B2 | 26 | 2 |  | `{"calibration": 0, "combine": "max", "fleet": true, "k": 16, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 45}` | 0.0238% | 0.0000% | 0.0000% |  |
| B2 | 27 | 2 |  | `{"combine": "max", "fleet": true, "k": 16, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 45}` | 16.2857% | 1.1667% | 1.6667% |  |
| B2 | 28 | 2 |  | `{"calibration": 200, "combine": "top2", "fleet": true, "k": 32, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 90}` | 12.5238% | 0.8333% | 5.0000% |  |
| B2 | 29 | 2 |  | `{"calibration": 0, "combine": "max", "fleet": true, "k": 32, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 90}` | 0.0000% | 0.0000% | 0.0000% |  |
| B2 | 30 | 2 |  | `{"combine": "max", "fleet": true, "k": 32, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 90}` | 20.1429% | 1.8333% | 4.3333% | yes |
| B3 | 1 | 1 |  | `{"calibration": 0, "combine": "mean", "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 1.3333% | 1.1667% | 3.5000% |  |
| B3 | 2 | 1 |  | `{"calibration": 200, "combine": "mean", "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 2.3571% | 1.6667% | 4.1667% |  |
| B3 | 3 | 1 |  | `{"calibration": 0, "combine": "max", "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 1.3333% | 1.3333% | 4.1667% |  |
| B3 | 4 | 1 |  | `{"calibration": 200, "combine": "max", "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 21.1667% | 2.5000% | 4.8333% |  |
| B3 | 5 | 1 |  | `{"calibration": 0, "combine": "mean", "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 1.1429% | 1.1667% | 2.6667% |  |
| B3 | 6 | 1 |  | `{"calibration": 200, "combine": "mean", "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 2.0952% | 1.3333% | 4.5000% |  |
| B3 | 7 | 1 |  | `{"calibration": 0, "combine": "max", "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 1.3095% | 1.3333% | 3.3333% |  |
| B3 | 8 | 1 |  | `{"calibration": 200, "combine": "max", "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 16.7857% | 2.0000% | 4.6667% |  |
| B3 | 9 | 1 |  | `{"calibration": 0, "combine": "mean", "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 1.3095% | 1.3333% | 2.3333% |  |
| B3 | 10 | 1 |  | `{"calibration": 200, "combine": "mean", "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 1.5000% | 1.1667% | 3.8333% |  |
| B3 | 11 | 1 |  | `{"calibration": 0, "combine": "max", "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 1.4762% | 1.5000% | 2.5000% |  |
| B3 | 12 | 1 |  | `{"calibration": 200, "combine": "max", "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 17.6190% | 3.0000% | 5.1667% |  |
| B3 | 13 | 2 |  | `{"calibration": 0, "combine": "max", "k": 5, "match": false, "method": "B3", "robust": false, "window": 5}` | 1.0476% | 1.0000% | 3.6667% |  |
| B3 | 14 | 2 |  | `{"calibration": 400, "combine": "max", "k": 5, "match": false, "method": "B3", "robust": false, "window": 5}` | 23.2619% | 2.3333% | 5.5000% |  |
| B3 | 15 | 2 |  | `{"calibration": 0, "combine": "top2", "k": 5, "match": false, "method": "B3", "robust": false, "window": 5}` | 0.8095% | 0.6667% | 4.1667% |  |
| B3 | 16 | 2 |  | `{"calibration": 0, "combine": "max", "k": 12, "match": false, "method": "B3", "robust": false, "window": 12}` | 1.3095% | 1.3333% | 4.0000% |  |
| B3 | 17 | 2 |  | `{"calibration": 400, "combine": "max", "k": 12, "match": false, "method": "B3", "robust": false, "window": 12}` | 19.9286% | 2.6667% | 8.1667% |  |
| B3 | 18 | 2 |  | `{"calibration": 0, "combine": "top2", "k": 12, "match": false, "method": "B3", "robust": false, "window": 12}` | 0.5000% | 0.3333% | 3.6667% |  |
| B3 | 19 | 2 |  | `{"calibration": 0, "combine": "max", "k": 32, "match": false, "method": "B3", "robust": false, "window": 32}` | 1.3095% | 1.3333% | 2.5000% |  |
| B3 | 20 | 2 |  | `{"calibration": 400, "combine": "max", "k": 32, "match": false, "method": "B3", "robust": false, "window": 32}` | 19.9524% | 2.8333% | 7.5000% |  |
| B3 | 21 | 2 |  | `{"calibration": 0, "combine": "top2", "k": 32, "match": false, "method": "B3", "robust": false, "window": 32}` | 0.3333% | 0.1667% | 2.8333% |  |
| B3 | 22 | 2 |  | `{"calibration": 0, "combine": "max", "k": 65, "match": false, "method": "B3", "robust": false, "window": 65}` | 37.0238% | 1.5000% | 3.0000% |  |
| B3 | 23 | 2 |  | `{"calibration": 400, "combine": "max", "k": 65, "match": false, "method": "B3", "robust": false, "window": 65}` | 40.4762% | 2.8333% | 5.6667% | yes |
| B3 | 24 | 2 |  | `{"calibration": 0, "combine": "top2", "k": 65, "match": false, "method": "B3", "robust": false, "window": 65}` | 18.2143% | 1.0000% | 2.3333% |  |
| B3 | 25 | 2 |  | `{"calibration": 0, "combine": "max", "k": 100, "match": false, "method": "B3", "robust": false, "window": 100}` | 37.1190% | 0.1667% | 2.5000% |  |
| B3 | 26 | 2 |  | `{"calibration": 400, "combine": "max", "k": 100, "match": false, "method": "B3", "robust": false, "window": 100}` | 34.8333% | 2.6667% | 6.6667% |  |
| B3 | 27 | 2 |  | `{"calibration": 0, "combine": "top2", "k": 100, "match": false, "method": "B3", "robust": false, "window": 100}` | 20.4048% | 0.1667% | 2.1667% |  |
| B3 | 28 | 2 |  | `{"calibration": 0, "combine": "max", "k": 160, "match": false, "method": "B3", "robust": false, "window": 160}` | 28.9524% | 0.1667% | 2.6667% |  |
| B3 | 29 | 2 |  | `{"calibration": 400, "combine": "max", "k": 160, "match": false, "method": "B3", "robust": false, "window": 160}` | 28.7143% | 1.1667% | 6.8333% |  |
| B3 | 30 | 2 |  | `{"calibration": 0, "combine": "top2", "k": 160, "match": false, "method": "B3", "robust": false, "window": 160}` | 13.2143% | 0.1667% | 2.1667% |  |
| B3c | 1 | 2 |  | `{"combine": "mean", "k": 5, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 5}` | 2.5000% | 1.5000% | 4.8333% |  |
| B3c | 2 | 2 |  | `{"combine": "max", "k": 5, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 5}` | 18.2619% | 1.0000% | 3.5000% |  |
| B3c | 3 | 2 |  | `{"combine": "mean", "k": 8, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 8}` | 3.2143% | 1.8333% | 5.1667% |  |
| B3c | 4 | 2 |  | `{"combine": "max", "k": 8, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 8}` | 19.7857% | 2.3333% | 4.0000% |  |
| B3c | 5 | 2 |  | `{"combine": "mean", "k": 12, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 12}` | 3.0476% | 1.5000% | 5.0000% |  |
| B3c | 6 | 2 |  | `{"combine": "max", "k": 12, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 12}` | 17.1429% | 1.6667% | 4.5000% |  |
| B3c | 7 | 2 |  | `{"combine": "mean", "k": 16, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 16}` | 2.7381% | 1.3333% | 4.8333% |  |
| B3c | 8 | 2 |  | `{"combine": "max", "k": 16, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 16}` | 16.2857% | 1.5000% | 4.5000% |  |
| B3c | 9 | 2 |  | `{"combine": "mean", "k": 20, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 20}` | 1.8571% | 1.3333% | 4.0000% |  |
| B3c | 10 | 2 |  | `{"combine": "max", "k": 20, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 20}` | 15.1905% | 1.5000% | 4.5000% |  |
| B3c | 11 | 2 |  | `{"combine": "mean", "k": 26, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 26}` | 1.7619% | 1.3333% | 3.5000% |  |
| B3c | 12 | 2 |  | `{"combine": "max", "k": 26, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 26}` | 13.9048% | 1.5000% | 4.1667% |  |
| B3c | 13 | 2 |  | `{"combine": "mean", "k": 32, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 32}` | 1.3333% | 1.0000% | 4.3333% |  |
| B3c | 14 | 2 |  | `{"combine": "max", "k": 32, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 32}` | 13.9286% | 1.5000% | 4.1667% |  |
| B3c | 15 | 2 |  | `{"combine": "mean", "k": 38, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 38}` | 1.4762% | 0.8333% | 4.0000% |  |
| B3c | 16 | 2 |  | `{"combine": "max", "k": 38, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 38}` | 12.5476% | 1.5000% | 4.6667% |  |
| B3c | 17 | 2 |  | `{"combine": "mean", "k": 45, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 45}` | 1.5476% | 1.0000% | 4.6667% |  |
| B3c | 18 | 2 |  | `{"combine": "max", "k": 45, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 45}` | 13.0714% | 1.8333% | 4.5000% |  |
| B3c | 19 | 2 |  | `{"combine": "mean", "k": 55, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 55}` | 3.7381% | 1.0000% | 4.0000% |  |
| B3c | 20 | 2 |  | `{"combine": "max", "k": 55, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 55}` | 37.8571% | 1.5000% | 4.1667% | yes |
| B3c | 21 | 2 |  | `{"combine": "mean", "k": 65, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 65}` | 2.6667% | 1.0000% | 4.0000% |  |
| B3c | 22 | 2 |  | `{"combine": "max", "k": 65, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 65}` | 33.4524% | 1.8333% | 3.8333% |  |
| B3c | 23 | 2 |  | `{"combine": "mean", "k": 80, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 80}` | 2.1667% | 0.8333% | 4.0000% |  |
| B3c | 24 | 2 |  | `{"combine": "max", "k": 80, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 80}` | 27.9762% | 1.1667% | 3.6667% |  |
| B3c | 25 | 2 |  | `{"combine": "mean", "k": 100, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 100}` | 4.7381% | 1.3333% | 4.3333% |  |
| B3c | 26 | 2 |  | `{"combine": "max", "k": 100, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 100}` | 30.5714% | 1.3333% | 3.8333% |  |
| B3c | 27 | 2 |  | `{"combine": "mean", "k": 125, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 125}` | 3.0000% | 1.1667% | 4.0000% |  |
| B3c | 28 | 2 |  | `{"combine": "max", "k": 125, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 125}` | 26.0238% | 1.3333% | 3.1667% |  |
| B3c | 29 | 2 |  | `{"combine": "mean", "k": 160, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 160}` | 4.7381% | 1.6667% | 4.5000% |  |
| B3c | 30 | 2 |  | `{"combine": "max", "k": 160, "match": false, "method": "B3c", "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "robust": false, "window": 160}` | 28.9524% | 1.5000% | 3.3333% |  |
| B4 | 1 | 1 |  | `{"drift": 0.35, "method": "B4", "tau": 120, "window": 20}` | 2.1905% | 0.0000% | 2.1667% |  |
| B4 | 2 | 1 |  | `{"drift": 0.75, "method": "B4", "tau": 120, "window": 20}` | 9.0714% | 2.3333% | 5.1667% |  |
| B4 | 3 | 1 |  | `{"drift": 1.25, "method": "B4", "tau": 120, "window": 20}` | 15.4048% | 5.0000% | 7.1667% | yes |
| B4 | 4 | 1 |  | `{"drift": 0.35, "method": "B4", "tau": 300, "window": 30}` | 0.9286% | 0.0000% | 0.0000% |  |
| B4 | 5 | 1 |  | `{"drift": 0.75, "method": "B4", "tau": 300, "window": 30}` | 1.7143% | 0.0000% | 0.0000% |  |
| B4 | 6 | 1 |  | `{"drift": 1.25, "method": "B4", "tau": 300, "window": 30}` | 6.9048% | 0.0000% | 0.5000% |  |
| B4 | 7 | 1 |  | `{"drift": 0.35, "method": "B4", "tau": 600, "window": 45}` | 0.0476% | 0.0000% | 0.0000% |  |
| B4 | 8 | 1 |  | `{"drift": 0.75, "method": "B4", "tau": 600, "window": 45}` | 0.0714% | 0.0000% | 0.0000% |  |
| B4 | 9 | 1 |  | `{"drift": 1.25, "method": "B4", "tau": 600, "window": 45}` | 0.9286% | 0.0000% | 0.0000% |  |
| B4 | 10 | 2 |  | `{"drift": 0.25, "method": "B4", "tau": 60, "window": 12}` | 0.0000% | 0.0000% | 0.0000% |  |
| B4 | 11 | 2 |  | `{"drift": 1.0, "method": "B4", "tau": 60, "window": 12}` | 0.0000% | 0.0000% | 0.0000% |  |
| B4 | 12 | 2 |  | `{"drift": 1.75, "method": "B4", "tau": 60, "window": 12}` | 0.0000% | 0.0000% | 0.0000% |  |
| B4 | 13 | 2 |  | `{"drift": 0.25, "method": "B4", "tau": 120, "window": 30}` | 2.5238% | 0.5000% | 2.6667% |  |
| B4 | 14 | 2 |  | `{"drift": 1.0, "method": "B4", "tau": 120, "window": 30}` | 12.0238% | 5.6667% | 9.3333% |  |
| B4 | 15 | 2 |  | `{"drift": 1.75, "method": "B4", "tau": 120, "window": 30}` | 14.3571% | 6.6667% | 10.1667% |  |
| B4 | 16 | 2 |  | `{"drift": 0.25, "method": "B4", "tau": 180, "window": 20}` | 1.5714% | 0.0000% | 0.0000% |  |
| B4 | 17 | 2 |  | `{"drift": 1.0, "method": "B4", "tau": 180, "window": 20}` | 12.7619% | 1.5000% | 1.6667% |  |
| B4 | 18 | 2 |  | `{"drift": 1.75, "method": "B4", "tau": 180, "window": 20}` | 15.1190% | 1.6667% | 2.0000% |  |
| B4 | 19 | 2 |  | `{"drift": 0.25, "method": "B4", "tau": 300, "window": 15}` | 0.1190% | 0.0000% | 0.0000% |  |
| B4 | 20 | 2 |  | `{"drift": 1.0, "method": "B4", "tau": 300, "window": 15}` | 0.6190% | 0.0000% | 0.0000% |  |
| B4 | 21 | 2 |  | `{"drift": 1.75, "method": "B4", "tau": 300, "window": 15}` | 7.3095% | 0.0000% | 0.1667% |  |
| B4 | 22 | 2 |  | `{"drift": 0.25, "method": "B4", "tau": 450, "window": 35}` | 0.0476% | 0.0000% | 0.0000% |  |
| B4 | 23 | 2 |  | `{"drift": 1.0, "method": "B4", "tau": 450, "window": 35}` | 0.8571% | 0.0000% | 0.0000% |  |
| B4 | 24 | 2 |  | `{"drift": 1.75, "method": "B4", "tau": 450, "window": 35}` | 5.7381% | 0.0000% | 1.1667% |  |
| B4 | 25 | 2 |  | `{"drift": 0.25, "method": "B4", "tau": 600, "window": 20}` | 0.0000% | 0.0000% | 0.0000% |  |
| B4 | 26 | 2 |  | `{"drift": 1.0, "method": "B4", "tau": 600, "window": 20}` | 0.0000% | 0.0000% | 0.0000% |  |
| B4 | 27 | 2 |  | `{"drift": 1.75, "method": "B4", "tau": 600, "window": 20}` | 0.0000% | 0.0000% | 0.0000% |  |
| B4 | 28 | 2 |  | `{"drift": 0.25, "method": "B4", "tau": 900, "window": 60}` | 0.0000% | 0.0000% | 0.0000% |  |
| B4 | 29 | 2 |  | `{"drift": 1.0, "method": "B4", "tau": 900, "window": 60}` | 0.0000% | 0.0000% | 0.0000% |  |
| B4 | 30 | 2 |  | `{"drift": 1.75, "method": "B4", "tau": 900, "window": 60}` | 0.2619% | 0.0000% | 0.0000% |  |
| B5 | 1 | 1 |  | `{"method": "B5", "sample_size": 64, "seed": 2026120601, "trees": 64}` | 10.0476% | 5.6667% | 8.8333% | yes |
| B5 | 2 | 1 |  | `{"method": "B5", "sample_size": 64, "seed": 2026120601, "trees": 128}` | 3.8333% | 2.0000% | 3.5000% |  |
| B5 | 3 | 1 |  | `{"method": "B5", "sample_size": 128, "seed": 2026120601, "trees": 64}` | 2.0476% | 1.0000% | 2.5000% |  |
| B5 | 4 | 1 |  | `{"method": "B5", "sample_size": 128, "seed": 2026120601, "trees": 128}` | 3.0000% | 1.3333% | 2.3333% |  |
| B5 | 5 | 1 |  | `{"method": "B5", "sample_size": 256, "seed": 2026120601, "trees": 64}` | 4.4286% | 1.3333% | 6.1667% |  |
| B5 | 6 | 1 |  | `{"method": "B5", "sample_size": 256, "seed": 2026120601, "trees": 128}` | 5.1905% | 1.6667% | 4.5000% |  |
| B5 | 7 | 2 |  | `{"method": "B5", "sample_size": 32, "seed": 2026120601, "trees": 48}` | 5.0952% | 1.5000% | 25.5000% |  |
| B5 | 8 | 2 |  | `{"method": "B5", "sample_size": 32, "seed": 2026120601, "trees": 80}` | 3.0952% | 1.5000% | 20.0000% |  |
| B5 | 9 | 2 |  | `{"method": "B5", "sample_size": 32, "seed": 2026120601, "trees": 128}` | 5.3571% | 2.5000% | 18.6667% |  |
| B5 | 10 | 2 |  | `{"method": "B5", "sample_size": 32, "seed": 2026120601, "trees": 192}` | 7.7857% | 3.3333% | 18.5000% |  |
| B5 | 11 | 2 |  | `{"method": "B5", "sample_size": 48, "seed": 2026120601, "trees": 48}` | 4.1667% | 3.1667% | 3.6667% |  |
| B5 | 12 | 2 |  | `{"method": "B5", "sample_size": 48, "seed": 2026120601, "trees": 80}` | 8.1667% | 5.0000% | 7.8333% |  |
| B5 | 13 | 2 |  | `{"method": "B5", "sample_size": 48, "seed": 2026120601, "trees": 128}` | 7.2619% | 5.1667% | 7.3333% |  |
| B5 | 14 | 2 |  | `{"method": "B5", "sample_size": 48, "seed": 2026120601, "trees": 192}` | 4.6429% | 3.0000% | 5.8333% |  |
| B5 | 15 | 2 |  | `{"method": "B5", "sample_size": 96, "seed": 2026120601, "trees": 48}` | 8.0238% | 4.6667% | 6.5000% |  |
| B5 | 16 | 2 |  | `{"method": "B5", "sample_size": 96, "seed": 2026120601, "trees": 80}` | 4.9286% | 2.8333% | 4.3333% |  |
| B5 | 17 | 2 |  | `{"method": "B5", "sample_size": 96, "seed": 2026120601, "trees": 128}` | 4.8095% | 2.3333% | 5.6667% |  |
| B5 | 18 | 2 |  | `{"method": "B5", "sample_size": 96, "seed": 2026120601, "trees": 192}` | 3.0952% | 1.5000% | 7.0000% |  |
| B5 | 19 | 2 |  | `{"method": "B5", "sample_size": 160, "seed": 2026120601, "trees": 48}` | 5.2857% | 3.5000% | 4.5000% |  |
| B5 | 20 | 2 |  | `{"method": "B5", "sample_size": 160, "seed": 2026120601, "trees": 80}` | 7.8333% | 4.5000% | 5.8333% |  |
| B5 | 21 | 2 |  | `{"method": "B5", "sample_size": 160, "seed": 2026120601, "trees": 128}` | 5.8095% | 3.6667% | 4.1667% |  |
| B5 | 22 | 2 |  | `{"method": "B5", "sample_size": 160, "seed": 2026120601, "trees": 192}` | 3.6667% | 2.3333% | 3.0000% |  |
| B5 | 23 | 2 |  | `{"method": "B5", "sample_size": 320, "seed": 2026120601, "trees": 48}` | 2.0238% | 1.1667% | 6.1667% |  |
| B5 | 24 | 2 |  | `{"method": "B5", "sample_size": 320, "seed": 2026120601, "trees": 80}` | 2.0714% | 1.0000% | 8.5000% |  |
| B5 | 25 | 2 |  | `{"method": "B5", "sample_size": 320, "seed": 2026120601, "trees": 128}` | 3.0714% | 1.3333% | 2.6667% |  |
| B5 | 26 | 2 |  | `{"method": "B5", "sample_size": 320, "seed": 2026120601, "trees": 192}` | 2.9762% | 1.6667% | 3.0000% |  |
| B5 | 27 | 2 |  | `{"method": "B5", "sample_size": 512, "seed": 2026120601, "trees": 48}` | 3.8571% | 1.6667% | 3.8333% |  |
| B5 | 28 | 2 |  | `{"method": "B5", "sample_size": 512, "seed": 2026120601, "trees": 80}` | 4.9286% | 2.0000% | 4.8333% |  |
| B5 | 29 | 2 |  | `{"method": "B5", "sample_size": 512, "seed": 2026120601, "trees": 128}` | 2.2619% | 0.8333% | 2.0000% |  |
| B5 | 30 | 2 |  | `{"method": "B5", "sample_size": 512, "seed": 2026120601, "trees": 192}` | 3.1429% | 0.8333% | 1.5000% |  |

## A6–A9 pre-freeze review

DEV, development; not confirmatory

A6 re-evaluates every logged configuration. B4 and B5 use their repaired implementations with the existing grids. No additional B4 or B5 settings were introduced. Only the no-condition-matching ablation gets a new sweep, using the existing B3 k values. The fixed ablations remain diagnostic at their observed clean FPR.

| Method | Config | Parameters after A6–A7 | TPR 1% | FPR 1% | FPR 5% | Eligible | Frozen |
| --- | ---: | --- | ---: | ---: | ---: | --- | --- |
| D1 | 1 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 12, "match": true, "method": "D1", "physics": true, "window": 70}` | 2.39% | 0.56% | 6.33% | yes |  |
| D1 | 2 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 24, "match": true, "method": "D1", "physics": true, "window": 140}` | 3.46% | 0.56% | 5.03% | yes |  |
| D1 | 3 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 40, "match": true, "method": "D1", "physics": true, "window": 220}` | 4.31% | 0.93% | 4.84% | yes |  |
| D1 | 4 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 12, "match": true, "method": "D1", "physics": true, "window": 140}` | 4.60% | 0.37% | 5.40% | yes |  |
| D1 | 5 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "k": 12, "match": true, "method": "D1", "physics": true, "window": 70}` | 3.99% | 0.93% | 5.03% | yes |  |
| D1 | 6 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "k": 24, "match": true, "method": "D1", "physics": true, "window": 140}` | 4.63% | 0.93% | 5.77% | yes |  |
| D1 | 7 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "k": 40, "match": true, "method": "D1", "physics": true, "window": 220}` | 5.19% | 1.12% | 3.91% | yes |  |
| D1 | 8 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 12, "match": true, "method": "D1", "physics": true, "window": 70}` | 25.43% | 0.56% | 4.84% | yes |  |
| D1 | 9 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 24, "match": true, "method": "D1", "physics": true, "window": 140}` | 36.71% | 1.49% | 5.21% | yes |  |
| D1 | 10 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 40, "match": true, "method": "D1", "physics": true, "window": 220}` | 35.30% | 0.93% | 3.91% | yes |  |
| D1 | 11 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": false, "physics": true, "window": 70}` | 4.79% | 0.74% | 4.84% | yes |  |
| D1 | 12 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 7.64% | 0.93% | 4.66% | yes |  |
| D1 | 13 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "k": 12, "localized": false, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 7.02% | 0.93% | 3.72% | yes |  |
| D1 | 14 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": false, "physics": true, "window": 70}` | 27.43% | 0.74% | 4.66% | yes |  |
| D1 | 15 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 27.43% | 0.74% | 4.66% | yes |  |
| D1 | 16 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 12, "localized": false, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 25.43% | 0.56% | 4.84% | yes |  |
| D1 | 17 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "k": 24, "localized": true, "match": true, "method": "D1", "noise": false, "physics": true, "window": 140}` | 5.27% | 0.93% | 5.59% | yes |  |
| D1 | 18 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "k": 24, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 140}` | 8.03% | 1.12% | 5.59% | yes |  |
| D1 | 19 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "k": 24, "localized": false, "match": true, "method": "D1", "noise": true, "physics": true, "window": 140}` | 7.48% | 1.30% | 5.59% | yes |  |
| D1 | 20 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 24, "localized": true, "match": true, "method": "D1", "noise": false, "physics": true, "window": 140}` | 37.70% | 1.68% | 4.66% | no |  |
| D1 | 21 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 24, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 140}` | 37.70% | 1.68% | 4.66% | no |  |
| D1 | 22 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 24, "localized": false, "match": true, "method": "D1", "noise": true, "physics": true, "window": 140}` | 36.71% | 1.49% | 5.21% | yes |  |
| D1 | 23 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 8, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 45}` | 25.99% | 0.56% | 2.79% | yes |  |
| D1 | 24 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 16, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 90}` | 30.81% | 0.93% | 5.59% | yes |  |
| D1 | 25 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 20, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 115}` | 37.19% | 0.93% | 4.47% | yes | yes |
| D1 | 26 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 32, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 180}` | 33.65% | 1.30% | 4.28% | yes |  |
| D1 | 27 | `{"calibration": 80, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 27.43% | 0.74% | 4.66% | yes |  |
| D1 | 28 | `{"calibration": 120, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 27.43% | 0.74% | 4.66% | yes |  |
| D1 | 29 | `{"calibration": 300, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 27.43% | 0.74% | 4.66% | yes |  |
| D1 | 30 | `{"calibration": 400, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "window": 70}` | 27.43% | 0.74% | 4.66% | yes |  |
| D1 | 31 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 400, "mission_tail": 0.0, "missions": 400}, "physics": true, "window": 70}` | 27.43% | 0.74% | 4.66% | yes |  |
| D1 | 32 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 400, "mission_tail": 0.0, "missions": 400}, "physics": true, "window": 70}` | 19.53% | 0.93% | 4.10% | yes |  |
| D1 | 33 | `{"calibration": 0, "combine": "top3", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 400, "mission_tail": 0.0, "missions": 400}, "physics": true, "window": 70}` | 7.64% | 0.93% | 4.66% | yes |  |
| D1 | 34 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 400, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 28.62% | 1.12% | 4.66% | yes |  |
| D1 | 35 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 400, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 17.93% | 0.74% | 3.91% | yes |  |
| D1 | 36 | `{"calibration": 0, "combine": "top3", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 400, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 8.41% | 0.93% | 4.84% | yes |  |
| D1 | 37 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 240, "mission_tail": 0.0, "missions": 240}, "physics": true, "window": 70}` | 27.43% | 0.74% | 4.66% | yes |  |
| D1 | 38 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 240, "mission_tail": 0.0, "missions": 240}, "physics": true, "window": 70}` | 19.53% | 0.93% | 4.10% | yes |  |
| D1 | 39 | `{"calibration": 0, "combine": "top3", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.0, "components": 240, "mission_tail": 0.0, "missions": 240}, "physics": true, "window": 70}` | 7.64% | 0.93% | 4.66% | yes |  |
| D1 | 40 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 240, "mission_tail": 1.0, "missions": 240}, "physics": true, "window": 70}` | 28.62% | 1.12% | 4.66% | yes |  |
| D1 | 41 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 240, "mission_tail": 1.0, "missions": 240}, "physics": true, "window": 70}` | 17.93% | 0.74% | 3.91% | yes |  |
| D1 | 42 | `{"calibration": 0, "combine": "top3", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 240, "mission_tail": 1.0, "missions": 240}, "physics": true, "window": 70}` | 8.41% | 0.93% | 4.84% | yes |  |
| D1 | 43 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 120, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 28.62% | 1.12% | 4.66% | yes |  |
| D1 | 44 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 120, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 17.93% | 0.74% | 3.91% | yes |  |
| D1 | 45 | `{"calibration": 0, "combine": "top3", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 1.0, "components": 120, "mission_tail": 1.0, "missions": 400}, "physics": true, "window": 70}` | 8.41% | 0.93% | 4.84% | yes |  |
| D1 | 46 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 27.99% | 1.12% | 4.66% | yes |  |
| D1 | 47 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 18.09% | 0.74% | 4.10% | yes |  |
| D1 | 48 | `{"calibration": 0, "combine": "top3", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 8.06% | 0.93% | 4.66% | yes |  |
| D1 | 49 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 8, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 45}` | 26.39% | 0.56% | 2.79% | yes |  |
| D1 | 50 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 16, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 100}` | 32.08% | 0.93% | 5.77% | yes |  |
| D1 | 51 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 24, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 140}` | 37.78% | 1.68% | 4.66% | no |  |
| D1 | 52 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 40, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 200}` | 37.19% | 1.12% | 3.72% | yes |  |
| D1 | 53 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "matching": "landing", "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 28.31% | 1.12% | 4.66% | yes |  |
| D1 | 54 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "matching": "flight", "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 25.75% | 0.74% | 5.59% | yes |  |
| D1 | 55 | `{"calibration": 0, "center": "median", "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 28.97% | 1.12% | 4.47% | yes |  |
| D1 | 56 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "physics_mode": "consistency", "window": 70}` | 22.45% | 1.12% | 4.10% | yes |  |
| D1 | 57 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": false, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 27.99% | 1.12% | 4.66% | yes |  |
| D1 | 58 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": false, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 25.19% | 0.74% | 4.84% | yes |  |
| D1 | 59 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": false, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "physics_mode": "consistency", "window": 70}` | 20.67% | 1.12% | 4.10% | yes |  |
| D1 | 60 | `{"calibration": 0, "combine": "mean", "fixed_rank": true, "k": 12, "localized": true, "match": true, "method": "D1", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 4.50% | 0.56% | 5.59% | yes |  |
| B1 | 1 | `{}` | 0.00% | 0.00% | 0.00% | yes | yes |
| B2 | 1 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "fleet": true, "k": 12, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 70}` | 6.12% | 1.30% | 6.89% | yes |  |
| B2 | 2 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "fleet": true, "k": 12, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 70}` | 6.92% | 1.49% | 7.45% | yes |  |
| B2 | 3 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "fleet": true, "k": 12, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 70}` | 21.12% | 0.37% | 5.59% | yes |  |
| B2 | 4 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "fleet": true, "k": 24, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 140}` | 5.00% | 1.12% | 2.61% | yes |  |
| B2 | 5 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "fleet": true, "k": 24, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 140}` | 4.60% | 0.93% | 4.47% | yes |  |
| B2 | 6 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "fleet": true, "k": 24, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 140}` | 22.21% | 0.93% | 4.66% | yes |  |
| B2 | 7 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "fleet": true, "k": 40, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 220}` | 4.92% | 1.30% | 5.77% | yes |  |
| B2 | 8 | `{"calibration": 200, "combine": "top3", "fixed_rank": true, "fleet": true, "k": 40, "localized": false, "match": true, "method": "B2", "noise": false, "physics": true, "window": 220}` | 2.77% | 0.37% | 5.40% | yes |  |
| B2 | 9 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "fleet": true, "k": 40, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 220}` | 28.07% | 1.49% | 3.54% | yes |  |
| B2 | 10 | `{"calibration": 200, "combine": "top2", "fixed_rank": true, "fleet": true, "k": 8, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 45}` | 16.60% | 1.68% | 5.40% | no |  |
| B2 | 11 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "fleet": true, "k": 8, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 45}` | 2.08% | 0.19% | 2.23% | yes |  |
| B2 | 12 | `{"combine": "max", "fixed_rank": true, "fleet": true, "k": 8, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 45}` | 23.76% | 1.49% | 5.96% | yes |  |
| B2 | 13 | `{"calibration": 200, "combine": "top2", "fixed_rank": true, "fleet": true, "k": 12, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 70}` | 15.22% | 0.37% | 5.96% | yes |  |
| B2 | 14 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "fleet": true, "k": 12, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 70}` | 2.45% | 0.37% | 1.86% | yes |  |
| B2 | 15 | `{"combine": "max", "fixed_rank": true, "fleet": true, "k": 12, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 70}` | 21.23% | 0.37% | 5.59% | yes |  |
| B2 | 16 | `{"calibration": 200, "combine": "top2", "fixed_rank": true, "fleet": true, "k": 24, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 140}` | 16.92% | 1.12% | 4.28% | yes |  |
| B2 | 17 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "fleet": true, "k": 24, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 140}` | 3.09% | 0.74% | 2.42% | yes |  |
| B2 | 18 | `{"combine": "max", "fixed_rank": true, "fleet": true, "k": 24, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 140}` | 22.05% | 0.93% | 4.66% | yes |  |
| B2 | 19 | `{"calibration": 200, "combine": "top2", "fixed_rank": true, "fleet": true, "k": 40, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 220}` | 16.97% | 1.12% | 4.47% | yes |  |
| B2 | 20 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "fleet": true, "k": 40, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 220}` | 1.81% | 0.37% | 2.61% | yes |  |
| B2 | 21 | `{"combine": "max", "fixed_rank": true, "fleet": true, "k": 40, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 220}` | 28.15% | 1.49% | 3.54% | yes | yes |
| B2 | 22 | `{"calibration": 200, "combine": "top2", "fixed_rank": true, "fleet": true, "k": 60, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 300}` | 16.97% | 0.56% | 2.42% | yes |  |
| B2 | 23 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "fleet": true, "k": 60, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 300}` | 1.62% | 0.37% | 0.93% | yes |  |
| B2 | 24 | `{"combine": "max", "fixed_rank": true, "fleet": true, "k": 60, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 300}` | 24.61% | 0.19% | 3.17% | yes |  |
| B2 | 25 | `{"calibration": 200, "combine": "top2", "fixed_rank": true, "fleet": true, "k": 16, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 45}` | 15.99% | 1.49% | 6.70% | yes |  |
| B2 | 26 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "fleet": true, "k": 16, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 45}` | 2.10% | 0.37% | 2.42% | yes |  |
| B2 | 27 | `{"combine": "max", "fixed_rank": true, "fleet": true, "k": 16, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 45}` | 21.04% | 0.74% | 8.19% | yes |  |
| B2 | 28 | `{"calibration": 200, "combine": "top2", "fixed_rank": true, "fleet": true, "k": 32, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 90}` | 16.95% | 1.30% | 6.15% | yes |  |
| B2 | 29 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "fleet": true, "k": 32, "localized": true, "match": true, "method": "B2", "noise": true, "physics": true, "window": 90}` | 1.70% | 0.00% | 1.49% | yes |  |
| B2 | 30 | `{"combine": "max", "fixed_rank": true, "fleet": true, "k": 32, "localized": true, "match": true, "method": "B2", "noise": true, "per_cell_calibration": {"component_tail": 0.5, "components": 400, "mission_tail": 0.5, "missions": 600}, "physics": true, "window": 90}` | 27.43% | 2.42% | 3.54% | no |  |
| B3 | 1 | `{"calibration": 0, "combine": "mean", "fixed_rank": true, "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 1.38% | 1.30% | 4.28% | yes |  |
| B3 | 2 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 1.38% | 0.56% | 4.28% | yes |  |
| B3 | 3 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 0.88% | 0.56% | 3.54% | yes |  |
| B3 | 4 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 8, "match": false, "method": "B3", "robust": false, "window": 8}` | 16.01% | 0.74% | 4.28% | yes |  |
| B3 | 5 | `{"calibration": 0, "combine": "mean", "fixed_rank": true, "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 1.06% | 1.12% | 4.28% | yes |  |
| B3 | 6 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 1.78% | 1.12% | 3.54% | yes |  |
| B3 | 7 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 0.69% | 0.37% | 3.72% | yes |  |
| B3 | 8 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 20, "match": false, "method": "B3", "robust": false, "window": 20}` | 10.00% | 0.19% | 3.54% | yes |  |
| B3 | 9 | `{"calibration": 0, "combine": "mean", "fixed_rank": true, "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 1.33% | 0.93% | 4.66% | yes |  |
| B3 | 10 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 1.44% | 1.12% | 4.84% | yes |  |
| B3 | 11 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 1.86% | 0.56% | 5.21% | yes |  |
| B3 | 12 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 45, "match": false, "method": "B3", "robust": false, "window": 45}` | 11.04% | 0.74% | 5.40% | yes |  |
| B3 | 13 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 5, "match": false, "method": "B3", "robust": false, "window": 5}` | 0.88% | 0.56% | 4.28% | yes |  |
| B3 | 14 | `{"calibration": 400, "combine": "max", "fixed_rank": true, "k": 5, "match": false, "method": "B3", "robust": false, "window": 5}` | 16.33% | 1.12% | 4.66% | yes |  |
| B3 | 15 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 5, "match": false, "method": "B3", "robust": false, "window": 5}` | 1.38% | 1.12% | 3.91% | yes |  |
| B3 | 16 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 12, "match": false, "method": "B3", "robust": false, "window": 12}` | 0.82% | 0.56% | 3.72% | yes |  |
| B3 | 17 | `{"calibration": 400, "combine": "max", "fixed_rank": true, "k": 12, "match": false, "method": "B3", "robust": false, "window": 12}` | 14.05% | 0.74% | 4.47% | yes |  |
| B3 | 18 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 12, "match": false, "method": "B3", "robust": false, "window": 12}` | 1.30% | 1.30% | 3.91% | yes |  |
| B3 | 19 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 32, "match": false, "method": "B3", "robust": false, "window": 32}` | 1.73% | 0.56% | 4.66% | yes |  |
| B3 | 20 | `{"calibration": 400, "combine": "max", "fixed_rank": true, "k": 32, "match": false, "method": "B3", "robust": false, "window": 32}` | 12.37% | 0.93% | 3.35% | yes |  |
| B3 | 21 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 32, "match": false, "method": "B3", "robust": false, "window": 32}` | 2.26% | 1.68% | 3.91% | no |  |
| B3 | 22 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 65, "match": false, "method": "B3", "robust": false, "window": 65}` | 32.16% | 0.74% | 4.66% | yes |  |
| B3 | 23 | `{"calibration": 400, "combine": "max", "fixed_rank": true, "k": 65, "match": false, "method": "B3", "robust": false, "window": 65}` | 37.46% | 0.93% | 4.66% | yes | yes |
| B3 | 24 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 65, "match": false, "method": "B3", "robust": false, "window": 65}` | 13.91% | 0.93% | 5.03% | yes |  |
| B3 | 25 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 100, "match": false, "method": "B3", "robust": false, "window": 100}` | 31.23% | 0.93% | 5.03% | yes |  |
| B3 | 26 | `{"calibration": 400, "combine": "max", "fixed_rank": true, "k": 100, "match": false, "method": "B3", "robust": false, "window": 100}` | 36.39% | 1.30% | 3.72% | yes |  |
| B3 | 27 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 100, "match": false, "method": "B3", "robust": false, "window": 100}` | 18.17% | 1.12% | 4.84% | yes |  |
| B3 | 28 | `{"calibration": 0, "combine": "max", "fixed_rank": true, "k": 160, "match": false, "method": "B3", "robust": false, "window": 160}` | 27.29% | 0.56% | 5.40% | yes |  |
| B3 | 29 | `{"calibration": 400, "combine": "max", "fixed_rank": true, "k": 160, "match": false, "method": "B3", "robust": false, "window": 160}` | 33.17% | 0.56% | 3.72% | yes |  |
| B3 | 30 | `{"calibration": 0, "combine": "top2", "fixed_rank": true, "k": 160, "match": false, "method": "B3", "robust": false, "window": 160}` | 15.59% | 1.30% | 3.72% | yes |  |
| B3c | 1 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 5, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 5}` | 1.70% | 0.37% | 4.47% | yes |  |
| B3c | 2 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 5, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 5}` | 16.33% | 1.12% | 4.66% | yes |  |
| B3c | 3 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 8, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 8}` | 1.38% | 0.56% | 4.28% | yes |  |
| B3c | 4 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 8, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 8}` | 16.01% | 0.74% | 4.28% | yes |  |
| B3c | 5 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 12, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 12}` | 1.97% | 1.12% | 4.84% | yes |  |
| B3c | 6 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 12, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 12}` | 14.05% | 0.74% | 4.47% | yes |  |
| B3c | 7 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 16, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 16}` | 1.60% | 1.12% | 3.72% | yes |  |
| B3c | 8 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 16, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 16}` | 12.21% | 1.12% | 3.54% | yes |  |
| B3c | 9 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 20, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 20}` | 1.78% | 1.12% | 3.54% | yes |  |
| B3c | 10 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 20, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 20}` | 10.00% | 0.19% | 3.54% | yes |  |
| B3c | 11 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 26, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 26}` | 1.38% | 1.12% | 3.91% | yes |  |
| B3c | 12 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 26, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 26}` | 11.86% | 0.56% | 3.91% | yes |  |
| B3c | 13 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 32, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 32}` | 1.22% | 0.74% | 3.72% | yes |  |
| B3c | 14 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 32, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 32}` | 12.37% | 0.93% | 3.35% | yes |  |
| B3c | 15 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 38, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 38}` | 1.38% | 1.30% | 3.17% | yes |  |
| B3c | 16 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 38, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 38}` | 12.10% | 0.74% | 4.28% | yes |  |
| B3c | 17 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 45, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 45}` | 1.44% | 1.12% | 4.84% | yes |  |
| B3c | 18 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 45, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 45}` | 11.04% | 0.74% | 5.40% | yes |  |
| B3c | 19 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 55, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 55}` | 2.29% | 0.74% | 3.17% | yes |  |
| B3c | 20 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 55, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 55}` | 40.89% | 1.12% | 5.03% | yes | yes |
| B3c | 21 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 65, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 65}` | 2.10% | 1.12% | 3.17% | yes |  |
| B3c | 22 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 65, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 65}` | 37.46% | 0.93% | 4.66% | yes |  |
| B3c | 23 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 80, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 80}` | 1.92% | 0.74% | 4.10% | yes |  |
| B3c | 24 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 80, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 80}` | 35.22% | 0.93% | 3.35% | yes |  |
| B3c | 25 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 100, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 100}` | 1.14% | 0.56% | 3.54% | yes |  |
| B3c | 26 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 100, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 100}` | 36.39% | 1.30% | 3.72% | yes |  |
| B3c | 27 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 125, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 125}` | 1.62% | 0.74% | 3.54% | yes |  |
| B3c | 28 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 125, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 125}` | 33.33% | 1.30% | 2.61% | yes |  |
| B3c | 29 | `{"calibration": 200, "combine": "mean", "fixed_rank": true, "k": 160, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 160}` | 1.20% | 0.74% | 2.98% | yes |  |
| B3c | 30 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 160, "match": false, "method": "B3c", "per_cell_calibration": null, "robust": false, "window": 160}` | 33.17% | 0.56% | 3.72% | yes |  |
| B4 | 1 | `{"drift": 0.35, "fixed_rank": true, "method": "B4", "tau": 120, "window": 20}` | 11.55% | 1.30% | 5.59% | yes |  |
| B4 | 2 | `{"drift": 0.75, "fixed_rank": true, "method": "B4", "tau": 120, "window": 20}` | 10.00% | 1.12% | 3.91% | yes |  |
| B4 | 3 | `{"drift": 1.25, "fixed_rank": true, "method": "B4", "tau": 120, "window": 20}` | 6.54% | 0.93% | 5.59% | yes |  |
| B4 | 4 | `{"drift": 0.35, "fixed_rank": true, "method": "B4", "tau": 300, "window": 30}` | 7.93% | 1.12% | 8.01% | yes |  |
| B4 | 5 | `{"drift": 0.75, "fixed_rank": true, "method": "B4", "tau": 300, "window": 30}` | 7.34% | 1.12% | 6.33% | yes |  |
| B4 | 6 | `{"drift": 1.25, "fixed_rank": true, "method": "B4", "tau": 300, "window": 30}` | 5.03% | 1.12% | 5.59% | yes |  |
| B4 | 7 | `{"drift": 0.35, "fixed_rank": true, "method": "B4", "tau": 600, "window": 45}` | 10.45% | 1.30% | 7.26% | yes |  |
| B4 | 8 | `{"drift": 0.75, "fixed_rank": true, "method": "B4", "tau": 600, "window": 45}` | 8.19% | 1.12% | 8.75% | yes |  |
| B4 | 9 | `{"drift": 1.25, "fixed_rank": true, "method": "B4", "tau": 600, "window": 45}` | 4.44% | 1.12% | 7.64% | yes |  |
| B4 | 10 | `{"drift": 0.25, "fixed_rank": true, "method": "B4", "tau": 60, "window": 12}` | 13.46% | 1.49% | 7.26% | yes | yes |
| B4 | 11 | `{"drift": 1.0, "fixed_rank": true, "method": "B4", "tau": 60, "window": 12}` | 9.31% | 1.30% | 6.33% | yes |  |
| B4 | 12 | `{"drift": 1.75, "fixed_rank": true, "method": "B4", "tau": 60, "window": 12}` | 4.10% | 1.30% | 6.15% | yes |  |
| B4 | 13 | `{"drift": 0.25, "fixed_rank": true, "method": "B4", "tau": 120, "window": 30}` | 11.49% | 1.49% | 3.91% | yes |  |
| B4 | 14 | `{"drift": 1.0, "fixed_rank": true, "method": "B4", "tau": 120, "window": 30}` | 8.46% | 0.93% | 4.47% | yes |  |
| B4 | 15 | `{"drift": 1.75, "fixed_rank": true, "method": "B4", "tau": 120, "window": 30}` | 4.87% | 0.93% | 7.45% | yes |  |
| B4 | 16 | `{"drift": 0.25, "fixed_rank": true, "method": "B4", "tau": 180, "window": 20}` | 9.15% | 1.30% | 5.59% | yes |  |
| B4 | 17 | `{"drift": 1.0, "fixed_rank": true, "method": "B4", "tau": 180, "window": 20}` | 6.33% | 0.93% | 2.42% | yes |  |
| B4 | 18 | `{"drift": 1.75, "fixed_rank": true, "method": "B4", "tau": 180, "window": 20}` | 3.01% | 0.93% | 5.03% | yes |  |
| B4 | 19 | `{"drift": 0.25, "fixed_rank": true, "method": "B4", "tau": 300, "window": 15}` | 7.45% | 0.93% | 8.38% | yes |  |
| B4 | 20 | `{"drift": 1.0, "fixed_rank": true, "method": "B4", "tau": 300, "window": 15}` | 5.24% | 1.12% | 4.84% | yes |  |
| B4 | 21 | `{"drift": 1.75, "fixed_rank": true, "method": "B4", "tau": 300, "window": 15}` | 2.79% | 1.12% | 4.66% | yes |  |
| B4 | 22 | `{"drift": 0.25, "fixed_rank": true, "method": "B4", "tau": 450, "window": 35}` | 8.89% | 1.30% | 5.40% | yes |  |
| B4 | 23 | `{"drift": 1.0, "fixed_rank": true, "method": "B4", "tau": 450, "window": 35}` | 6.78% | 0.93% | 6.15% | yes |  |
| B4 | 24 | `{"drift": 1.75, "fixed_rank": true, "method": "B4", "tau": 450, "window": 35}` | 3.19% | 0.93% | 7.26% | yes |  |
| B4 | 25 | `{"drift": 0.25, "fixed_rank": true, "method": "B4", "tau": 600, "window": 20}` | 9.39% | 1.30% | 7.45% | yes |  |
| B4 | 26 | `{"drift": 1.0, "fixed_rank": true, "method": "B4", "tau": 600, "window": 20}` | 5.21% | 1.12% | 5.40% | yes |  |
| B4 | 27 | `{"drift": 1.75, "fixed_rank": true, "method": "B4", "tau": 600, "window": 20}` | 2.45% | 0.93% | 7.08% | yes |  |
| B4 | 28 | `{"drift": 0.25, "fixed_rank": true, "method": "B4", "tau": 900, "window": 60}` | 10.08% | 1.30% | 5.59% | yes |  |
| B4 | 29 | `{"drift": 1.0, "fixed_rank": true, "method": "B4", "tau": 900, "window": 60}` | 6.01% | 1.49% | 9.31% | yes |  |
| B4 | 30 | `{"drift": 1.75, "fixed_rank": true, "method": "B4", "tau": 900, "window": 60}` | 3.27% | 1.30% | 9.12% | yes |  |
| B5 | 1 | `{"fixed_rank": true, "method": "B5", "sample_size": 64, "seed": 2026120601, "trees": 64}` | 1.30% | 1.30% | 2.79% | yes |  |
| B5 | 2 | `{"fixed_rank": true, "method": "B5", "sample_size": 64, "seed": 2026120601, "trees": 128}` | 1.84% | 1.86% | 2.98% | no |  |
| B5 | 3 | `{"fixed_rank": true, "method": "B5", "sample_size": 128, "seed": 2026120601, "trees": 64}` | 1.17% | 1.49% | 3.17% | yes |  |
| B5 | 4 | `{"fixed_rank": true, "method": "B5", "sample_size": 128, "seed": 2026120601, "trees": 128}` | 1.14% | 1.30% | 3.17% | yes |  |
| B5 | 5 | `{"fixed_rank": true, "method": "B5", "sample_size": 256, "seed": 2026120601, "trees": 64}` | 1.89% | 1.86% | 2.98% | no |  |
| B5 | 6 | `{"fixed_rank": true, "method": "B5", "sample_size": 256, "seed": 2026120601, "trees": 128}` | 2.15% | 2.23% | 2.98% | no |  |
| B5 | 7 | `{"fixed_rank": true, "method": "B5", "sample_size": 32, "seed": 2026120601, "trees": 48}` | 2.15% | 2.23% | 2.98% | no |  |
| B5 | 8 | `{"fixed_rank": true, "method": "B5", "sample_size": 32, "seed": 2026120601, "trees": 80}` | 2.08% | 2.42% | 2.98% | no |  |
| B5 | 9 | `{"fixed_rank": true, "method": "B5", "sample_size": 32, "seed": 2026120601, "trees": 128}` | 2.45% | 2.61% | 2.98% | no |  |
| B5 | 10 | `{"fixed_rank": true, "method": "B5", "sample_size": 32, "seed": 2026120601, "trees": 192}` | 2.45% | 2.61% | 2.98% | no |  |
| B5 | 11 | `{"fixed_rank": true, "method": "B5", "sample_size": 48, "seed": 2026120601, "trees": 48}` | 2.05% | 2.23% | 2.79% | no |  |
| B5 | 12 | `{"fixed_rank": true, "method": "B5", "sample_size": 48, "seed": 2026120601, "trees": 80}` | 2.13% | 2.42% | 2.98% | no |  |
| B5 | 13 | `{"fixed_rank": true, "method": "B5", "sample_size": 48, "seed": 2026120601, "trees": 128}` | 2.08% | 2.05% | 2.98% | no |  |
| B5 | 14 | `{"fixed_rank": true, "method": "B5", "sample_size": 48, "seed": 2026120601, "trees": 192}` | 1.97% | 2.05% | 2.98% | no |  |
| B5 | 15 | `{"fixed_rank": true, "method": "B5", "sample_size": 96, "seed": 2026120601, "trees": 48}` | 1.70% | 2.05% | 2.98% | no |  |
| B5 | 16 | `{"fixed_rank": true, "method": "B5", "sample_size": 96, "seed": 2026120601, "trees": 80}` | 1.76% | 2.23% | 2.79% | no |  |
| B5 | 17 | `{"fixed_rank": true, "method": "B5", "sample_size": 96, "seed": 2026120601, "trees": 128}` | 1.68% | 1.86% | 2.79% | no |  |
| B5 | 18 | `{"fixed_rank": true, "method": "B5", "sample_size": 96, "seed": 2026120601, "trees": 192}` | 1.49% | 1.68% | 2.79% | no |  |
| B5 | 19 | `{"fixed_rank": true, "method": "B5", "sample_size": 160, "seed": 2026120601, "trees": 48}` | 1.78% | 1.68% | 2.79% | no |  |
| B5 | 20 | `{"fixed_rank": true, "method": "B5", "sample_size": 160, "seed": 2026120601, "trees": 80}` | 2.00% | 2.05% | 2.79% | no |  |
| B5 | 21 | `{"fixed_rank": true, "method": "B5", "sample_size": 160, "seed": 2026120601, "trees": 128}` | 2.21% | 2.23% | 2.79% | no |  |
| B5 | 22 | `{"fixed_rank": true, "method": "B5", "sample_size": 160, "seed": 2026120601, "trees": 192}` | 2.00% | 2.05% | 2.98% | no |  |
| B5 | 23 | `{"fixed_rank": true, "method": "B5", "sample_size": 320, "seed": 2026120601, "trees": 48}` | 1.38% | 1.30% | 2.79% | yes | yes |
| B5 | 24 | `{"fixed_rank": true, "method": "B5", "sample_size": 320, "seed": 2026120601, "trees": 80}` | 1.86% | 1.86% | 2.79% | no |  |
| B5 | 25 | `{"fixed_rank": true, "method": "B5", "sample_size": 320, "seed": 2026120601, "trees": 128}` | 2.15% | 2.23% | 2.98% | no |  |
| B5 | 26 | `{"fixed_rank": true, "method": "B5", "sample_size": 320, "seed": 2026120601, "trees": 192}` | 1.92% | 2.05% | 3.17% | no |  |
| B5 | 27 | `{"fixed_rank": true, "method": "B5", "sample_size": 512, "seed": 2026120601, "trees": 48}` | 1.38% | 1.30% | 2.79% | yes |  |
| B5 | 28 | `{"fixed_rank": true, "method": "B5", "sample_size": 512, "seed": 2026120601, "trees": 80}` | 1.86% | 1.86% | 2.79% | no |  |
| B5 | 29 | `{"fixed_rank": true, "method": "B5", "sample_size": 512, "seed": 2026120601, "trees": 128}` | 2.15% | 2.23% | 2.98% | no |  |
| B5 | 30 | `{"fixed_rank": true, "method": "B5", "sample_size": 512, "seed": 2026120601, "trees": 192}` | 1.92% | 2.05% | 3.17% | no |  |
| No condition matching | 1 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 5, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 5}` | 23.20% | 0.74% | 4.66% | yes |  |
| No condition matching | 2 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 8, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 8}` | 29.56% | 0.74% | 4.47% | yes |  |
| No condition matching | 3 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 12}` | 23.49% | 0.74% | 4.28% | yes |  |
| No condition matching | 4 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 20, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 20}` | 25.01% | 0.56% | 5.59% | yes |  |
| No condition matching | 5 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 32, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 32}` | 31.47% | 0.56% | 5.96% | yes |  |
| No condition matching | 6 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 45, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 45}` | 24.90% | 0.19% | 4.28% | yes |  |
| No condition matching | 7 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 65, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 65}` | 37.59% | 1.30% | 5.21% | yes |  |
| No condition matching | 8 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 100, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 100}` | 39.27% | 1.30% | 4.28% | yes | yes |
| No condition matching | 9 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 160, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 160}` | 38.18% | 0.93% | 4.47% | yes |  |
| No physics features | 1 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 20, "localized": true, "match": true, "method": "D1", "noise": false, "physics": false, "window": 115}` | 18.60% | 0.56% | 4.47% | yes | yes |
| No retrieval | 1 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 20, "localized": true, "match": true, "method": "D1", "noise": true, "physics": true, "physics_only": true, "window": 115}` | 22.32% | 0.56% | 3.54% | yes | yes |

### Selected configurations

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

### Original arm

| Method | TPR 1% | TPR 5% | Matched TPR | pAUROC ≤2% | Selection FPR 1% / 5% | Fit FPR 1% / 5% | Configs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| D1 | 47.60% | 68.76% | 0.00% | 0.588 | 3.67% / 7.33% | 4.67% / 9.50% | 30 |
| B1 | 0.00% | 0.00% | 0.00% | 0.500 | 0.00% / 0.00% | 0.00% / 0.00% | 1 |
| B2 | 0.00% | 36.38% | 0.00% | 0.513 | 0.00% / 10.00% | 0.00% / 9.17% | 9 |
| B3 | 1.31% | 67.62% | 1.00% | 0.555 | 1.33% / 3.33% | 0.83% / 4.33% | 12 |
| B4 | 15.40% | 19.52% | 4.40% | 0.517 | 5.00% / 7.17% | 0.67% / 2.17% | 9 |
| B5 | 2.21% | 4.50% | 2.98% | 0.507 | 0.83% / 2.00% | 3.83% / 7.67% | 6 |

### Clamp and A2 audit

`{"cooling_curve_imitation": {"clamp_affected": 609, "clamp_by_channel": {"T": 609}, "clamp_only": 0, "copies": 5274, "restored_by_channel": {}, "substantive": 0}, "partial_cv_current_hold": {"clamp_affected": 609, "clamp_by_channel": {"T": 609}, "clamp_only": 609, "copies": 5274, "restored_by_channel": {"T": 609}, "substantive": 0}, "replay_rest_healthy": {"clamp_affected": 588, "clamp_by_channel": {"T": 588}, "clamp_only": 0, "copies": 5274, "restored_by_channel": {}, "substantive": 0}, "stealth_voltage_noise": {"clamp_affected": 609, "clamp_by_channel": {"T": 609}, "clamp_only": 609, "copies": 5274, "restored_by_channel": {"T": 609}, "substantive": 0}, "temp_elevation_injection": {"clamp_affected": 609, "clamp_by_channel": {"T": 609}, "clamp_only": 0, "copies": 5274, "restored_by_channel": {}, "substantive": 0}, "temp_suppress_bias": {"clamp_affected": 609, "clamp_by_channel": {"T": 609}, "clamp_only": 0, "copies": 5274, "restored_by_channel": {}, "substantive": 0}, "time_shift_charge": {"clamp_affected": 609, "clamp_by_channel": {"T": 609}, "clamp_only": 609, "copies": 5274, "restored_by_channel": {"T": 609}, "substantive": 0}}`

### Per-family and per-channel TPR

Entries give 1% / 5% nominal threshold TPR.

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


## A10 configuration log

DEV, development; not confirmatory

A10 varies matching and neighbour count from round-2 D1.

### A10 D1

| Run | Parameters | TPR 1% | FPR 1% | FPR 5% | Eligible | Reported |
| ---: | --- | ---: | ---: | ---: | --- | --- |
| 61 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 20, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 37.38% | 1.49% | 4.47% | yes |  |
| 62 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 8, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 25.17% | 0.37% | 2.79% | yes |  |
| 63 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 27.16% | 0.37% | 4.47% | yes |  |
| 64 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 16, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 34.93% | 1.30% | 5.59% | yes |  |
| 65 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 24, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 30.17% | 0.37% | 5.21% | yes |  |
| 66 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 28, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 28.54% | 0.74% | 4.84% | yes |  |
| 67 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 32, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 33.25% | 0.74% | 4.66% | yes |  |
| 68 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 40, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 36.95% | 0.74% | 3.91% | yes |  |
| 69 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 55, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 38.18% | 0.93% | 5.77% | yes | yes |
| 70 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 80, "localized": true, "match": true, "matching": "leave_channel_out", "method": "D1", "noise": true, "physics": true, "window": 115}` | 41.39% | 1.86% | 4.47% | no |  |

### No condition matching

| Run | Parameters | TPR 1% | FPR 1% | FPR 5% | Eligible | Reported |
| ---: | --- | ---: | ---: | ---: | --- | --- |
| 1 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 5, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 5}` | 23.20% | 0.74% | 4.66% | yes |  |
| 2 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 8, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 8}` | 29.56% | 0.74% | 4.47% | yes |  |
| 3 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 12, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 12}` | 23.49% | 0.74% | 4.28% | yes |  |
| 4 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 20, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 20}` | 25.01% | 0.56% | 5.59% | yes |  |
| 5 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 32, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 32}` | 31.47% | 0.56% | 5.96% | yes |  |
| 6 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 45, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 45}` | 24.90% | 0.19% | 4.28% | yes |  |
| 7 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 65, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 65}` | 37.59% | 1.30% | 5.21% | yes |  |
| 8 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 100, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 100}` | 39.27% | 1.30% | 4.28% | yes | yes |
| 9 | `{"calibration": 200, "combine": "max", "fixed_rank": true, "k": 160, "localized": true, "match": false, "method": "D1", "noise": true, "physics": true, "window": 160}` | 38.18% | 0.93% | 4.47% | yes |  |
