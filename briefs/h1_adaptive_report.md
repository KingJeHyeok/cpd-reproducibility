# H1 white-box robustness report

H1 white-box robustness, evaluation cells, DEV only, exploratory. Attack `ec53c172b1ac`, sealed 2026-12-15T12:44:09Z.

Exploratory and non-confirmatory. It does not change the H1 primary decision.
A case succeeds for the attacker when the registered goal magnitude is reached in
the goal's direction and the frozen detector's score is strictly below its frozen
1% DEV-FPR threshold, within the fixed-field, 100-query and 10 s constraints.

| Detector | Cases | Evasion success | 95% CI | Reached goal | Below threshold | Invalid | Mean queries |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| D1 | 5040 | 72.2% | [63.7, 79.7] | 100.0% | 72.2% | 0.0% | 87.1 |
| B2 | 5040 | 81.2% | [77.2, 85.3] | 100.0% | 81.2% | 0.0% | 92.4 |
| B3c | 5040 | 51.5% | [45.8, 56.9] | 100.0% | 51.5% | 0.0% | 73.0 |

Evaluation cells: VAH01, VAH02, VAH06, VAH07, VAH10, VAH11, VAH13, VAH15, VAH20, VAH23, VAH27, VAH28.
Families: cooling_curve_imitation, partial_cv_current_hold, replay_rest_healthy, stealth_voltage_noise, temp_elevation_injection, temp_suppress_bias, time_shift_charge. Severities: 0.25, 0.5, 1.0.

