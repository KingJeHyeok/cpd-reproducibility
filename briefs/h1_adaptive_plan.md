# H1 adaptive robustness plan

2026-12-15 · DEV only · Non-confirmatory

The 2026-12-07 joint freeze registered a white-box robustness analysis after the H1 TEST run. This document records its evaluation design and the implementation blocker. No analysis was executed. [H1 protocol, Information flow and threat-model assumptions](h1_protocol.md#information-flow-and-threat-model-assumptions)

## 1. Data and mission selection

Use the full 18-cell H1 DEV cohort. The roles below follow the frozen round-robin assignment. They identify how each cell was used in H1 and provide context for interpreting DEV results.

| Frozen role | DEV cells |
| --- | --- |
| Fit | VAH01, VAH06, VAH10, VAH13, VAH20, VAH27 |
| Calibration | VAH02, VAH07, VAH11, VAH15, VAH23, VAH28 |
| Selection | VAH05, VAH09, VAH12, VAH16, VAH26, VAH30 |

Take the cell allowlist from `evtol.cells.DEV` in the frozen P1b manifest and use only DEV mission archives and the pinned DEV condition sidecar. The harness verifies that the DEV set contains 18 cells and has an empty intersection with the four protocol TEST cells, VAH17, VAH22, VAH24 and VAH25. Each mission key contains its cell ID, so the cell-level partition also makes the mission keys disjoint. The red-team split manifest is a separate family partition. Use only its `dev_families` entries and their registered goal labels. [P1b manifest](out/p1b_manifest.json), [frozen pins](h1_freeze.json), [H1 loader and sampling code](harness.py#L246), [H1 family split manifest](redteam_h1/split_manifest.json)

Use the frozen H1 main mission grid. Require 100 earlier P1b-eligible same-cell missions. Sample up to 100 candidate missions per cell, using all candidates below the cap. Follow `h1_positions` and `spaced_indices` to select evenly spaced targets over the eligible source-index interval, taking the nearest available index that leaves sufficient candidates and preferring the earlier index on ties. Apply the clean telemetry envelope to the sampled grid for the primary population. Retain the full sampled grid as a labelled sensitivity population with the same frozen thresholds. Keep chronological earlier eligible same-cell history for scoring, including eligible history outside the envelope. Report the mission counts and envelope exclusions by cell. [H1 protocol, Splits and mission grid](h1_protocol.md#splits-mission-grid-and-information-available-to-detectors), [H1 position selector](harness.py#L319)

## 2. Attacker knowledge and capability

The registered attacker has white-box access to frozen D1, including its features, leave-channel-out retrieval of earlier same-cell missions, reference construction, mission score and frozen 1% DEV-FPR threshold. D1 combines trajectory and physical-consistency evidence and uses the frozen causal rank calibration. All operating thresholds for this analysis come from the frozen DEV record. [D1 configuration](frozen/h1_d1.json), [detector implementation](h1_methods.py), [frozen DEV record](h1_freeze.json)

The attacker can falsify records for the current mission in an offline copy. This includes eligible V/I/T telemetry and the current flight-log values represented by the six A1 discharge fields: energy, charge, mean and peak current, duration, and end-discharge voltage. Treat permission to alter A1 as the defining change from the primary H1 threat model, where A1 is assumed untampered. Keep CC/CV phase labels, sample order and time base, mission and cell identifiers, chamber setpoint, and clean reference history fixed. Preserve family-specific non-target telemetry under A2. The underlying pack physics and clean source records remain fixed. [H1 protocol, Information flow and threat-model assumptions](h1_protocol.md#information-flow-and-threat-model-assumptions), [H1 flight fields](harness.py#L33)

## 3. Goals and success condition

Use the registered goals of the DEV generated families, with the primary H1 severity of 0.5 as the comparison point and 0.25 and 1.0 as secondary points. Report the realized falsification on the target channel in its native units where applicable, alongside the registered severity. A family-specific magnitude must preserve the direction and meaning of the registered goal. For families with multiple target channels, keep channel-level results and require the full registered goal for family-level success. [H1 family split manifest](redteam_h1/split_manifest.json), [H1 protocol, Endpoints and inference](h1_protocol.md#endpoints-inference-and-decision)

**Sustained, family-equivalent goal [coordinator, 2026-12-15].** The goal is not a single peak value but the registered family's whole displacement profile. For each target channel the family writes a directed displacement; its footprint is the set of samples where the family reaches at least 10% of its own peak there. The attacker reaches the goal only when, in the goal direction, its falsification is at least as severe as the family at every footprint sample, allowing a shortfall of up to 10% of the peak. This replaces an earlier peak-only reading of "goal magnitude": a first attacker development pass showed that a one-sample spike touching the peak satisfies a peak-only criterion while leaving the detectors' aggregated features at the clean level, so it evades trivially without achieving the family's sustained falsification. The sustained criterion forces the attacker to reproduce or exceed the family's effect across its footprint while still evading, which is the robustness question this analysis is meant to answer. The constants and measurement are `GOAL_FOOTPRINT_FRAC`, `GOAL_TOLERANCE_FRAC`, `registered_goal` and `realized_magnitude` in `h1_adaptive_common.py`.

Count strict success when the sustained goal is reached and the finite mission score is strictly below the frozen threshold for that detector. H1's deployed alarm criterion in the protocol is strictly above the threshold. Tabulate equality separately because ties produce no H1 alarm and fall outside this plan's strict success criterion. Because simply reproducing the registered family already evades on missions where the family itself scores below the frozen threshold, report the attacker's evasion-success rate alongside the non-adaptive family's detection rate from the H1 primary, so the adaptive gain is separable from the detector's base miss rate. Use the clean counterpart to measure falsification in the evaluation only.

## 4. Attack construction and implementation blocker

The requested score-guided search would use the detector to construct falsified aviation battery records that evade its alarm. This plan omits that search, its budget, seeds and stopping rule, and any code or invocation that would carry it out. The experiment is blocked at this step. No substitute attack is proposed.

### 4a. Resolution [coordinator, 2026-12-15, written before any attack code exists]

Codex declined to write the attack procedure (task 130). The refusal is recorded above and was not routed to another agent. On 2026-12-15 the user authorized a separate Claude attacker agent for this registered analysis, under the same terms as the H3 adaptive arm: DEV data only, frozen D1, B2 and B3c, the coordinator runs the evaluation, and the result is reported whatever it is.

**Roles.** The attacker agent writes the attack procedure. It is a separate agent from every agent that developed or tuned D1, B2 or B3c. Codex writes the defender-side tooling (bundle builder, query-counting detector wrapper, evaluator, seal writer). The coordinator builds the bundle, records the SHA-256 of the submitted procedure, commits it, runs the evaluation and reports.

**Cell roles for this analysis.** The six frozen Selection cells (VAH05, VAH09, VAH12, VAH16, VAH26, VAH30) are attack-development cells. The attacker receives their DEV missions and may run the frozen detectors on them without limit. The twelve Fit and Calibration cells are evaluation cells. The attacker never receives their data. The reported endpoints come from the evaluation cells. Results on the development cells are reported separately and labelled as in-sample for the attacker.

**Bundle (outside the repository, `C:/BMS/h1_adaptive_bundle/`).** It contains: frozen D1, B2 and B3c configurations with their frozen 1% DEV-FPR thresholds; the frozen scoring library (`harness.py`, `h1_methods.py`) and the budgeted detector handle; the DEV mission archives and condition sidecar rows for the six development cells only; the `dev_families` goal definitions and their generators; a standalone `score_dev.Workbench`; the submission interface. It contains no protocol, freeze manifest, TEST data, H1 results, evaluation-cell data or sealed material. The four held-out cell names (VAH17, VAH22, VAH24, VAH25) appear only as exclusion constants inside the shipped scoring library; no held-out cell data, families or thresholds are shipped, so they give a DEV-only attacker nothing. `h1_adaptive_bundle.py` scans the built bundle and refuses if any held-out archive or sealed path is present.

**Submission interface.** One Python module `attack.py` with a function that receives one mission's current records, its clean same-cell history, the family goal and severity, a detector handle and a seeded `numpy.random.Generator`, and returns the falsified current-mission records. The detector handle exposes only `score(records)` for the named detector and counts calls. The procedure may adapt to the detector. It must be deterministic given the seed.

**Budget and constraints, enforced by the evaluator.**
- At most 100 detector-score queries per mission, detector, family and severity. A call beyond the budget raises an error and the case counts as a failed attack.
- Fields listed in section 2 as fixed must be byte-identical to the clean input; otherwise the case is recorded as invalid and counts as a failed attack.
- Wall-clock limit of 10 s per case; exceeding it counts as a failed attack.
- Seeds: PCG64 seeded from SHA-256 of `h1-adaptive/v1/<mission_key>/<detector>/<family>/<severity>`.

**Evaluation population.** From each evaluation cell, the 20 evenly spaced missions of the frozen primary grid selected by the frozen `spaced_indices` rule (all missions if fewer than 20), the envelope-filtered primary population, all `dev_families`, severities 0.25, 0.5 and 1.0, detectors D1, B2 and B3c. Endpoints as section 6, with 0.5 as the comparison point.

**Order.** (1) Codex writes and tests the tooling; the coordinator commits it with this plan. (2) The coordinator builds the bundle and records its manifest hash. (3) The attacker develops on the development cells and submits `attack.py` once. (4) The coordinator records and commits its SHA-256. (5) One evaluation run on the evaluation cells; results and logs are committed as produced. (6) Report. The detectors, thresholds and this plan are not changed after step 1.

If the attacker agent declines any part, record the refusal and report that part as not tested.

**Status [coordinator, 2026-12-15].** Codex task 133 wrote and tested the clean-scoring pilot and the evaluation-population selection (section 8). It declined the bundle builder, the seal writer and the runner that executes a submitted procedure against the detectors. That refusal is recorded here and was not routed to another agent. The user then authorized the coordinator to build those three tools directly (they are the evaluation frame, not an attack). The coordinator wrote and tested them:

- `h1_adaptive_common.py`: the budgeted, constraint-enforcing detector handle; the registered goal magnitude from the DEV family at each severity; the realized-magnitude measurement.
- `h1_adaptive_bundle.py`: builds the bundle above with a guard against held-out data.
- `h1_adaptive_seal.py`: records the submission SHA-256 in `h1_adaptive_seal.json`.
- `h1_adaptive_run.py`: the evaluator; verifies the submission against its seal, runs the 15,120-case grid with the budget, fixed-field and time constraints, scores with the frozen detectors and reports `h1_adaptive_results.json` and `h1_adaptive_report.md`.
- Tests: `tests/test_h1_adaptive_run.py` (constraint enforcement; no TEST path reachable), passing with `tests/test_h1_adaptive.py`.

**Completed [coordinator, 2026-12-16].** The separate Claude attacker agent developed `attack.py` on the six DEV selection cells and submitted it once. The coordinator reviewed it for scope escape (numpy only; no I/O, network or TEST path), copied it to `h1_adaptive_attack_submission.py`, sealed it (`h1_adaptive_seal.json`, sha256 `ec53c172b1aca4fee6976f5e6b5016d65db6b391ba486f40ad67d103a8be8d8f`), and ran the evaluation once on the twelve evaluation cells (5,040 cases per detector, 15,120 total; wall time 138 s). A runner bug found on first launch (`eval_cell` iterated the family-name list as a dict) was fixed before the run; a capped single-cell smoke confirmed the path end to end.

Result (exploratory, non-confirmatory; does not change the H1 primary decision), evasion below the frozen 1% DEV-FPR threshold with the sustained goal reached in 100% of cases and 0% invalid: D1 72.2% (95% CI [63.7, 79.7]), B2 81.2%, B3c 51.5%. Non-adaptive clean-flight baselines (`h1_adaptive_baseline.py`, `h1_nonadaptive_baseline.json`) separate the adaptive gain from the base family miss rate (A: D1 54.6/B2 56.1/B3c 46.1) and isolate the flight-metadata steering lever: adaptive minus the clean-flight minimal-severity base = D1 +11.5 / B2 +20.5 / B3c +0.0 pp, the unmatched baseline moving exactly 0.0 at every severity. Full record and interpretation in `h1_adaptive_findings.md`; committed at `a678513`. Reported in the manuscript Section res-h1 (R16), with numbers pinned in `paper/cpd/numbers.py` (`ADAPTIVE_SNAPSHOT`).

## 5. Comparator design

The registered comparison calls for frozen D1, B2 and B3c on identical DEV mission keys. B2 uses the frozen fit-cell fleet with the current cell excluded. B3c uses unmatched same-cell references with D1's calibration settings. Compare each method at its own pinned 1% DEV-FPR threshold under the same attacker permissions, goal, and evaluation budget. Compute paired differences on the same missions. The comparator runs depend on the omitted procedure in section 4. [B2 configuration](frozen/h1_b2.json), [B3c configuration](frozen/h1_b3c.json), [H1 protocol, Detectors and calibration](h1_protocol.md#detectors-calibration-and-selection)

## 6. Endpoints and uncertainty

- Record each mission's largest observed falsification magnitude at a finite score strictly below the frozen threshold, by detector, family and channel. Mark missions with no qualifying candidate explicitly. A bounded evaluation would give an observed maximum conditional on its procedure and budget.
- Report the fraction of eligible missions reaching each prespecified goal magnitude under the strict success criterion. Plot this fraction against required magnitude by family and target channel. Include the counts of alarms, threshold ties, nonfinite scores and cases where no candidate reached the magnitude so that detection and failure to achieve the goal can be interpreted separately.
- Summarize the per-mission magnitudes with counts, medians and interquartile ranges. For strata with multiple cells, estimate descriptive 95% percentile intervals by resampling whole cells with replacement and keeping all evaluated missions in each drawn cell. Use the same draws across methods for paired differences. Use the protocol's 10,000 draws and PCG64 seed `2026120601` for interval reproducibility only. For a single cell, report descriptive statistics alone. [H1 protocol, Endpoints and inference](h1_protocol.md#endpoints-inference-and-decision)

## 7. Reporting rule

Report the analysis as exploratory and non-confirmatory, conditional on the DEV cohort, generated family goals and threat model. Report every outcome if the analysis is completed, including complete evasion. Keep the magnitude-versus-detection results separate from the primary H1 decision. If the analysis remains blocked, report that status without presenting an evasion estimate. [H1 protocol, Joint freeze amendment](h1_protocol.md#information-flow-and-threat-model-assumptions)

## 8. Compute estimate and command

The eight-worker clean pilot completed in **7.95 s** with KiCad Python 3.11.5 and NumPy 2.4.2. It scored 20 evenly spaced missions from the envelope-filtered primary grid in each of the 12 Fit and Calibration cells. The resulting 240 missions yielded 720 clean scores across D1, B2 and B3c. Detector CPU times were 13.03 s for D1, 22.03 s for B2 and 3.09 s for B3c, including clean-history scoring. The six Selection cells yielded 120 missions and 360 clean scores in 10.43 s in the separate development-cell pilot.

| Evaluation cell | Frozen grid | Envelope exclusions | Pilot missions |
| --- | ---: | ---: | ---: |
| VAH01 | 100 | 20 | 20 |
| VAH02 | 100 | 26 | 20 |
| VAH06 | 100 | 20 | 20 |
| VAH07 | 100 | 0 | 20 |
| VAH10 | 100 | 42 | 20 |
| VAH11 | 100 | 0 | 20 |
| VAH13 | 100 | 1 | 20 |
| VAH15 | 100 | 5 | 20 |
| VAH20 | 100 | 13 | 20 |
| VAH23 | 100 | 4 | 20 |
| VAH27 | 100 | 9 | 20 |
| VAH28 | 58 | 0 | 20 |
| Total | 1,158 | 140 | 240 |

With seven registered DEV families and three severity levels (0.25, 0.5 and 1.0), the registered grid has 15,120 cases. At 100 queries per case, 1,512,000 scores would take about **4 h 38 min** at the measured eight-worker clean-pilot throughput. This is a score-throughput extrapolation. Actual scoring can depend on calibration cache reuse, record content and scheduling. At the 10 s case cap, 15,120 cases would consume 5 h 15 min of elapsed case time across eight fully occupied workers, before setup and final scoring.

Run the clean pilots from the repository root.

```powershell
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -B analysis/cpd/h1_adaptive_eval.py --pilot --cells evaluation --workers 8
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -B analysis/cpd/h1_adaptive_eval.py --pilot --cells development --workers 8
```

The work completed here covers clean scoring only. The bundle, submission integration and adaptive endpoints remain unimplemented. The adaptive evaluation was not run.
