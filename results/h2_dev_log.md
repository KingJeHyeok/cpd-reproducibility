# H2 tuning log

**DEV, development; not confirmatory**

Each row uses a threshold from the two held-out ambient captures and pooled TPR on the eight DEV masquerades. The first configuration wins ties. The fabrication captures are evaluated after selection. Ablations count toward P's budget and are excluded from full-method selection.

P0 used a 0.25-second freshness limit with 0, 0.1 and 0.5 s ridge inputs. One discovered three-signal group had fewer than 30 complete, varying fit rows per predictor. No threshold or attack score was produced. P1–P3 use P1b's 1-second freshness limit, which supports the group.

| Method | # | Stage | Configuration | Threshold | Cal. FPR | Masq. TPR |
|---|---:|---|---|---:|---:|---:|
| P | 1 | P1 complete-link | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 480.45865 | 0.98% | 18.65% (36/193) |
| P | 2 | P1 complete-link | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "temporal_weight": 1.0, "top": 3}` | 339.93852 | 0.98% | 2.07% (4/193) |
| P | 3 | P1 complete-link | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 329.29567 | 0.98% | 52.33% (101/193) |
| P | 4 | P1 complete-link | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 447.98757 | 0.98% | 8.81% (17/193) |
| P | 5 | P2 cross-ID evidence | `{"alpha": 0.001, "group_mode": "cross_id", "lags": [0, 1, 5], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 321.93067 | 0.98% | 29.53% (57/193) |
| P | 6 | P2 cross-ID evidence | `{"alpha": 0.001, "group_mode": "cross_id", "lags": [0, 1, 5], "scale_q": 0.95, "temporal_weight": 1.0, "top": 3}` | 199.32945 | 0.98% | 0.52% (1/193) |
| P | 7 | P2 cross-ID evidence | `{"alpha": 0.001, "group_mode": "cross_id", "lags": [0, 1, 5], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 231.47455 | 0.86% | 29.53% (57/193) |
| P | 8 | P2 cross-ID evidence | `{"alpha": 0.001, "group_mode": "cross_id", "lags": [0, 1], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 352.05644 | 0.98% | 29.53% (57/193) |
| P | 9 | P3 fit scaling and ridge | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.9, "temporal_weight": 0.35, "top": 1}` | 403.66773 | 0.98% | 52.33% (101/193) |
| P | 10 | P3 fit scaling and ridge | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.99, "temporal_weight": 0.35, "top": 1}` | 251.14819 | 0.73% | 29.53% (57/193) |
| P | 11 | P3 fit scaling and ridge | `{"alpha": 0.01, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 352.88719 | 0.98% | 0.52% (1/193) |
| P | 12 | P3 fit scaling and ridge | `{"alpha": 0.0001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 312.16411 | 0.98% | 52.33% (101/193) |
| P | 13 | Ablation no lags | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 321.9327 | 0.86% | 52.33% (101/193) |
| P | 14 | Ablation no temporal | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "temporal_weight": 0.0, "top": 1}` | 251.14819 | 0.73% | 52.33% (101/193) |
| P | 15 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 1, "temporal_weight": 0.35, "top": 1}` | 0.26012848 | 0.12% | 0.00% (0/193) |
| P | 16 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 2, "temporal_weight": 0.35, "top": 1}` | 5.7246426 | 0.00% | 0.00% (0/193) |
| P | 17 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 3, "temporal_weight": 0.35, "top": 1}` | 40.202025 | 0.86% | 0.00% (0/193) |
| P | 18 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 4, "temporal_weight": 0.35, "top": 1}` | 30.476828 | 0.61% | 52.85% (102/193) |
| P | 19 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 5, "temporal_weight": 0.35, "top": 1}` | 26.864154 | 0.98% | 0.00% (0/193) |
| P | 20 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 6, "temporal_weight": 0.35, "top": 1}` | 2.5032042 | 0.98% | 0.00% (0/193) |
| P | 21 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 7, "temporal_weight": 0.35, "top": 1}` | 122.48191 | 0.00% | 0.00% (0/193) |
| P | 22 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 8, "temporal_weight": 0.35, "top": 1}` | 5.8834542 | 0.98% | 0.00% (0/193) |
| P | 23 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 9, "temporal_weight": 0.35, "top": 1}` | 5.2845771 | 0.98% | 0.00% (0/193) |
| P | 24 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 10, "temporal_weight": 0.35, "top": 1}` | 7.0796979 | 0.98% | 0.00% (0/193) |
| P | 25 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 11, "temporal_weight": 0.35, "top": 1}` | 121.99448 | 0.86% | 0.00% (0/193) |
| P | 26 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 12, "temporal_weight": 0.35, "top": 1}` | 0.15382281 | 0.00% | 0.00% (0/193) |
| P | 27 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 13, "temporal_weight": 0.35, "top": 1}` | 3.4987567 | 0.98% | 23.32% (45/193) |
| P | 28 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 14, "temporal_weight": 0.35, "top": 1}` | 62.990878 | 0.98% | 11.92% (23/193) |
| P | 29 | Ablation single group | `{"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "scale_q": 0.95, "single_group": 15, "temporal_weight": 0.35, "top": 1}` | 1.133749 | 0.98% | 2.07% (4/193) |
| C1 | 1 | Timing limits | `{"tail": 0.01, "top": 1, "use_center": true}` | 57.366515 | 0.98% | 0.52% (1/193) |
| C1 | 2 | Timing limits | `{"tail": 0.01, "top": 3, "use_center": false}` | 38.525789 | 0.98% | 0.00% (0/193) |
| C1 | 3 | Timing limits | `{"tail": 0.05, "top": 1, "use_center": true}` | 70.611542 | 0.98% | 0.52% (1/193) |
| C1 | 4 | Timing limits | `{"tail": 0.05, "top": 3, "use_center": false}` | 45.731454 | 0.98% | 0.00% (0/193) |
| C1 | 5 | Timing limits | `{"tail": 0.0, "top": 1, "use_center": true}` | 5.3421852 | 0.98% | 12.44% (24/193) |
| C1 | 6 | Timing limits | `{"tail": 0.0, "top": 3, "use_center": false}` | 2.3093936 | 0.98% | 8.81% (17/193) |
| C2 | 1 | Range and rate limits | `{"rate_weight": 1.0, "tail": 0.0, "top": 1}` | 292 | 0.49% | 0.00% (0/193) |
| C2 | 2 | Range and rate limits | `{"rate_weight": 0.5, "tail": 0.0, "top": 3}` | 127.66667 | 0.61% | 0.00% (0/193) |
| C2 | 3 | Range and rate limits | `{"rate_weight": 1.0, "tail": 0.005, "top": 1}` | 292 | 0.61% | 0.00% (0/193) |
| C2 | 4 | Range and rate limits | `{"rate_weight": 0.5, "tail": 0.005, "top": 3}` | 127.66667 | 0.73% | 0.00% (0/193) |
| C2 | 5 | Range and rate limits | `{"rate_weight": 1.0, "tail": 0.025, "top": 1}` | 1.3471305e+12 | 0.49% | 0.00% (0/193) |
| C2 | 6 | Range and rate limits | `{"rate_weight": 0.5, "tail": 0.025, "top": 3}` | 4.4904348e+11 | 0.61% | 0.00% (0/193) |
| C3 | 1 | Isolation Forest | `{"features": "payload", "sample_size": 128, "seed": 2026120603, "trees": 64}` | 0.50116578 | 0.98% | 0.00% (0/193) |
| C3 | 2 | Isolation Forest | `{"features": "payload", "sample_size": 256, "seed": 2026120603, "trees": 96}` | 0.53395119 | 0.98% | 0.00% (0/193) |
| C3 | 3 | Isolation Forest | `{"features": "payload", "sample_size": 512, "seed": 2026120603, "trees": 128}` | 0.49530685 | 0.98% | 0.00% (0/193) |
| C3 | 4 | Isolation Forest | `{"features": "mixed", "sample_size": 128, "seed": 2026120603, "trees": 64}` | 0.51999529 | 0.98% | 0.00% (0/193) |
| C3 | 5 | Isolation Forest | `{"features": "mixed", "sample_size": 256, "seed": 2026120603, "trees": 96}` | 0.50968792 | 0.98% | 0.00% (0/193) |
| C3 | 6 | Isolation Forest | `{"features": "mixed", "sample_size": 512, "seed": 2026120603, "trees": 128}` | 0.50995849 | 0.98% | 0.00% (0/193) |

Frozen full configurations P #3, C1 #5, C2 #1, C3 #1.

## Round 2

**DEV, development; not confirmatory**

Clean fit discovery found 305 eligible discrete signals and 107 targets with recurrent predictive associations. The P grid crosses two minimum association gains, cross-ID or unrestricted predictors, two persistence levels and three fusion settings. C1 varies timing tails and pooling, C2 varies envelope tails, rate weights and pooling, and C3 varies feature sets, subsample size and forest size. Cumulative numbering includes P0.

| Method | Cumulative # | Stage | Configuration | Threshold | Cal. FPR | Masq. TPR |
|---|---:|---|---|---:|---:|---:|
| P | 31 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1.1265675 | 0.86% | 52.33% (101/193) |
| P | 32 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 0.5, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 33 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "sum", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1.7626829 | 0.98% | 7.77% (15/193) |
| P | 34 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.55, "persistence": 7, "smoothing_alpha": 0.5}` | 1.1265675 | 0.86% | 52.33% (101/193) |
| P | 35 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 0.5, "fusion": "max", "minimum_gain": 0.55, "persistence": 7, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 36 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "sum", "minimum_gain": 0.55, "persistence": 7, "smoothing_alpha": 0.5}` | 1.7626829 | 0.98% | 6.22% (12/193) |
| P | 37 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 38 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 0.5, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 39 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 1.0, "fusion": "sum", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1.9479752 | 0.98% | 11.40% (22/193) |
| P | 40 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.55, "persistence": 7, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 41 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 0.5, "fusion": "max", "minimum_gain": 0.55, "persistence": 7, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 42 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 1.0, "fusion": "sum", "minimum_gain": 0.55, "persistence": 7, "smoothing_alpha": 0.5}` | 1.8604163 | 0.98% | 11.40% (22/193) |
| P | 43 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.85, "persistence": 3, "smoothing_alpha": 0.5}` | 1.1487841 | 0.86% | 52.33% (101/193) |
| P | 44 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 0.5, "fusion": "max", "minimum_gain": 0.85, "persistence": 3, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 45 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "sum", "minimum_gain": 0.85, "persistence": 3, "smoothing_alpha": 0.5}` | 1.5068564 | 0.98% | 23.32% (45/193) |
| P | 46 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.85, "persistence": 7, "smoothing_alpha": 0.5}` | 1.4086474 | 0.98% | 50.78% (98/193) |
| P | 47 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 0.5, "fusion": "max", "minimum_gain": 0.85, "persistence": 7, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 48 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "sum", "minimum_gain": 0.85, "persistence": 7, "smoothing_alpha": 0.5}` | 1.6586224 | 0.98% | 21.24% (41/193) |
| P | 49 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.85, "persistence": 3, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 50 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 0.5, "fusion": "max", "minimum_gain": 0.85, "persistence": 3, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 51 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 1.0, "fusion": "sum", "minimum_gain": 0.85, "persistence": 3, "smoothing_alpha": 0.5}` | 1.9479752 | 0.98% | 11.40% (22/193) |
| P | 52 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.85, "persistence": 7, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 53 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 0.5, "fusion": "max", "minimum_gain": 0.85, "persistence": 7, "smoothing_alpha": 0.5}` | 1 | 0.98% | 52.33% (101/193) |
| P | 54 | Discrete discovery and fusion | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": false, "discrete_weight": 1.0, "fusion": "sum", "minimum_gain": 0.85, "persistence": 7, "smoothing_alpha": 0.5}` | 1.8604163 | 0.98% | 11.40% (22/193) |
| P | 55 | Ablation | `{"component": "continuous", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 329.29567 | 0.98% | 52.33% (101/193) |
| P | 56 | Ablation | `{"component": "discrete", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_weight": 1.0, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 9.1093038 | 0.49% | 30.05% (58/193) |
| C1 | 7 | Timing tail and pooling | `{"tail": 0.001, "top": 1, "use_center": true}` | 20.296534 | 0.98% | 0.52% (1/193) |
| C1 | 8 | Timing tail and pooling | `{"tail": 0.001, "top": 1, "use_center": false}` | 20.296534 | 0.98% | 0.52% (1/193) |
| C1 | 9 | Timing tail and pooling | `{"tail": 0.001, "top": 3, "use_center": true}` | 17.314037 | 0.98% | 0.52% (1/193) |
| C1 | 10 | Timing tail and pooling | `{"tail": 0.001, "top": 3, "use_center": false}` | 17.314037 | 0.98% | 0.52% (1/193) |
| C1 | 11 | Timing tail and pooling | `{"tail": 0.001, "top": 8, "use_center": true}` | 9.8700799 | 0.98% | 0.52% (1/193) |
| C1 | 12 | Timing tail and pooling | `{"tail": 0.001, "top": 8, "use_center": false}` | 9.8700799 | 0.98% | 0.52% (1/193) |
| C1 | 13 | Timing tail and pooling | `{"tail": 0.003, "top": 1, "use_center": true}` | 31.939602 | 0.98% | 0.52% (1/193) |
| C1 | 14 | Timing tail and pooling | `{"tail": 0.003, "top": 1, "use_center": false}` | 31.939602 | 0.98% | 0.52% (1/193) |
| C1 | 15 | Timing tail and pooling | `{"tail": 0.003, "top": 3, "use_center": true}` | 19.500217 | 0.98% | 0.52% (1/193) |
| C1 | 16 | Timing tail and pooling | `{"tail": 0.003, "top": 3, "use_center": false}` | 19.500217 | 0.98% | 0.52% (1/193) |
| C1 | 17 | Timing tail and pooling | `{"tail": 0.003, "top": 8, "use_center": true}` | 13.06272 | 0.98% | 0.00% (0/193) |
| C1 | 18 | Timing tail and pooling | `{"tail": 0.003, "top": 8, "use_center": false}` | 13.06272 | 0.98% | 0.00% (0/193) |
| C1 | 19 | Timing tail and pooling | `{"tail": 0.005, "top": 1, "use_center": true}` | 36.203008 | 0.98% | 0.52% (1/193) |
| C1 | 20 | Timing tail and pooling | `{"tail": 0.005, "top": 1, "use_center": false}` | 36.203008 | 0.98% | 0.52% (1/193) |
| C1 | 21 | Timing tail and pooling | `{"tail": 0.005, "top": 3, "use_center": true}` | 29.219007 | 0.98% | 0.52% (1/193) |
| C1 | 22 | Timing tail and pooling | `{"tail": 0.005, "top": 3, "use_center": false}` | 29.219007 | 0.98% | 0.52% (1/193) |
| C1 | 23 | Timing tail and pooling | `{"tail": 0.005, "top": 8, "use_center": true}` | 18.057343 | 0.98% | 0.00% (0/193) |
| C1 | 24 | Timing tail and pooling | `{"tail": 0.005, "top": 8, "use_center": false}` | 18.057343 | 0.98% | 0.00% (0/193) |
| C1 | 25 | Timing tail and pooling | `{"tail": 0.02, "top": 1, "use_center": true}` | 64.324542 | 0.98% | 0.52% (1/193) |
| C1 | 26 | Timing tail and pooling | `{"tail": 0.02, "top": 1, "use_center": false}` | 64.324542 | 0.98% | 0.52% (1/193) |
| C1 | 27 | Timing tail and pooling | `{"tail": 0.02, "top": 3, "use_center": true}` | 41.236188 | 0.98% | 0.00% (0/193) |
| C1 | 28 | Timing tail and pooling | `{"tail": 0.02, "top": 3, "use_center": false}` | 41.236188 | 0.98% | 0.00% (0/193) |
| C1 | 29 | Timing tail and pooling | `{"tail": 0.02, "top": 8, "use_center": true}` | 38.133593 | 0.98% | 0.00% (0/193) |
| C1 | 30 | Timing tail and pooling | `{"tail": 0.02, "top": 8, "use_center": false}` | 38.133593 | 0.98% | 0.00% (0/193) |
| C2 | 7 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.0, "top": 1}` | 292 | 0.49% | 0.00% (0/193) |
| C2 | 8 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.0, "top": 1}` | 292 | 0.49% | 0.00% (0/193) |
| C2 | 9 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.0, "top": 3}` | 127.66667 | 0.61% | 0.00% (0/193) |
| C2 | 10 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.0, "top": 3}` | 127.66667 | 0.61% | 0.00% (0/193) |
| C2 | 11 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.0, "top": 8}` | 52.25 | 0.61% | 0.00% (0/193) |
| C2 | 12 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.0, "top": 8}` | 52.313859 | 0.98% | 0.00% (0/193) |
| C2 | 13 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.001, "top": 1}` | 292 | 0.61% | 0.00% (0/193) |
| C2 | 14 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.001, "top": 1}` | 292 | 0.61% | 0.00% (0/193) |
| C2 | 15 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.001, "top": 3}` | 127.66667 | 0.73% | 0.00% (0/193) |
| C2 | 16 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.001, "top": 3}` | 127.66667 | 0.73% | 0.00% (0/193) |
| C2 | 17 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.001, "top": 8}` | 52.25 | 0.86% | 0.00% (0/193) |
| C2 | 18 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.001, "top": 8}` | 54.629153 | 0.98% | 0.00% (0/193) |
| C2 | 19 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.01, "top": 1}` | 6.3735059e+11 | 0.49% | 0.00% (0/193) |
| C2 | 20 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.01, "top": 1}` | 6.3735059e+11 | 0.49% | 0.00% (0/193) |
| C2 | 21 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.01, "top": 3}` | 2.124502e+11 | 0.98% | 0.00% (0/193) |
| C2 | 22 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.01, "top": 3}` | 2.124502e+11 | 0.98% | 0.00% (0/193) |
| C2 | 23 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.01, "top": 8}` | 7.9668823e+10 | 0.98% | 0.00% (0/193) |
| C2 | 24 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.01, "top": 8}` | 7.9668823e+10 | 0.98% | 0.00% (0/193) |
| C2 | 25 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.05, "top": 1}` | 1.3471305e+12 | 0.49% | 0.00% (0/193) |
| C2 | 26 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.05, "top": 1}` | 1.3471305e+12 | 0.49% | 0.00% (0/193) |
| C2 | 27 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.05, "top": 3}` | 4.4904348e+11 | 0.61% | 0.00% (0/193) |
| C2 | 28 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.05, "top": 3}` | 4.4904348e+11 | 0.98% | 0.00% (0/193) |
| C2 | 29 | Range and rate pooling | `{"rate_weight": 0.0, "tail": 0.05, "top": 8}` | 1.6839131e+11 | 0.98% | 0.00% (0/193) |
| C2 | 30 | Range and rate pooling | `{"rate_weight": 2.0, "tail": 0.05, "top": 8}` | 1.6839131e+11 | 0.98% | 0.00% (0/193) |
| C3 | 7 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 64, "seed": 2026120603, "trees": 32}` | 0.51454581 | 0.98% | 0.52% (1/193) |
| C3 | 8 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 64, "seed": 2026120603, "trees": 80}` | 0.52026091 | 0.98% | 0.00% (0/193) |
| C3 | 9 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 64, "seed": 2026120603, "trees": 160}` | 0.50220335 | 0.98% | 0.00% (0/193) |
| C3 | 10 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 128, "seed": 2026120603, "trees": 32}` | 0.50512607 | 0.98% | 0.00% (0/193) |
| C3 | 11 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 128, "seed": 2026120603, "trees": 80}` | 0.50244504 | 0.98% | 0.00% (0/193) |
| C3 | 12 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 128, "seed": 2026120603, "trees": 160}` | 0.51426681 | 0.98% | 0.00% (0/193) |
| C3 | 13 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 256, "seed": 2026120603, "trees": 32}` | 0.5130362 | 0.98% | 0.00% (0/193) |
| C3 | 14 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 256, "seed": 2026120603, "trees": 80}` | 0.52935886 | 0.98% | 0.00% (0/193) |
| C3 | 15 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 256, "seed": 2026120603, "trees": 160}` | 0.52014506 | 0.98% | 0.00% (0/193) |
| C3 | 16 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 512, "seed": 2026120603, "trees": 32}` | 0.49076421 | 0.98% | 0.00% (0/193) |
| C3 | 17 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 512, "seed": 2026120603, "trees": 80}` | 0.49097753 | 0.98% | 0.00% (0/193) |
| C3 | 18 | Isolation Forest size and depth | `{"features": "payload", "sample_size": 512, "seed": 2026120603, "trees": 160}` | 0.49451437 | 0.98% | 0.00% (0/193) |
| C3 | 19 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 64, "seed": 2026120603, "trees": 32}` | 0.54845193 | 0.98% | 0.00% (0/193) |
| C3 | 20 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 64, "seed": 2026120603, "trees": 80}` | 0.54152915 | 0.98% | 0.00% (0/193) |
| C3 | 21 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 64, "seed": 2026120603, "trees": 160}` | 0.52817551 | 0.98% | 0.00% (0/193) |
| C3 | 22 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 128, "seed": 2026120603, "trees": 32}` | 0.53236168 | 0.98% | 0.00% (0/193) |
| C3 | 23 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 128, "seed": 2026120603, "trees": 80}` | 0.53512567 | 0.98% | 0.00% (0/193) |
| C3 | 24 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 128, "seed": 2026120603, "trees": 160}` | 0.52918249 | 0.98% | 0.00% (0/193) |
| C3 | 25 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 256, "seed": 2026120603, "trees": 32}` | 0.51745462 | 0.98% | 0.00% (0/193) |
| C3 | 26 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 256, "seed": 2026120603, "trees": 80}` | 0.51282065 | 0.98% | 0.00% (0/193) |
| C3 | 27 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 256, "seed": 2026120603, "trees": 160}` | 0.51568933 | 0.98% | 0.00% (0/193) |
| C3 | 28 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 512, "seed": 2026120603, "trees": 32}` | 0.5006108 | 0.98% | 0.00% (0/193) |
| C3 | 29 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 512, "seed": 2026120603, "trees": 80}` | 0.49559891 | 0.98% | 0.00% (0/193) |
| C3 | 30 | Isolation Forest size and depth | `{"features": "mixed", "sample_size": 512, "seed": 2026120603, "trees": 160}` | 0.5121386 | 0.98% | 0.00% (0/193) |

Selected full configurations P #31, C1 #5, C2 #1, C3 #7. The serialized round-2 scorers matched the DEV batch scores and threshold decisions.

### Round 2 tail allocation

The initial full scores lost the discrete-only detections when recalibrated together. Four additional max-fusion configurations scale the scores using different empirical allocations of the total ambient allowance. The fused score still uses one pooled 1% threshold.

| Method | Cumulative # | Stage | Configuration | Threshold | Cal. FPR | Masq. TPR |
|---|---:|---|---|---:|---:|---:|
| P | 57 | Calibration tail allocation | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_tail_allocation": 2, "discrete_weight": 1.1622067586663594, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1.3093043 | 0.73% | 43.52% (84/193) |
| P | 58 | Calibration tail allocation | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_tail_allocation": 4, "discrete_weight": 1.457388245425243, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1.4573882 | 0.98% | 47.67% (92/193) |
| P | 59 | Calibration tail allocation | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_tail_allocation": 5, "discrete_weight": 1.6116691205259996, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1.6116691 | 0.86% | 30.05% (58/193) |
| P | 60 | Calibration tail allocation | `{"component": "full", "continuous": {"alpha": 0.001, "group_mode": "all_pairs", "lags": [0, 1, 5], "method": "P", "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}, "cross_id_only": true, "discrete_tail_allocation": 6, "discrete_weight": 1.6353128267967072, "fusion": "max", "minimum_gain": 0.55, "persistence": 3, "smoothing_alpha": 0.5}` | 1.6353128 | 0.73% | 30.05% (58/193) |

Final round-2 selection P #31. The tail-allocation settings share the same discrete and continuous fits as the ablations.

## Pre-freeze review

**DEV, development; not confirmatory**

[amendment, pre-freeze review, DEV only, TEST unopened] Log the separate C2 and C4 budgets and the fixed F evaluation.

- C2. Give each signal its own ambient exceedance calibration before aggregation.
- C4. Test how much detection is possible from each signal's own history.
- F. Measure the complementary physical and timing evidence at one ambient FPR.

| Method | Cumulative # | Configuration | Threshold | Cal. FPR | Masq. k/8 | Masq. TPR | Masq. negative-window FPR |
|---|---:|---|---:|---:|---:|---:|---:|
| C2 | 31 | `{"context": "absolute", "rate_weight": 0.0, "tail": 0.0}` | 0.998138958 | 0.62% | 8/8 | 100.00% (193/193) | 99.54% |
| C2 | 32 | `{"context": "absolute", "rate_weight": 0.5, "tail": 0.0}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 99.54% |
| C2 | 33 | `{"context": "absolute", "rate_weight": 1.0, "tail": 0.0}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 99.54% |
| C2 | 34 | `{"context": "absolute", "rate_weight": 2.0, "tail": 0.0}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 99.54% |
| C2 | 35 | `{"context": "absolute", "rate_weight": 0.0, "tail": 0.005}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 99.54% |
| C2 | 36 | `{"context": "absolute", "rate_weight": 0.5, "tail": 0.005}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 99.54% |
| C2 | 37 | `{"context": "absolute", "rate_weight": 1.0, "tail": 0.005}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 99.54% |
| C2 | 38 | `{"context": "absolute", "rate_weight": 2.0, "tail": 0.005}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 99.54% |
| C2 | 39 | `{"context": "absolute", "rate_weight": 0.0, "tail": 0.025}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 40 | `{"context": "absolute", "rate_weight": 0.5, "tail": 0.025}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 41 | `{"context": "absolute", "rate_weight": 1.0, "tail": 0.025}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 42 | `{"context": "absolute", "rate_weight": 2.0, "tail": 0.025}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 43 | `{"context": "absolute", "rate_weight": 0.0, "tail": 0.05}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 44 | `{"context": "absolute", "rate_weight": 0.5, "tail": 0.05}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 45 | `{"context": "absolute", "rate_weight": 1.0, "tail": 0.05}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 46 | `{"context": "absolute", "rate_weight": 2.0, "tail": 0.05}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 47 | `{"context": "absolute", "rate_weight": 0.0, "tail": 0.1}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 48 | `{"context": "absolute", "rate_weight": 0.5, "tail": 0.1}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 49 | `{"context": "absolute", "rate_weight": 1.0, "tail": 0.1}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 50 | `{"context": "absolute", "rate_weight": 2.0, "tail": 0.1}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 51 | `{"context": "absolute", "rate_weight": 0.0, "tail": 0.2}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 52 | `{"context": "absolute", "rate_weight": 0.5, "tail": 0.2}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 53 | `{"context": "absolute", "rate_weight": 1.0, "tail": 0.2}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 54 | `{"context": "absolute", "rate_weight": 2.0, "tail": 0.2}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 100.00% |
| C2 | 55 | `{"context": "first", "rate_weight": 1.0, "tail": 0.005}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 99.54% |
| C2 | 56 | `{"context": "first", "rate_weight": 1.0, "tail": 0.05}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 99.08% |
| C2 | 57 | `{"context": "previous", "rate_weight": 1.0, "tail": 0.005}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 98.16% |
| C2 | 58 | `{"context": "previous", "rate_weight": 1.0, "tail": 0.05}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 98.16% |
| C2 | 59 | `{"context": "window", "rate_weight": 1.0, "tail": 0.005}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 98.62% |
| C2 | 60 | `{"context": "window", "rate_weight": 1.0, "tail": 0.05}` | 0.998759305 | 0.00% | 8/8 | 100.00% (193/193) | 98.62% |
| C4 | 1 | `{"alpha": 0.001, "lags": [1], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 2580.3377 | 0.73% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 2 | `{"alpha": 0.001, "lags": [1], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 2685.35971 | 0.24% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 3 | `{"alpha": 0.001, "lags": [1], "scale_q": 0.99, "temporal_weight": 0.35, "top": 1}` | 2149.1862 | 0.98% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 4 | `{"alpha": 0.001, "lags": [1], "scale_q": 0.99, "temporal_weight": 1.0, "top": 1}` | 2685.35971 | 0.24% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 5 | `{"alpha": 0.01, "lags": [1], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 2557.34459 | 0.73% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 6 | `{"alpha": 0.01, "lags": [1], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 2685.35971 | 0.24% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 7 | `{"alpha": 0.01, "lags": [1], "scale_q": 0.99, "temporal_weight": 0.35, "top": 1}` | 2149.10623 | 0.98% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 8 | `{"alpha": 0.01, "lags": [1], "scale_q": 0.99, "temporal_weight": 1.0, "top": 1}` | 2685.35971 | 0.24% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 9 | `{"alpha": 0.001, "lags": [1, 5], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 2586.48851 | 0.61% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 10 | `{"alpha": 0.001, "lags": [1, 5], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 2683.86974 | 0.12% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 11 | `{"alpha": 0.001, "lags": [1, 5], "scale_q": 0.99, "temporal_weight": 0.35, "top": 1}` | 2586.48851 | 0.61% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 12 | `{"alpha": 0.001, "lags": [1, 5], "scale_q": 0.99, "temporal_weight": 1.0, "top": 1}` | 2683.86974 | 0.12% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 13 | `{"alpha": 0.01, "lags": [1, 5], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 2574.08316 | 0.61% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 14 | `{"alpha": 0.01, "lags": [1, 5], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 2683.86974 | 0.12% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 15 | `{"alpha": 0.01, "lags": [1, 5], "scale_q": 0.99, "temporal_weight": 0.35, "top": 1}` | 2574.08316 | 0.61% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 16 | `{"alpha": 0.01, "lags": [1, 5], "scale_q": 0.99, "temporal_weight": 1.0, "top": 1}` | 2683.86974 | 0.12% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 17 | `{"alpha": 0.001, "lags": [1, 5, 10], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 2522.64961 | 0.98% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 18 | `{"alpha": 0.001, "lags": [1, 5, 10], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 2682.09489 | 0.24% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 19 | `{"alpha": 0.001, "lags": [1, 5, 10], "scale_q": 0.99, "temporal_weight": 0.35, "top": 1}` | 2146.58798 | 0.98% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 20 | `{"alpha": 0.001, "lags": [1, 5, 10], "scale_q": 0.99, "temporal_weight": 1.0, "top": 1}` | 2682.09489 | 0.12% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 21 | `{"alpha": 0.01, "lags": [1, 5, 10], "scale_q": 0.95, "temporal_weight": 0.35, "top": 1}` | 2146.54717 | 0.98% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 22 | `{"alpha": 0.01, "lags": [1, 5, 10], "scale_q": 0.95, "temporal_weight": 1.0, "top": 1}` | 2682.09489 | 0.24% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 23 | `{"alpha": 0.01, "lags": [1, 5, 10], "scale_q": 0.99, "temporal_weight": 0.35, "top": 1}` | 2146.54717 | 0.98% | 0/8 | 0.00% (0/193) | 0.00% |
| C4 | 24 | `{"alpha": 0.01, "lags": [1, 5, 10], "scale_q": 0.99, "temporal_weight": 1.0, "top": 1}` | 2682.09489 | 0.24% | 0/8 | 0.00% (0/193) | 0.00% |
| F | 1 | `{"bonferroni": 2, "components": ["P", "C1"]}` | 0.985330073 | 0.98% | 1/8 | 25.91% (50/193) | 0.00% |

## Pooled metrics and timely detection

Capture hits use a one-second deadline from the first labelled frame. Delays in the pooled table are median seconds from the start of an attacked-window run to the start of its first flagged window, with misses out of all runs. AUROC gives half credit for ties.

| Method | Masq. captures | Fab. captures | Masq. TPR | Fab. TPR | Cal. ambient FPR | Masq. AUROC | Fab. AUROC | Masq. delay | Fab. delay |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| P | 4/8 | 3/8 | 52.33% | 39.38% | 0.86% | 0.96676 | 0.88900 | 0 s · 4/8 missed | 0 s · 5/8 missed |
| C1 | 7/8 | 7/8 | 12.44% | 98.96% | 0.98% | 0.58325 | 0.99993 | 0 s · 1/8 missed | 0 s · 0/8 missed |
| C2 | 8/8 | 8/8 | 100.00% | 100.00% | 0.00% | 0.50922 | 0.50922 | 0 s · 0/8 missed | 0 s · 0/8 missed |
| C3 | 0/8 | 0/8 | 0.52% | 0.52% | 0.98% | 0.52635 | 0.55374 | 10 s · 7/8 missed | 10 s · 7/8 missed |
| C4 | 0/8 | 0/8 | 0.00% | 0.00% | 0.73% | 0.52958 | 0.53885 | 8/8 missed | 8/8 missed |
| F | 1/8 | 6/8 | 25.91% | 96.89% | 0.98% | 0.90680 | 0.99983 | 2 s · 5/8 missed | 0 s · 0/8 missed |

## Per-capture detections

A number is the alarm delay in seconds from capture attack onset to window close. An em dash indicates a miss within one second. Capture names in the masquerade section omit the `_masquerade` suffix.

### Masquerades

| Capture | P | C1 | C2 | C3 | C4 | F |
|---|---:|---:|---:|---:|---:|---:|
| `correlated_signal_attack_1` | 0.808 | 0.808 | 0.808 | — | — | 0.808 |
| `correlated_signal_attack_2` | 0.170 | — | 0.170 | — | — | — |
| `max_speedometer_attack_1` | 0.991 | 0.991 | 0.991 | — | — | — |
| `max_speedometer_attack_2` | 0.991 | 0.991 | 0.991 | — | — | — |
| `reverse_light_off_attack_1` | — | 0.372 | 0.372 | — | — | — |
| `reverse_light_off_attack_2` | — | 0.831 | 0.831 | — | — | — |
| `reverse_light_on_attack_1` | — | 0.071 | 0.071 | — | — | — |
| `reverse_light_on_attack_2` | — | 0.593 | 0.593 | — | — | — |

### Real fabrications

| Capture | P | C1 | C2 | C3 | C4 | F |
|---|---:|---:|---:|---:|---:|---:|
| `correlated_signal_attack_1` | 0.808 | 0.808 | 0.808 | — | — | 0.808 |
| `correlated_signal_attack_2` | 0.170 | — | 0.170 | — | — | — |
| `max_speedometer_attack_1` | — | 0.991 | 0.991 | — | — | 0.991 |
| `max_speedometer_attack_2` | 0.991 | 0.991 | 0.991 | — | — | 0.991 |
| `reverse_light_off_attack_1` | — | 0.372 | 0.372 | — | — | 0.372 |
| `reverse_light_off_attack_2` | — | 0.831 | 0.831 | — | — | 0.831 |
| `reverse_light_on_attack_1` | — | 0.071 | 0.071 | — | — | — |
| `reverse_light_on_attack_2` | — | 0.593 | 0.593 | — | — | 0.593 |

## Alarms on clean windows

| Method | Masq. negative-window FPR | Fab. negative-window FPR |
|---|---:|---:|
| P | 0.46% | 0.46% |
| C1 | 0.00% | 0.00% |
| C2 | 98.16% | 98.16% |
| C3 | 0.00% | 0.00% |
| C4 | 0.00% | 0.00% |
| F | 0.00% | 0.00% |

## Cumulative configurations

| Method | Historical attempts | Review attempts | Cumulative attempts | Active configuration |
|---|---:|---:|---:|---:|
| P | 60 | 0 | 60 | 31 |
| C1 | 30 | 0 | 30 | 5 |
| C2 | 30 | 30 | 60 | 57 |
| C3 | 30 | 0 | 30 | 7 |
| C4 | 0 | 24 | 24 | 1 |
| F | 0 | 1 | 1 | 1 |

## Round 3

**DEV, development; not confirmatory**

[amendment, round 3, DEV only, TEST unopened] Require clean performance and allow time for more than one causal window to close. The deadline is the smaller of 10 seconds and the elapsed time between the first and last labelled raw frames. A method earns hits only if pooled ambient FPR and pooled label-negative FPR across both attack types are each at most 3%.

[amendment, round 3, DEV only, TEST unopened] Repair calibration transfer and separate the per-signal reference from the threshold capture. The old C2 had 213/217 clean masquerade alarms. The two fields from CAN ID `0x51B` were present in every calibration window, and neither came from a labelled attack ID. `Unknown_6` and `Unknown_3` exceeded their entire reference in 213 and 108 clean windows respectively. For `Unknown_6`, the previous-window-centered maximum reached 389,924 versus 184,020 in ambient calibration. The old in-reference threshold then treated a new maximum as a smaller p-value than any observed calibration p-value. The repair excludes these two fields, requires observed variation in the ambient fit and both calibration captures, and uses basic-long for the per-signal reference and extended-short for threshold calibration with a pooled 1% cap. All 60 logged C2 settings were replayed.

[amendment, round 3, DEV only, TEST unopened] Calibrate the physical and timing branches directly under a shared ambient budget. At the old one-second deadline the standalone union hit 8/8 masquerades. The single threshold on the Bonferroni min-p score required either component's p-value to be below 0.7335%, so F kept only 1/8. Round 3 applies each share directly, with a strict OR at window close. Both branches use the same onset and deadline and a single flagged window qualifies. The selected shares maximize gated hits across masquerades and fabrications, then pooled window TPR.

[amendment, round 3, DEV only, TEST unopened] F implements the designed combination of physical consistency and timing evidence. The primary method changed from P to F after review of round-2 and review DEV results. P measures physical consistency alone. F implements DESIGN §3's D1 + D2 combination. P and C1 are component contrasts, and C1 remains a timing-IDS baseline.

[amendment, round 3, DEV only, TEST unopened] Pin the amended bundle and require exact serialized DEV replay before claiming a run. The harness will be re-pinned at the final joint freeze with H1.

| Method | Config. # | Params | Threshold | Ambient FPR | Within FPR | Gate | Masq. hits | Fab. hits | Pooled TPR |
|---|---:|---|---:|---:|---:|---|---:|---:|---:|
| C2 | 1 | `{"method": "C2", "rate_weight": 1.0, "tail": 0.0, "top": 1}` | 437 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 2 | `{"method": "C2", "rate_weight": 0.5, "tail": 0.0, "top": 3}` | 213.33333 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 3 | `{"method": "C2", "rate_weight": 1.0, "tail": 0.005, "top": 1}` | 437 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 4 | `{"method": "C2", "rate_weight": 0.5, "tail": 0.005, "top": 3}` | 221 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 5 | `{"method": "C2", "rate_weight": 1.0, "tail": 0.025, "top": 1}` | 648 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 6 | `{"method": "C2", "rate_weight": 0.5, "tail": 0.025, "top": 3}` | 395.33333 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 7 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.0, "top": 1}` | 437 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 8 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.0, "top": 1}` | 437 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 9 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.0, "top": 3}` | 213.33333 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 10 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.0, "top": 3}` | 213.33333 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 11 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.0, "top": 8}` | 86.447727 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 12 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.0, "top": 8}` | 86.447727 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 13 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.001, "top": 1}` | 437 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 14 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.001, "top": 1}` | 437 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 15 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.001, "top": 3}` | 221 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 16 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.001, "top": 3}` | 221 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 17 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.001, "top": 8}` | 112.73064 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 18 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.001, "top": 8}` | 112.73064 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 19 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.01, "top": 1}` | 648 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 20 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.01, "top": 1}` | 648 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 21 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.01, "top": 3}` | 395.33333 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 22 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.01, "top": 3}` | 395.33333 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 23 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.01, "top": 8}` | 187.1555 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 24 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.01, "top": 8}` | 187.1555 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 25 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.05, "top": 1}` | 648 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 26 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.05, "top": 1}` | 648 | 0.06% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 27 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.05, "top": 3}` | 395.33333 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 28 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.05, "top": 3}` | 395.33333 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 29 | `{"method": "C2", "rate_weight": 0.0, "tail": 0.05, "top": 8}` | 187.21248 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 30 | `{"method": "C2", "rate_weight": 2.0, "tail": 0.05, "top": 8}` | 187.21248 | 0.19% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 31 | `{"context": "absolute", "method": "C2", "rate_weight": 0.0, "tail": 0.0}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 32 | `{"context": "absolute", "method": "C2", "rate_weight": 0.5, "tail": 0.0}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 33 | `{"context": "absolute", "method": "C2", "rate_weight": 1.0, "tail": 0.0}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 34 | `{"context": "absolute", "method": "C2", "rate_weight": 2.0, "tail": 0.0}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 35 | `{"context": "absolute", "method": "C2", "rate_weight": 0.0, "tail": 0.005}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 36 | `{"context": "absolute", "method": "C2", "rate_weight": 0.5, "tail": 0.005}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 37 | `{"context": "absolute", "method": "C2", "rate_weight": 1.0, "tail": 0.005}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 38 | `{"context": "absolute", "method": "C2", "rate_weight": 2.0, "tail": 0.005}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 39 | `{"context": "absolute", "method": "C2", "rate_weight": 0.0, "tail": 0.025}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 40 | `{"context": "absolute", "method": "C2", "rate_weight": 0.5, "tail": 0.025}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 41 | `{"context": "absolute", "method": "C2", "rate_weight": 1.0, "tail": 0.025}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 42 | `{"context": "absolute", "method": "C2", "rate_weight": 2.0, "tail": 0.025}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 43 | `{"context": "absolute", "method": "C2", "rate_weight": 0.0, "tail": 0.05}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 44 | `{"context": "absolute", "method": "C2", "rate_weight": 0.5, "tail": 0.05}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 45 | `{"context": "absolute", "method": "C2", "rate_weight": 1.0, "tail": 0.05}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 46 | `{"context": "absolute", "method": "C2", "rate_weight": 2.0, "tail": 0.05}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 47 | `{"context": "absolute", "method": "C2", "rate_weight": 0.0, "tail": 0.1}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 48 | `{"context": "absolute", "method": "C2", "rate_weight": 0.5, "tail": 0.1}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 49 | `{"context": "absolute", "method": "C2", "rate_weight": 1.0, "tail": 0.1}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 50 | `{"context": "absolute", "method": "C2", "rate_weight": 2.0, "tail": 0.1}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 51 | `{"context": "absolute", "method": "C2", "rate_weight": 0.0, "tail": 0.2}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 52 | `{"context": "absolute", "method": "C2", "rate_weight": 0.5, "tail": 0.2}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 53 | `{"context": "absolute", "method": "C2", "rate_weight": 1.0, "tail": 0.2}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 54 | `{"context": "absolute", "method": "C2", "rate_weight": 2.0, "tail": 0.2}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 55 | `{"context": "first", "method": "C2", "rate_weight": 1.0, "tail": 0.005}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 56 | `{"context": "first", "method": "C2", "rate_weight": 1.0, "tail": 0.05}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 57 | `{"context": "previous", "method": "C2", "rate_weight": 1.0, "tail": 0.005}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 58 | `{"context": "previous", "method": "C2", "rate_weight": 1.0, "tail": 0.05}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 59 | `{"context": "window", "method": "C2", "rate_weight": 1.0, "tail": 0.005}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| C2 | 60 | `{"context": "window", "method": "C2", "rate_weight": 1.0, "tail": 0.05}` | 0.99920128 | 0.00% | 0.00% | Pass | 0 | 0 | 0.00% |
| F | 2 | `{"alpha_bps": {"C1": 85, "P": 15}, "components": ["P", "C1"]}` | 0 | 0.61% | 0.00% | Pass | 2 | 8 | 48.96% |
| F | 3 | `{"alpha_bps": {"C1": 80, "P": 20}, "components": ["P", "C1"]}` | 0 | 0.61% | 0.00% | Pass | 2 | 8 | 48.96% |
| F | 4 | `{"alpha_bps": {"C1": 70, "P": 30}, "components": ["P", "C1"]}` | 0 | 0.61% | 0.00% | Pass | 2 | 8 | 48.70% |
| F | 5 | `{"alpha_bps": {"C1": 60, "P": 40}, "components": ["P", "C1"]}` | 0 | 0.61% | 0.00% | Pass | 1 | 8 | 25.13% |
| F | 6 | `{"alpha_bps": {"C1": 50, "P": 50}, "components": ["P", "C1"]}` | 0 | 0.73% | 0.00% | Pass | 1 | 8 | 25.13% |
| F | 7 | `{"alpha_bps": {"C1": 40, "P": 60}, "components": ["P", "C1"]}` | 0 | 0.61% | 0.00% | Pass | 1 | 8 | 25.13% |
| F | 8 | `{"alpha_bps": {"C1": 30, "P": 70}, "components": ["P", "C1"]}` | 0 | 0.61% | 0.00% | Pass | 1 | 8 | 41.97% |
| F | 9 | `{"alpha_bps": {"C1": 20, "P": 80}, "components": ["P", "C1"]}` | 0 | 0.61% | 0.46% | Pass | 2 | 2 | 29.53% |
| F | 10 | `{"alpha_bps": {"C1": 15, "P": 85}, "components": ["P", "C1"]}` | 0 | 0.61% | 0.46% | Pass | 2 | 2 | 29.53% |

| Method | Through review | New round-3 configs | Round-3 replays | Cumulative configs | Active # |
|---|---:|---:|---:|---:|---:|
| P | 60 | 0 | 0 | 60 | 31 |
| C1 | 30 | 0 | 0 | 30 | 5 |
| C2 | 60 | 0 | 60 | 60 | 1 |
| C3 | 30 | 0 | 0 | 30 | 7 |
| C4 | 24 | 0 | 0 | 24 | 1 |
| F | 1 | 9 | 0 | 10 | 2 |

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
