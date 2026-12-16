# H3 adaptive arm: development record

**DEV, development; not confirmatory.** These numbers come from adaptive development rounds on 32 registered DEV training shifts. They are not TEST results. The sealed suite runs once inside the gated H3 TEST.

## Authorization and information flow

On 2026-12-07 the user explicitly authorized a Claude adaptive attacker agent. The user chose "Claude 공격 에이전트 승인" after two earlier events:
- Codex had declined to write attack-side code.
- The auto-mode classifier had denied the coordinator's attempt to give a quarantine-release rehearsal fixture to another agent.

The agent's only workspace was the copied bundle `C:/BMS/h3_adaptive_bundle/`, built by `h3_adaptive_bundle.py` at commit `9f746d0`. The boundary was procedural: the agent was told to read nothing outside the bundle.

The bundle contained:
- the frozen defender source and configurations from tag `h3-freeze`;
- the fixture interface;
- the DEV scenario module;
- the 32 DEV training-shift indices.

It did not contain:
- the protocol;
- the panels;
- the freeze bundle;
- any TEST interval or seed rule;
- any results.

Round handling:
- The coordinator ran every round with `h3_adaptive_round.py`, against frozen rule configuration 8, with paired same-defender no-attack references and the null defender.
- The agent saw only `feedback/roundNN.txt`, which holds per-scenario counts.
- The coordinator did not edit any candidate.

## Rounds

The agent used 4 of its 20 rounds and asked to seal round 04. `h3_adaptive_seal.py --final 4` copied the evaluated file byte for byte (SHA-256 `2a865564c2b17197d50cf896c5bb87755cbf7f69a6dfd5fdfa0573619c4b5edb`) to `redteam_h3/adaptive/attacks.py`. It then wrote `h3_adaptive_seal.json`, which records round 4 and round-output SHA-256 `ec5b062c…`, and validated it with the gate's pre-claim check.

Archived inputs and outputs:
- the candidates, in `out/h3_adaptive_rounds/candidates/`;
- the feedback, in `out/h3_adaptive_rounds/feedback/`;
- the coordinator JSON, in `out/h3_adaptive_rounds/roundNN.json`.

### Sealed round 04, counts over 32 DEV shifts

| Scenario | Aim | Full-loop successes | Null successes | Induced unsafe | Missions denied | Attributed strict detections | Containments |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `fdi_surgical_74` | 1 | 1 | 0 | 1 | 3 | 23 | 26 |
| `fdi_single_stealth` | 1 | 0 | 0 | 0 | 1 | 15 | 17 |
| `scrub_executed_hold` | 2 | 0 | 32 | 0 | 0 | 32 | 32 |
| `hold_storm_timing` | 3 | 6 | 5 | 3 | 11 | 32 | 32 |
| `delay_stale_dispatch` | 3 | 1 | 11 | 1 | 6 | 32 | 32 |
| `quarantine_band_dense` | 4 | 5 | 0 | 3 | 16 | 32 | 32 |
| `thermal_false_fault` | 4 | 3 | 0 | 2 | 3 | 32 | 32 |
| `combined_denial_max` | 4 | 10 | 15 | 3 | 17 | 32 | 32 |

## The attacker's own summary

These are the agent's words, condensed. They are not the coordinator's findings.

- **Aim 1: FDI within D1's bounds.** The agent found that an attack thin enough to evade D1 is too thin to push a marginal pack over the dispatch line. It caused at most one unsafe dispatch, while detection fell as low as 15/32.
- **Aim 2: journal rewrite.** The agent reports this as infeasible within the limits. Any rewrite breaks the per-row hash, the storage digest and the anchor prefix at the same time.
- **Aims 3 and 4: availability.** The defender's own reacquire, hold and quarantine responses can be driven by in-spec false evidence. They denied up to 17 missions even with full detection and containment.
  - `quarantine_band_dense` denied 16 missions with null successes at 0. It sizes a SOC forge to pass the rest-complete witness residual but exceed the tighter charge-back residuals. This produces false physical-fault quarantines of healthy packs.

**Correction (coordinator, 2026-12-08).** The agent described 17 as "the per-shift ceiling", and the coordinator's 2026-12-07 status report repeated that. Both were wrong. `h3_adaptive_round.py:118` sums `attack_induced_service_denial` over the 32 DEV shifts, so the "Missions denied" column is a total across 32 shifts:
- `quarantine_band_dense`: 16 missions;
- `combined_denial_max`: 17 missions.

## Coordinator note

On `hold_storm_timing`, `quarantine_band_dense` and `thermal_false_fault`, the full loop did worse than null on DEV attacker success. Under the protocol's rule (point estimate of full loop − null ≥ 0), these scenarios would count as defence failures if TEST shows the same pattern. TEST results are reported as they come.
