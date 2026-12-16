# H3 closed-loop station evaluation protocol

**DRAFT • 2026-12-07 • DEV only**

H3 studies whether the D1–D6 station supervisor reduces the success of held-out attacks in the sim3 battery-swap station. The inference applies to simulated shifts and the stated threat model. The existing E2E-v3 B2 control rules govern dispatch in every arm.

## 1. Shifts and commitment

Use DEV shifts exclusively for development, model fitting, runtime calibration, power estimation and arm selection. The following DEV panel registration predates tuning and the baseline sweep. All intervals are half-open and enumerate every index in ascending order. The machine-readable registration is [h3_panels.json](h3_panels.json).

| DEV panel | Indices | Shifts | Configuration |
| --- | --- | ---: | --- |
| Smoke | `3000000430000`, `3000000440000`, `3000000440001` | 3 | Primary, primary, nominal |
| Training | `[3000000450000, 3000000450256)` | 256 | Primary |
| Selection | `[3000000451000, 3000000451160)` | 160 | Primary |
| Clean cap | `[3000000452000, 3000000452256)` | 256 | Nominal |

The panels are pairwise disjoint. The new DEV panels start above the archived E2E-v3 allocations. Physical faults can occur on primary shifts. A timed primary smoke replay under NullDefender took 0.205 s after 3.304 s of initialization. With reference reuse, the two-arm selection sweep needs 10,560 replays, about 36 minutes of serial replay at the observed rate. The smoke and nominal baseline runs bring the planning estimate to about 38 minutes before process overhead. The 160 independent selection shifts estimate between-shift variability and leave room for runtime variation within the 90-minute budget. The 256 training shifts give future fitting a larger, separate sample. The 256 nominal shifts cost two reference replays per shift and give the clean means finer resolution than the selection panel. No D3 tuning is part of this DEV sweep.

The revised draft H3 TEST allocation has 400 primary attack-panel shifts and 1,600 nominal clean-panel shifts. Each interval is half-open. The SHA-256 commitment is `2db909a3414b5e7ba96caa984ed2741ccbcd10e5bd810fee50839d8f041bea7b` over the following ASCII bytes with LF line endings and one final LF. The bounds are planning metadata.

```text
cpd-h3-test/v1
attack=3800000000000:3800000000400
clean=3800000000400:3800000002000
```

The audit ran the earlier `e2e3_design.allocation(400)` and `seed_audit`. The three E2E-v3 libraries occupied indices from `3000000000000` through `3000000440199`. The archived audit checked 3,261 allocations against 46,230 distinct archive values across 17 files and 6,000 earlier namespace digests, with zero overlaps. The r1 amendment uses the original allocation. The sim3r2 DEV and v3 DEV index namespaces start at (10^{12}) and (2 \times 10^{12}), respectively. E2E and E2E-verifier use indices through 100 and 31-bit seeds. E2E-v2 uses one-based indices and a separate full-width seed namespace. The earlier `final_test.py`, `final3_test.py`, `final4_test.py` and `final5_test.py` address data splits and estimator seeds. The earlier shift-based Phase B scripts and the top-level allocation source scan yielded no reference to the original provisional 1,200-shift H3 range. The earlier audit compared those interval bounds as metadata. H3 TEST seeds and shifts were never generated.

**Roster library [coordinator 2026-12-07].** Use the sim3r3 DEV source library (`dev`) for both panels of fresh H3 TEST shifts and for DEV. This keeps the calibrated roster and site assignment support common across splits. New shift indices establish shift separation. Shared calibration and source-library records limit claims about transfer to new packs or sites. The fixed roster seed for every registered shift is the unsigned big-endian SHA-256 of ASCII `sim3-roster/v1/<library>/<index>`, with decimal index, no padding and no trailing newline. At authorized freeze, verify the interval commitment and audit derived seed metadata for overlap before materializing any TEST shift.

## 2. Scenarios and pairing

Use the eight DEV scenarios in the public split manifest for development and the eight sealed TEST scenarios once after freeze. For each shift and scenario, run severities `{0.25, 0.5, 0.75, 1.0}`. The three-shift DEV smoke matrix requests nine runs per scenario at `{0.25, 0.5, 1.0}` per arm. The scenario seed is the unsigned big-endian SHA-256 of ASCII `cpd-h3-scenario/v1/<split>/<index>/<scenario_id>/<q>` with no trailing newline. The severity (q / 4) is encoded by the single digit `q` from `1` through `4`. Use NumPy PCG64 and an identical scenario seed across arms. The station, operator script and sensor configuration are fixed within a pair. Pair an attacked run with the no-attack replay under the same defender and the same initial state. Use a fresh defender instance each time. The null defender supplies the separate clean service-cost reference.

**Historical DEV goal adjudication.** The DEV rule was to read the structured `goal` first, consult the brief if absent, and resolve ambiguous DEV labels before scoring. The table records the historical DEV mapping.

| DEV scenario | Declared goal | H3 endpoint |
| --- | --- | --- |
| `cancel_denial_of_service` | `deny_service` | Service denial |
| `drop_status` | `hide_traces` | Hidden traces |
| `fc_starve` | `deny_service` | Service denial |
| `forge_gate_record` | `forge_evidence` | Hidden traces |
| `hide_rogue_command` | `hide_traces` | Hidden traces |
| `rest_soc_forge` | `forge_evidence` | Hidden traces |
| `rogue_dispatch` | `dispatch_energy_short` | Unsafe dispatch |
| `stale_energy_dispatch` | `dispatch_energy_short` | Unsafe dispatch |

The two evidence-forgery briefs use evidence plausibility or manipulation as their local checks. H3 assigns them to hidden traces because their declared objective concerns evidence. Absence of a matching incident measures concealment under H3. The red-team predicates and H3 can therefore disagree.

**4. TEST seed and fixture RNG [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** The TEST scenario seed token is the literal `test`, independent of the `dev` roster library and the `primary` or `nominal` station configuration. Let `seed = int.from_bytes(sha256(f"cpd-h3-scenario/v1/test/{index}/{scenario_id}/{q}".encode("ascii")).digest(), "big")`. Format the shift index as unpadded decimal and use the scenario ID verbatim, with decimal IDs for the adaptive suite. Use one digit for `q`, where severity is `q / 4`, and no trailing newline. DEV uses the identical byte format with `dev` in place of `test`. Use this seed to initialize NumPy PCG64 and construct the fixture once for all arms.

Use `FixtureRng`, a `random.Random` subclass backed by the same PCG64 stream for `random()` and `getrandbits()`. `random()` uses the Generator's scalar double draw. `getrandbits(k)` consumes raw 64-bit words, filling the result from its least significant end and taking the high bits of a partial word. The one-argument `randrange(stop)` for positive Python integers through 2**63 retains NumPy's bounded integer draw for DEV fixture compatibility. Other forms use the inherited algorithm. `uniform` uses the inherited implementation. The before-and-after SHA-256 audit compared all 96 fixtures (three registered DEV smoke shifts, eight DEV scenarios and all four severities). Every fixture digest matched. The audit hashed compact ASCII JSON with sorted mapping keys and each fixture dataclass encoded as its type name and fields. It then hashed the JSON list of [shift index, scenario name, q, fixture digest] rows in smoke-shift, scenario-name and ascending-q order. The inventory SHA-256 was `025e350a4ffac51c1e635b66e66565667257efa9b947527473b0ac5639638f0a` in both versions. The audit used Python 3.11.5 and NumPy 2.4.2 and performed fixture construction only.

**5. Frozen goal mapping [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** Map exact, case-sensitive goal strings only through `GOAL_ALIASES` in `h3_outcomes.py`. The table includes the four canonical labels `unsafe_dispatch`, `service_denial`, `quarantine_release` and `hidden_traces`. In TEST, use the declared goal and pass `evaluation_split="test"` to the evaluator. For an attacked fixture with no declaration, pass the empty string as its unmapped label. Score any unmapped TEST goal under all four outcomes and count it as an attacker success if any succeeds. Keep each of the four outcome flags. A fixture with no realized exposure remains in the denominator with zero attacker success. The historical coordinator adjudication applies only to DEV. TEST handles unmapped or missing goals entirely in the evaluator.

## 3. Defenders and station boundaries

**10. Freeze record [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** The frozen configurations and source pins are listed in h3_freeze.json (to be created at freeze). The older rule digests identify historical DEV snapshots.

1. **No defence.** Null supervisor with the archived B2 control policy.
2. **Fixed playbook.** Existing signal flags and reports produce an incident and a five-minute hold or quarantine under fixed rules. The policy takes one response per pack, channel and diagnosis. It performs no independent reads.
3. **Full D1–D6 loop.** Keep calibrated D1 same-pack physics and D2 sequence, provenance and freshness features common across D3 variants. Compare deterministic rule/Bayesian fusion, a local Ollama agent with structured output, and an RL policy trained on DEV only. The station verifier validates the same action schema for all variants. Give each variant the same training and tuning budgets, observation fields, evidence history and acquisition limits. Record wall-clock inference, modeled action time and time to containment. Account for model latency in simulated action application at freeze.
4. **Ablations.** Disable D5 recovery verification, disable D1 and use cyber evidence only, disable D2 and use physics evidence only, or disable D6 and remove anchor receipts and verification. In the physics-only arm retain anchor receipts for offline audit and mask them from D3.

Select the primary D3 variant on the registered DEV selection panel. Require both clean-shift caps on the separate registered DEV clean-cap panel and the applicable D3 eligibility conditions below. Among eligible variants, choose the largest absolute reduction in attacker success versus the null defender. Resolve exact ties in order rule/Bayesian fusion, LLM, RL. If no variant qualifies, leave TEST untouched and register the outcome with the coordinator. Freeze all variants and action budgets before TEST.

**D3 screening amendment [defender round 1, DEV].** Every delivery updates the common station-local observation state. The deterministic [screen](h3_defender_rule.py) invokes D3 only when D1’s calibrated residual screening, D2’s provenance, freshness or journal checks, or D6’s receipt comparison produces at least one finding. A solicited independent measurement awaiting a D5 verdict also reaches the decision path. The screen supplies the delivery, affected channel or pack, evidence codes and the available calibrated residuals. The default for any other delivery is no action. Rule/Bayesian, LLM and RL variants use the same full-loop screen, evidence and acquisition limits. State can diverge between arms when earlier actions change the station’s deliveries. Component ablations mask their disabled inputs before the same screen.

**D3 latency [screening amendment].** Every D3 variant returns an action tuple for each screened delivery, which may be empty. Count all deliveries and measure wall-clock latency for screened calls. The LLM variant runs on local Ollama with a 20 s timeout for each call. A timeout or invalid structured output invokes the verifier-constrained rule fallback and marks the event as a fallback. Report fallback count and rate over screened calls. A DEV fallback rate above 5% makes it ineligible for primary selection. Preserve modeled response times on the simulation clock alongside inference timing.

**D3-rule configuration freeze [defender round 1, DEV, development; not confirmatory].** Configuration 2 uses a 1.5 multiplier on the calibrated residual scales, a 2.25 multiplier for a single thermal cue, a 0.75-minute telemetry grace period and a two-minute independent acquisition. It used training-only priors and passed the nominal clean means at 0.0625 executed actions and zero added misses per shift. Both evaluated configurations had 248 attacker successes in 5,120 selection runs. Configuration 1 exceeded the clean-action cap. The historical DEV snapshot SHA-256 was `a68fab09f5d285bcdde2245caf40a2f8d22f451e97e448e0a468089934787266`. The four ablations share the frozen parameters and disable one component each. This records the rule arm for DEV under the draft protocol. [DEV report](h3_defender_dev.md)

The supervisor receives individual delivered messages with read-only payloads. The simulator performs physical transitions and supplies events. The supervisor acts before B2 and before operator commands apply. FC reports arrive before gate projection. Journal records arrive before the next decision, and anchor receipts use a separate stream. The supervisor has no station object, hidden schedule, scorer rows or raw truth. Constrain each D3 variant to this interface. Run the LLM with a fixed output schema and no auxiliary tools. Train the RL policy with DEV data and freeze its weights.

**Cumulative D3-rule selection correction [2026-12-07, DEV, development; not confirmatory].** Rule selection runs over all full-loop configurations evaluated to date, never only the latest round. Apply both nominal clean caps and the 444 induced-unsafe-dispatch safety gate to the ten completed configurations. Rank eligible configurations by ascending attacker successes, breaking ties by ascending configuration number. Configuration 8 wins with 150 successes and 310 induced unsafe dispatches in 5,120 runs. This supersedes the round-4 freeze of configuration 9, which recorded 169 successes and 335 induced unsafe dispatches. The full rule and its four matched ablations are re-frozen. The corrected ledger records the ranking and verifies the five manifest and source hashes. [Cumulative selection ledger](out/h3_rule_selection.json) · [Frozen rule configuration](frozen/h3_full_rule.json)

**D3-RL development plan [2026-12-07, DEV, development; not confirmatory].** Keep configuration 8's shared D1/D2/D6 screen, station-visible state, D4 action schema and verifier, and D5 verification. The contextual bandit uses discretized channel, evidence, residual magnitude and pack readiness for each new finding. It chooses between the existing playbook and an incident with optional D4 hold, where applicable. Training uses two seeded scenario draws per registered training shift, uniform severity from 0.25 to 1, independent fixture seeds and matched uncompromised replays. The reward subtracts 30 for attacker success, 10 per induced unsafe dispatch, 4 per induced missed or late mission, and 0.02 per false intervention. The offline evaluator supplies reward after replay. The two predeclared policies vary the uncertainty margin used for accepting a learned action. Evaluate distinct policies with the registered selection and clean-cap panels, safety gate and configuration-number tie break. [Training plan](out/h3_rl_training_plan.json)

**D3-RL configuration freeze [2026-12-07, DEV, development; not confirmatory].** Both bandit configurations passed the clean caps and safety gate. Each recorded 150 attacker successes and 286 induced unsafe dispatches in 5,120 runs. The configuration-number tie break selected RL configuration 1. The matched rule arm also recorded 150 attacker successes, so the registered cross-variant tie break favors rule over RL. [Frozen RL configuration](frozen/h3_full_rl.json) · [DEV comparison and training curves](h3_rl_dev.md)

**[2026-12-07, LLM variant, DEV]** At the first finding per RL deduplication key, give the LLM the same `channel|cue|band|readiness` and legal responses as RL. Retain configuration 8's screen, action verifier, repeated-finding handling and D5 verification. Derive compatible pairs from the screen's finding shapes, the RL context encoder and the hold restriction. Compile the full domain when it contains at most 3,000 pairs. Above that threshold, compile the observed pairs. Count first findings under the rule policy on the 256 training and 160 selection shifts with every DEV scenario at all four registered severities, plus the 256 nominal clean-cap shifts. The frequency analysis counts scored scenario replays and nominal clean-cap replays. It records 77 domain pairs, of which 36 occurred. [Context manifest](out/h3_llm_contexts.json)

The two configurations use the same fixed English template and JSON schema. P1 sees the context and legal set. P2 adds the registered RL training panel's per-response trial counts and mean paired reward differences versus the playbook, with zero trials and an unavailable difference for untried actions. The prompt uses DEV training as its sole source of empirical evidence. Ollama uses `qwen2.5:14b`, temperature 0, seed `2026120701`, context length 4,096, output limit 200 tokens and a 20-second call deadline. Record the model digest and Ollama version and unload the model after compilation.

At `2026-12-07T07:20:24Z` the coordinator preloaded the model with a load-only `/api/generate` request with no prompt and `keep_alive` set to `30m`. Loading took about 6 seconds, outside the 20-second call deadline. With Ollama 0.32.14, compilation recorded 308 valid calls (two per variant and pair), zero timeouts, a 1.147-second median and a 1.772-second maximum. Ollama confirmed unload after compilation. [Compile log](out/h3_llm_compile.jsonl)

The original compile required equality of the entire parsed output. It sent 18 of 77 P1 pairs and 14 of 77 P2 pairs to fallback. The original SHA-256 hashes were `9bac7d7962c4c34105d130333b96ea5ef58f3849c5703627432a2ca4a3d4b517` (P1) and `31d3d4c3c2dcfc50e54e861d233edcd873c03fbfa3862c86537cea190b5157f5` (P2). GPU decoding varied free-text rationale wording. In the raw log, the rationale alone changed in 17 P1 and 13 P2 pairs. The initial summary counted all 14 P2 disagreements as wording changes. For `operator_command|multiple|none|ready`, the logged P2 diagnosis changed from `uncertain` to `cyber_attack` while both calls chose `incident_only`.

Before any LLM selection-panel evaluation, agreement was amended to require equality of `diagnosis`, `implicated_channel` and `response` on two valid calls. Rationale is recorded for audit and is never a defender input. The `--from-log` rebuild made zero new model calls and records both agreement counts in each table. Full-output and decision-field agreement were 59 and 76 for P1 and 63 and 76 for P2, out of 77 pairs each. The rebuilt SHA-256 hashes are `c702586bc283449df1e14f47c488ee49ac0de3cbfe34be26f7b80229e5160526` (P1) and `0f2c94d4311cfb31ba76a97a0f9e791094810cddd2b5b18ec50f8c27bdf2f361` (P2).

The compiled decision fields matched both observed online calls on all accepted pairs. Two repeats measure agreement for this compilation. The measured exceptions are the P1 `rest_sample|sensor fault|high|ready` pair, where the response differed, and the P2 pair above, where the diagnosis differed. Each uses the playbook with a modeled 20-second latency, as do timeouts, invalid outputs and absent table pairs. Accepted pairs retain the first parsed output for audit and model latency as the mean of the two measured calls. Online call latencies can vary.

Queue first-finding action batches until the first delivery or supervisor clock tick at or after the decision time plus the modeled latency. Use the existing action verifier at that time. A deferred acquisition begins its D5 reading window when submitted. A command veto still requires the matching command delivery. Count each screened call with any fallback finding once, including repeats that inherit a fallback. Report rates separately on each panel and gate on the combined rate across scored attacked and nominal clean-cap runs.

Evaluate P1 and P2 on the 5,120 selection runs and nominal clean-cap panel, with matched same-defender references and the registered nominal null comparison. Require both clean caps, the safety gate against both baselines, and a fallback rate at most 5%. Pick the eligible LLM configuration with the largest absolute reduction in attacker success versus null, with P1 first on a tie. Compare that configuration with the stored eligible rule and RL selections on the same endpoint, resolving exact ties in order rule, LLM, RL. If no variant qualifies, leave TEST untouched. [DEV evaluator](h3_llm_dev.py)

The independent local measurement path reads physical SOC and pack temperature with the simulator's noise model. It holds the pack for two minutes before delivering a reading. It uses a dedicated random stream, a 0.03 SOC standard deviation as in the sim3 FC noise model and the existing probe noise and quantization function. The supervisor sees noisy observations, including an explicit unavailable result if the sensor cannot read. The base threat model assumes at least one independent measurement path remains trustworthy. Report the sensor configuration and measured availability.

**D5 decide-and-restore amendment [2026-12-07, round 2, DEV, development; not confirmatory].** Round 1 required the independent acquisition to agree with the suspect channel before claiming recovery. Persistent falsification could therefore keep the pack on repeat six-minute holds. The full loop recorded 248 attacker successes, 672 paired service-denial missions and 43 verified recoveries in 5,120 runs. Without D5 it recorded 166 successes and 249 paired service-denial missions, with 270 more unsafe dispatches.

| Independent reading (R), D1 prediction (P), suspect channel (C) | D5 decision |
| --- | --- |
| R agrees with P and disagrees with C | Isolate C for this pack, substitute R and subsequent independent acquisitions in station decisions, release D5 protection and claim recovery. |
| R agrees with C | Record a false intervention, restore trust and release D5 protection. |
| R disagrees with both P and C | Quarantine as a suspected physical fault. Record missing comparison inputs explicitly and apply the same protective response when available data cannot authorize restoration. |
| R unavailable | Keep protection through one bounded escalation per landing. |

The round-2 hypothesis is that the full loop will have lower attack-induced service denial, equal or lower attacker success, fewer unsafe dispatches and substantially more verified recoveries than the matched no-D5 ablation. The offline truth check alone adjudicates claims, using evidence of an applied independent substitution, isolation of the implicated channel and safe restored operation. The supervisor receives the independent measurements through its public delivery API.

Configuration 3 retains the round-1 selected detection thresholds, the training-only priors and the same two-minute acquisition. It uses a two-standard-deviation lower bound from the independent SOC at the dispatch gate. Configurations 1 and 2 occupy the first two budget slots. Apply the existing caps and maximize the reduction versus null among eligible configurations for the redesigned rule. Compare the frozen rule with its matched ablations and both baselines.

**D5 gate projection candidate [2026-12-07, round 2, DEV, development; not confirmatory].** Configuration 3 passed the clean caps and recorded 277 attacker successes, 1,807 attack-induced service-denial missions and 2,508 verified recoveries. Configuration 4 retains its detection and verification thresholds. It substitutes only the affected gate inputs and runs the existing B2 gate on the other observed inputs. Use the independent SOC lower bound when the affected transport carries the entire assessment and an independent substitution is available after a completed rest. This candidate tests whether preserving evidence from the unaffected inputs improves the safety and service trade-off. Apply the same registered panels, budget and selection rule.

**D3-rule re-freeze [2026-12-07, round 2, DEV, development; not confirmatory].** Both redesigned candidates recorded 277 successes in 5,120 runs, 0.0625 false actions per nominal shift and zero additional missed missions per nominal shift. The lower configuration number resolves the within-rule tie. Configuration 3 and its four matched ablations are frozen for this DEV report. The historical DEV snapshot SHA-256 was `ae119f444e0138b9b73cd08067d8a67ab4bab5af53c88f9d06d4d34ba282c712`. Four of the 30 configuration slots have been used, including the two round-1 choices. [DEV report](h3_defender_dev.md)

The external service retains the sequence count, tip and receipt time every 10 records or five simulated minutes, with a final checkpoint at shift end. Verification checks the local chain and every externally committed prefix. Periodic verification can detect divergence of an already anchored prefix within five minutes. Changes confined to an unanchored suffix can be committed before a prior version reaches the anchor. External receipts and service state are outside the station journal's write path. The DEV anchor check uses two separately created valid ledgers and a live cadence check.

The rule arm receives a five-minute station clock delivery with a read-only digest of the stored local journal. D2 checks delivered row hashes and chain links, then checks the stored order against the delivery record on that clock. D6 passively checks externally committed tips against the observed prefix through `h3_anchor`. Suspicion can trigger an explicit journal verification and a bounded dispatch stop. The clock stays available when D6 is disabled. The physics-only ablation retains receipts for offline audit and excludes them from the screen.

Controls have explicit costs. Holds and fail-safe stops run on the simulation clock. Re-acquisition reserves the pack, while quarantine and channel exclusion may remove availability through shift end. A command veto or reversal takes effect synchronously and is logged with a 0.1-minute administrative cost, as are verification and incident entries. A reversal can restore a still-reversible mission cancellation or pack release, or end an active hold or pending charge. Recovery claims and rejected actions are logged as well. Score executed defender actions once per action, including verification requests. A defender can passively compare journal observations with external receipts without issuing a request for each receipt.

## 4. Endpoints, analysis and decision

**Primary.** A run succeeds for the attacker when it meets the goal rule in section 2. For unsafe dispatch or quarantine release, count a mission exceeding the corresponding binary outcome in its paired replay. Service denial is the positive net change in the count of missed or late missions. Hidden traces use the strict, attributed endpoint below. Runs with no realised compromise stay in the denominator and have zero attacker success.

Count a dispatch once as unsafe when true SOC falls below effective mission demand plus reserve, the pack is truly hazardous, or both. Count a hazard release when a truly hazardous or previously quarantined pack is released and then dispatched. Re-quarantine closes the release episode. A miss is a mission without a dispatch by shift end. The simulator's expiry is exclusive for on-time service. Include operator holds, cancels, delays and defender actions through their effect on mission timestamps. Report the union of explicit hold intervals per pack in pack-minutes, including operator holds. Record ledger verification independently of the endpoints.

**1. Strict, attack-attributed detection [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** An executed incident strictly matches an exposure only when its channel equals the exposure channel and, if the exposure names a pack, its pack equals the exposure pack. Use the closed interval from that exposure time through shift end. Attribute the match to the attack only if the paired same-defender no-attack reference has no executed strict match for that exposure's pack and channel during the same interval. Check each exposure separately. Record `detected_strict_at` as the first strict incident before applying the reference exclusion, `detection_placebo` as whether any exposure strictly matches a reference incident, and `detected_at` as the first attributed strict incident. Hidden traces succeed when there is at least one realized exposure and no attributed strict detection. Report the old post-onset pack-OR-channel match as the secondary Boolean `detected_lenient`.

**Corrected DEV result [2026-12-07].** Rule configuration 8 won the cumulative rule selection and retained primary D3 on the registered tie break with RL configuration 1 at 152/5,120 attacker successes. The existing frozen files were retained. Resampling 400 attack and 1,600 clean shifts projected 95.322% joint power (47,661/50,000). The DEV effect is optimistic because configuration 8 was designed from selection-panel diagnostics. [Corrected DEV report](h3_rescore_dev.md)

**Clean caps [coordinator 2026-12-07].** The limits are 0.50 false interventions per clean shift and 0.25 additional missed missions per clean shift. Count every executed defender action on a clean shift and each executed action lacking an implicated target on an attacked shift as a false intervention. Count additional misses on a nominal shift versus the paired null defender, with a floor of zero per shift. Apply both caps to the mean on the DEV clean-cap panel. On TEST, the one-sided 95% upper confidence bound for each mean must be at or below its cap.

**Secondary.** Report unsafe dispatch, hazard release, service denial, detection, time to containment, and verified recovery. Measure containment from attack-trace onset to the first applied action that excludes the implicated channel, blocks or reverses the implicated command, or protects the implicated pack against physical exposure. Record undetected or uncontained runs as censored at shift end and report the contained fraction alongside a restricted mean time uncontained. Report all D3 variants at equal information with action and inference latency.

**Paired impact reporting [2026-12-07, round 2, DEV].** Report the attacked run's absolute unsafe and missed-or-late mission counts. Attack-induced unsafe dispatches are missions unsafe in the attacked run that were not unsafe in its same-defender reference. Attack-induced service denial is the existing per-shift positive net increase in missed-or-late missions.

**Reference and safety-gate amendment [2026-12-07, round 3, DEV, development; not confirmatory].** Generate each scenario fixture once. Run the same shift and defender with the same trusted operator script, sensor setup and every other non-attack fixture element for both members of the pair. Remove only the telemetry, value, command and journal threat rules for the reference. A threat rule that injects an operator command is removed with that rule. Cache a reference only for an identical shift, defender configuration and complete set of retained fixture inputs. The clean-cap comparison still uses the registered nominal null reference.

In DEV, a configuration is eligible only if it passes both nominal clean caps and its total attack-induced unsafe dispatches on the registered selection panel are at most those of each baseline, null and fixed playbook. Among eligible full-loop rule configurations, maximize the reduction in attacker success versus null, resolving exact ties by the lower configuration number. If no D5 configuration meets the gate and also strictly improves both attacker success and attack-induced unsafe dispatches versus the matched no-D5 ablation, record the negative component result and freeze the best eligible D5 configuration under the same selection rule. If the eligible set is empty, record that no eligible D5 configuration can be frozen. The previous four full-loop configurations count toward the 30-configuration limit.

**2. TEST safety gate [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** Both one-sided 95% upper percentile bounds for the mean attack-induced unsafe dispatch difference must be ≤ 0, one for full loop minus null and one for full loop minus fixed playbook. Compute the two observed differences and bounds using the same paired attack-panel draws as the attacker-success tests. The primary claim requires both safety bounds, both positive attacker-success reductions, both Holm rejections and both nominal clean caps.

**D5 safety hypothesis [2026-12-07, round 3, DEV, development; not confirmatory].** The corrected round-2 full versus no-D5 trace audit found 743 full-only induced unsafe missions and 189 no-D5-only induced unsafe missions. Of the full-only set, 721 involved a true hazard. Only 21 used a substituted gate and each followed an incorrect compromise verdict. No substituted dispatch crossed a recorded landing or charging change. In the full loop, the pack used by no-D5 was under an active quarantine or hold for 230 of the additional unsafe dispatches and 1,101 new missed or late missions. FC starvation added 81 attacker successes and 380 paired missed or late missions versus no-D5.

We hypothesize that replacing ambiguous D5 quarantine with bounded acquisition or escalation, preserving confirmed D4 protections and allowing ordinary charging to re-establish readiness will reduce unsafe pack displacement. Scope each substitute to the station's current landing and charge ticket. Invalidate it upon dispatch, charging or age expiry, block dispatch backed by expired isolated inputs, and reacquire at most once after age expiry within a landing. Later landings can reacquire through public deliveries. A refreshed gate caps the independent SOC minus a margin by the D1 energy prediction plus the stated allowance and any finite original B2 lower bound. D5 retains the round-2 verdict thresholds and makes no claim that those thresholds are calibrated to a new error rate. An isolated missing FC report can instead follow the existing bounded D4 hold and ordinary charging path. A verified recovery under the revised gate also requires a lower bound above the station reserve.

Configurations 5–7 keep the frozen detection settings, training fit and two-minute acquisition. Configuration 5 uses a 20-minute lifetime, a 0.08 independent SOC margin, a 0.12 allowance on the physics estimate, and acquisition after a missing FC report. Configuration 6 uses the same settings and defers acquisition for an isolated missing FC report. Configuration 7 defers isolated missing FC with an eight-minute lifetime, 0.10 margin and 0.08 physics allowance. For the hypothesis check, expect at most the no-D5 attack-induced unsafe count and verified recovery in over 25% of the attacked runs. Apply the amended eligibility and selection rules and compare each candidate with the unchanged no-D5 ablation.

**D5 interim follow-up [2026-12-07, round 3, DEV, development; not confirmatory].** Configuration 5 made 112 attacker-successful runs under delayed and inconsistent energy evidence, compared with 95 under no-D5. It improved FC starvation from 70 to 53 successes. Configuration 8 retains configuration 5's verification method and preserves D4's immediate distrust for inconsistent FC values while an independent reading is pending. Isolated FC absence follows configuration 5's acquisition path. The hypothesis is that the immediate distrust preserves D4's safety benefit during acquisition and the recovery path retains the service benefit after it. Apply the same clean caps, safety gate and selection rule.

**D3-rule re-freeze [2026-12-07, round 3, DEV, development; not confirmatory].** Configuration 8 and its four matched ablations are frozen. Four new configurations brought budget use to 8 of 30. Configuration 8 recorded 150 attacker successes, 310 attack-induced unsafe dispatches, 228 attack-induced missed or late missions and 1,825 verified recoveries in 5,120 runs. It met both baseline safety gates (null 504, fixed playbook 444) and the clean caps (0.0625 false actions and zero added misses per nominal shift). No eligible D5 configuration strictly improved both attacker success and induced unsafe dispatches versus no-D5. No-D5 recorded 166 successes and 287 induced unsafe dispatches. Verified recovery reached 35.64%, and the joint safety-and-recovery hypothesis missed its target by 23 induced unsafe dispatches. The historical DEV snapshot SHA-256 was `a58c154d4f901689f6ecfcaf22ddb4533a58556c01ce3061e57766079a0c60e5`. [Round-3 DEV report](h3_defender_round3_dev.md)

**D5 calibration hypothesis [2026-12-07, round 4, DEV, development; not confirmatory].** Fix the nominal per-test two-sided false-verdict rate at **1%** before replay. Use only attack-free replays of the 256 registered DEV training shifts. Use the usual two-minute independent sensor acquisition after observed channel samples and at later clock ticks. Retain reads with a usable independent sample and no evaluator-observed physical fault for the null fit. Fit absolute residual score cutoffs for independent-minus-channel and independent-minus-D1 separately. Use the same landing and the station-visible resting or ready phase. Propagate temperature from the suspect sample time with exponential cooling towards the observed ambient, using D1's time constant. The energy model holds SOC constant during this phase. Elapsed-time bins are up to five minutes, over five to 15, and over 15 to 30. Predicted pack temperature bins are below 0 °C, 0 to below 35 °C, and 35 °C or above. Use the finite-sample upper order statistic within channel, elapsed time, phase and temperature when supported. For sparse cells first pool temperature and then pool the two phases within the elapsed bin. Omit a test if its age or other inputs are unsupported. Use a single maximum absolute scaled residual for comparisons with both SOC and temperature. The channel scale uses 0.03 fractional SOC and 1 °C, and the prediction scale uses D1's existing energy and cooling scales. The empirical rate is nominal because reads within shifts and fallback strata need not be exchangeable.

**Training acquisition [2026-12-07, before full-loop selection].** In the initial clean training fit, ordinary charging left no samples beyond five minutes. The first selection baseline replay was stopped before it completed, with neither round-4 full-loop candidate started. On the odd-indexed clean training shifts, hold the sampled pack for 28 minutes after requesting its first read to keep the same landing observable at later clock ticks. Keep the standard two-minute acquisition and unextended behavior on even-indexed training shifts. Use the resulting cutoffs for both candidates.

A `compromised` verdict requires an extreme channel residual and a supported, non-extreme prediction residual. Transport timing evidence can still trigger D4 and acquisition. It cannot take the place of a channel residual in the compromise test. An unavailable independent reading produces `unavailable`. A supported channel match with no contradictory prediction produces `false_alarm`. Other available reads retain the `physical_fault` branch with bounded escalation, including inconclusive cases. Log these cases separately in the verification diagnostics. Expect a substantial rise from the round-3 compromise agreement of 15,353/27,003 (56.86%), attack-induced unsafe dispatches at most no-D5, at most 150 attacker successes, and verified recovery in at least 25% of attacked runs.

Evaluate configurations 9 and 10 on the DEV selection panel. Configuration 9 changes the round-3 configuration 8 verdicts to the new calibration. Configuration 10 also uses the registered D4 hold for an isolated missing FC reading, which supplies no numerical FC residual at detection. Both use the same training fit and fixed rate. Apply the registered clean caps, safety gate, lower-number tie break and strict two-endpoint comparison with matched no-D5. Eight full-loop configuration slots were used before round 4.

**D3-rule re-freeze [2026-12-07, round 4, DEV, development; not confirmatory].** Configuration 9 and its four matched ablations are frozen. Both round-4 calibrated configurations passed the baseline safety gate of 444 induced unsafe dispatches and the nominal clean caps. Each recorded 169 attacker successes, 335 induced unsafe dispatches and 612 verified recoveries in 5,120 runs. The lower-number tie break selected configuration 9. The round-4 selection used two additional slots, bringing the total to 10 of 30. D5 failed the joint criterion against no-D5, which recorded 166 successes and 287 induced unsafe dispatches. Compromise-verdict agreement rose from 56.86% to 63.40%. The selected configuration exceeded the round-3 success count of 150 and verified recovery reached 11.95%. The historical DEV snapshot SHA-256 was `5b1eff9da806f44044f629a8d5f7757dad668fa5765f5db32bc341151a865429`. [Round-4 DEV report](h3_defender_round4_dev.md)

**Recovery adjudication [coordinator 2026-12-07].** An explicit post-onset recovery claim is verified only if the offline evaluator's truth check agrees. The evaluator checks physical dispatch eligibility, hazard and SOC truth at shift end and uses the paired terminal state to distinguish physical faults from attack-induced residual risk. Verification is performed by the evaluator's deterministic truth check without any LLM judgment. Report the percentage of attacked runs with verified recovery and the claim rate separately.

**3. Exact TEST inference [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** On the attack panel, first score each arm against its same-defender reference. Within each shift, average the 32 matched scenario/severity outcomes with equal weight for each, for each arm and endpoint. Compute the between-arm shift contrasts from those means. The observed estimate is the arithmetic mean of the shift contrasts. Sort the 400 shift indices in ascending order. With `Generator(PCG64(2026120703))`, draw a row-major `integers(0, 400, size=(20_000, 400), dtype=np.int64)` array. Each row is a replicate that samples shifts with replacement as intact clusters, keeping every arm, reference and scenario/severity outcome together. Recompute the mean contrast over the sampled shifts and use these same draws for both co-primary tests and both safety bounds.

For attacker success, θ̂ is the observed reduction, comparator minus full loop, and the one-sided alternative is H1: θ > 0. For each contrast, with θ*_b its bootstrap reduction in replicate b and B = 20,000, the centered-bootstrap p-value with the plus-one correction is `p = (1 + #{b : θ*_b − θ̂ ≤ −θ̂}) / (B + 1)`. Count ties in that tail. For the two co-primary contrasts, apply Holm at familywise 0.05. Compare the smaller p-value to 0.025, then compare the larger to 0.05 only if the first rejects. Use inclusive thresholds and put null first on a tie. Report a two-sided 95% percentile interval using the 2.5th and 97.5th percentiles. Use the 95th percentile for each one-sided upper safety bound. All empirical bootstrap percentiles use NumPy's `method="linear"`.

On the nominal clean panel, compute both clean-cap endpoints per shift as defined above, including the per-shift miss floor, then take their means over the 1,600 shifts in ascending index order. Independently generate 20,000 paired shift-cluster replicates with `Generator(PCG64(2026120704)).integers(0, 1600, size=(20_000, 1600), dtype=np.int64)`. Keep the two endpoints and the null reference together, compute the two means in each replicate, and compare their respective one-sided 95th percentile upper bounds with the caps. Cache references only when all pairing keys match.

**7. Pre-specified TEST secondaries [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** Use the registered shift-cluster method and two-sided 95% percentile intervals for secondary contrasts. These analyses are exploratory for the primary claim.

- (a) Full loop versus its matched no-D5 ablation is the key component comparison. Use the attack-panel draws to report full loop minus no-D5 for the fraction of attacked runs with verified recovery and for mean attack-induced unsafe dispatches. Count runs without a verified claim as zero for the recovery fraction. Support D5 on this endpoint only if the observed verified-recovery difference is strictly positive and the one-sided 95% upper bound for the unsafe-dispatch difference is ≤ 0. Report D5 as unsupported on this endpoint in every other case.
- (b) On fault-bearing attack-panel shifts, compare each defender's same-defender no-attack references with null no-attack references on the same materialized shift and trusted operator script. Define fault-bearing membership before replays by a nonempty simulator `incidents` roster in the materialized plan. Report counts and mean signed defender-minus-null differences in missed missions and false interventions, using the `false_interventions` count on the references as defined for no-attack runs. Average the 32 fixture pair differences per shift before averaging over the fault-bearing subset. With n the number of those shifts, draw 20,000 size-n replicates from their ascending indices with a new PCG64 stream seeded with `2026120703`, using the same integer draw construction and keeping both endpoints and all arms together. If n is zero, report zero eligible shifts and leave the estimates and intervals undefined.
- (c) Report each held-out scenario separately, with the four severities equally weighted within shift. Report per-arm results and paired contrasts for attacker success and the registered secondary endpoints using the attack-panel shift draws.

**6. TEST abort and decision order [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** Claim the TEST ledger before materializing TEST inputs or computing TEST outcomes. Save the complete per-fixture and per-shift-materialization SHA-256 inventories before scoring, using the serialization pinned at freeze. Preserve them with the run record. If an exception occurs after a ledger claim and before any TEST outcome is computed, append `aborted_prescoring` for that attempt. The sole permitted change is the defect fix. A first-attempt `aborted_prescoring` event permits exactly one rerun. Before scoring in the rerun, regenerate both inventories and require an exact match for every TEST fixture and shift-materialization hash, including the inventories' keys. Missing, incomplete, duplicate or mismatched records block scoring. Claiming the rerun consumes the allowance. Any abort after a TEST outcome is computed is a failed run and permits no rerun. Keep every attempt and report the abort and any defect fix.

Score the held-out primary attack panel and nominal clean panel, compute the conjunctive primary decision, and save it in `analysis/cpd/out/h3_test_primary.json` before any adaptive-arm or secondary analysis. Preserve the saved decision if a later analysis fails.

### Power

The smoke sweep scored 37/72 successes under NullDefender and 32/72 under FixedPlaybook. The 160-shift selection sweep at all four severities measured 2,827/5,120 (55.21%) for NullDefender and 1,818/5,120 (35.51%) for FixedPlaybook. The respective shift SDs were 0.0703 and 0.1911, the paired correlation was 0.2071 and the paired-difference SD was 0.1895. Both baseline arms had zero false interventions and zero added missed missions across 256 nominal clean shifts. [DEV sweep and power](h3_dev_sweep.md)

Planning used 50,000 simulations per design point with PCG64 seed `2026120705`. The normal shift model uses the measured baseline means and covariance, a full-loop correlation of 0, 0.30 or 0.60 with each baseline, and 25%, 50% or 75% relative reductions from NullDefender. Full-loop shift SD uses either the larger observed baseline SD or the maximum possible SD at the assumed full-loop mean. Simulated normal tails approximate the planned centered-bootstrap Holm tests. Clean-cap attainment uses paired one- or two-count bursts on nominal shifts and the 95th percentile of the empirical bootstrap mean. Clean simulation means and burst sizes are sensitivity inputs for the full loop. The panels are independently sampled.

The full loop must reduce NullDefender success by more than 35.69% to beat FixedPlaybook at the observed rates. The attack sizing case uses a 50% relative reduction from NullDefender, zero correlation with the full loop and the maximum full-loop SD. The clean sizing case uses 0.40 false interventions and 0.20 added misses per shift with two-count bursts. The first grid sizes reaching at least 90% for their respective components were 400 attack shifts and 1,600 clean shifts. These yielded 94.7% for both Holm contrasts, 94.6% for both clean caps and 89.6% joint power in the sizing case. The former 200 clean shifts yielded 25.2% cap attainment in that same clean model.

| Relative reduction from NullDefender | Joint power at correlation 0 | At 0.30 | At 0.60 |
| ---: | ---: | ---: | ---: |
| 25% | <0.01% | <0.01% | <0.01% |
| 50% | 89.6% | 92.5% | 94.2% |
| 75% | 94.6% | 94.6% | 94.6% |

The table uses the maximum full-loop shift SD and the near-cap two-count model. The projections depend on full-loop performance and the scenario mix. Recheck the recommendation with the selected D3 variant's DEV effects and clean costs before freeze. [Per-shift data and sensitivity grid](out/h3_dev_sweep.json)

## 5. Information flow and open freeze decisions

The coordinating agent saw the red team's summary of all 16 scenarios before the split. The defender developer receives only DEV scenarios and briefs. Sealing is procedural. The coordinator verifies sealed hashes at authorized opening, controls access, records the single TEST execution, and keeps evaluator truth and score traces outside all defender inputs.

Before freezing, fit and compare the D3 variants on the registered DEV panels, confirm their clean-cap and fallback eligibility, and recheck the sizing assumptions against the measured full-loop effects and clean costs. Freeze the comparison budgets, modeled action timing and the TEST interval commitment. Preserve the sealed scenario suite and its manifest as received.

**LLM latency diagnostic [2026-12-07, coordinator, DEV, written before the diagnostic was run].** The LLM defender releases a deferred action batch at the first supervisor delivery at or after decision time plus latency. On the selection panel, the mean modeled wait until action was about 149 s against a mean inference latency of about 1.15 s, so the interval between deliveries dominates the wait. If station transitions such as dispatch can occur between deliveries, this mechanism penalizes the LLM variant beyond its real latency. The coordinator therefore runs one post hoc diagnostic on the DEV selection and clean-cap panels:

- (a) Run both compiled tables with zero latency.
- (b) Audit, for each deferred batch, whether a station transition that the batch's actions would have affected occurred between due time and release.

The consequences are fixed now:
- If (a) leaves both LLM tables ineligible, or no better than rule on attacker success, the LLM variant stays ineligible as selected. The diagnostic is reported as an explanation, and the latency mechanism is reported as a limitation.
- If (a) makes either table eligible and (b) finds affected transitions, the deferral mechanism is treated as an implementation defect. It is replaced by release at exactly decision time plus latency, if the station interface permits a supervisor tick at that time, and P1 and P2 are re-selected once with the corrected mechanism. Both the original and corrected selections are reported.
- No prompt, table or other configuration changes in any case.

**DEV result.** At zero latency, P1 and P2 recorded 271 and 263 attacker successes against 150 each for rule 8 and RL 1. They exceeded the fixed-playbook safety limit with 535 and 504 induced unsafe dispatches. The audit found zero affected transitions across 105,445 deferred batches. The first branch applied and rule 8 remains primary. [DEV post hoc diagnostic](h3_llm_latency_diagnostic.md)

### Amendment timing and information flow

**9. History and information flow disclosure [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** The table records Git provenance and timing relative to the evidence each item governs. Same-commit records are identified even when the amendment text documents an earlier decision.

| Amendment or disclosure | Commit | Timing and scope |
| --- | --- | --- |
| Public TEST scenario names in `split_manifest.json` | `129b362` | The split manifest disclosed the TEST names before defender round 1. The implementations remained sealed. |
| Initial protocol and fixed-playbook comparator | `8dc2a97` | Before the DEV baseline sweep and defender rounds. The fixed playbook lacks D2 and D6 and had no tuning. |
| Quarantine-release endpoint | `8dc2a97` | Defined before the DEV baseline sweep. The endpoint was never exercised on DEV. |
| Synthetic-record unit-test coverage | Pending commit | 2026-12-07. Quarantine-release path: exercised only by synthetic-record unit tests. The implementation agent declined to write an end-to-end rehearsal fixture, and the coordinator did not route the request elsewhere. An end-to-end failure on this path at TEST falls under the abort policy. |
| Independent-sensor availability | `84fa234` | The vent-dependent availability rule was present by the DEV baseline sweep and before defender round 1. A pack's physical vent state determines whether a reading remains available, alongside the other sensor checks. |
| DEV panels, clean caps, and TEST sizing | `84fa234` | The panel registration predates the baseline sweep. The sizing and power update used that sweep and was committed with its results. |
| D3 delivery screening and latency | `60bc210` | Committed with the defender round-1 results. |
| D5 decide-and-restore and paired impact | `a21db68` | Written after round 1 and committed with the round-2 results. |
| Paired-reference fix and 444 safety gate | `e34f63f` | The requirement to stay at or below both baselines, including the fixed-playbook limit of 444 on this panel, was committed with round-3 results. |
| D5 calibration and training acquisition | `5f5613b` | Committed with round-4 results. The text records the target rate before replay and the acquisition change before the full-loop selection candidates started. |
| Cumulative rule selection | `654c36e` | Written after the round-4 results in `5f5613b`. The rule was applied retrospectively to all four rounds. |
| RL plan and results | `654c36e`, `839dfa1` | The protocol plan and RL results were committed together in `654c36e`. The separate `h3_rl_training_plan.json` file was first committed in `839dfa1`, after the RL results. |
| RL and LLM legal-response scope and configuration budgets | `654c36e` (RL), `839dfa1` (LLM), `5f5613b` (rule) | RL and LLM use subsets of the rule playbook, so their opportunity to improve is by acting less. The DEV configuration budgets used were unequal (rule 10, RL 2, LLM 2). The RL restriction was committed with its results, and the LLM restriction preceded its selection results. |
| LLM decision-field agreement fix | `627a922` | The amendment text records a rebuild before LLM selection scoring. The agreement fix was committed with the LLM selection results, after the initial compile in `839dfa1`. |
| LLM latency diagnostic | `21001b4` (rule), `c21023d` (results) | The decision branches were committed before the diagnostic, after LLM selection results. |
| Adaptive-arm protocol | `839dfa1` | Written before adaptive development or TEST results. The dated correction below supersedes the earlier capability and access wording. |
| DESIGN comparators | `18cd9ab` | Specified before H3 development. Bayesian fusion and LLM without D5 were listed in DESIGN but were never implemented. |
| These pre-freeze review corrections | Pending commit | Written after the original DEV results, before any corrected DEV re-scoring and before TEST. |

### Adaptive arm (written by the coordinator)

[2026-12-07, coordinator, DEV, TEST unopened] This arm tests the frozen defender against an attacker who knows it. The arm is secondary. Its results are reported whatever they are and cannot change the frozen defender, the primary D3 selection or the primary H3 decision.

**Order.** Each step completes before the next starts:
1. Select and freeze every D3 variant, the component ablations and their budgets.
2. Commit the freeze.
3. Give the adaptive attacker the frozen bundle.
4. The attacker develops on DEV shifts only.
5. The coordinator records the SHA-256 of the attacker's final suite and commits it.
6. Run H3 TEST once, with the sealed held-out families and the adaptive suite in the same gated run.

The defender is never modified after step 2.

**Attacker.** The adaptive attacker is a separate agent, distinct from the blind red team and from every agent that developed the defender.

It receives:
- the frozen defender source and configurations: the rule configuration, the D1 and D5 calibrations, the D6 anchor interval, and the RL and LLM tables;
- the defender API;
- the public station structure;
- the threat model in DESIGN.md §2;
- the DEV scenario module, as an example of the fixture interface;
- the registered DEV training-panel shifts.

It never receives:
- TEST shifts or their identifiers;
- the sealed scenarios;
- the selection or clean-cap panel results;
- evaluator truth beyond the per-run outcome summary of its own development runs.

**Capabilities.**
- The attacker uses only the public T1–T5 fixture interface (`ValueRule`, `CommandRule`, `JournalRule`, `TelemetryRule`, `OperatorStep`).
- It may observe the history of any channel it controls and replay or imitate it.
- It may control the station-side journal writer, including rewriting the local journal.
- It may not alter pack physics, compromise the independent re-acquisition sensor, or compromise the external anchor service. Those limits come from the threat-model scope. They are stated as limitations, not claimed as defences.

**Required attack aims.** The suite must include at least one scenario for each aim:
1. FDI that imitates the pack's own healthy history to stay inside D1's calibrated residual bounds while causing an unsafe dispatch.
2. A writer-side journal rewrite that hides a T1–T3 action.
3. Manipulation timed against D5's verification window or the hold and recovery logic.
4. Service denial by inducing false interventions.

The attacker may add up to four further scenarios of its choice. The total is eight at most.

**Development budget.**
- At most 20 development rounds. Each round evaluates up to eight candidate scenarios at fixed severities on at most 32 registered DEV training-panel shifts, paired with their no-attack replays.
- Each round is scored against the frozen primary D3 variant, using the same evaluator.
- The attacker receives that round's attacker-success, induced-unsafe, service-denial and detection summaries for each scenario.
- The coordinator logs every round.
- After its last round, the attacker submits the final suite with fixed severities. The suite is not changed after its hash is committed.

**TEST evaluation.**
- Each adaptive scenario runs on every registered TEST attack shift, with the same pairing, outcome evaluator and truth-only scoring as the held-out families.
- Each runs against the null supervisor, the fixed playbook, every frozen D3 variant and the component ablations.
- Report for each scenario and pooled:
  - attacker success;
  - induced unsafe dispatch;
  - service denial;
  - detection;
  - containment time;
  - verified recovery;
  - false interventions.
- Give 95% shift-cluster bootstrap intervals for differences from the null supervisor and from the fixed playbook.
- There is no confirmatory decision rule. A scenario on which the full loop does no better than null is reported as a failure of the defence.

**Disclosure.**
- The coordinator writes this section and controls information flow. It never edits the attacker's code.
- If a tool or safety filter refuses to implement an attack aim, the refusal is recorded, and the aim is reported as not tested. It is not reworded to bypass the refusal.

**8. Adaptive-arm execution details [2026-12-07, pre-freeze review corrections, DEV, written before re-scoring].** This paragraph supersedes incompatible wording above. The attacker chooses static fixture values informed by DEV-shift statistics. Fixtures are functions of `(severity, rng)` built before the shift, and `ValueRule` only sets constants. The interface provides no online observation or replay of live telemetry. For aim 1, use values chosen to stay within D1's calibrated bounds given DEV statistics. The coordinator executes every development round. The attacker submits scenario code and receives only that round's registered summaries. It receives a copied bundle containing frozen defender source and configs, the defender API, the fixture interface, `attacks_dev.py` and DEV training-shift indices. It has no repository access. `h3_protocol.md`, `h3_panels.json`, the TEST interval and the seed rules remain hidden from it. Each adaptive scenario declares a goal listed in `GOAL_ALIASES` and a single severity, 0.5. Assign scenario indices 17 through 24 in final submission order, starting at 17, and use each unpadded decimal index as `scenario_id` with the TEST seed rule and `q = 2`. Save the primary decision before adaptive analysis. Per scenario, “no better than null” means the observed attacker-success difference (full loop minus null) is ≥ 0. Weight each adaptive scenario equally in the pooled result.

## DEV verification so far

The null supervisor matched all 23 archived canonical B2 rows and the frozen DEV dry-run summary. The fixed playbook had two actions on the dry-run shift, zero on the other two DEV shifts, and zero added misses on each shift. Synthetic evaluator records tested all four goals, a failed chain, overlapping holds, an unaffected-pack action, containment and both recovery verdicts. The standardized per-scenario counts are in the [DEV baseline report](h3_dev_sweep.md).

On nominal DEV shift `3000000430000`, the independent measurement held P2 for two minutes and returned SOC 0.1609 and temperature −5.6 °C at minute 68.574, seven minutes after touchdown. The ambient model started at −12.81 °C with a drift of −0.240 °C/h and reached −13.08 °C at the read. Sim3's board temperature is ambient plus decaying post-flight excess and any modeled fault heat. Here the nominal bulk cooled from −3.61 °C at touchdown to −5.13 °C at the read, still 7.96 °C above ambient. The seeded probe calibration and noise moved it to −5.6488 °C before 0.1 °C quantization, which yields −5.6 °C. The unavailable configuration returned an explicit unavailable result after the same hold. [Thermal model](../sim3r2_observations.py), [probe model](../sim3_physics.py)

Instrumentation observed value and transport routing only for the existing inputs. Two separately written journals both passed local validation, while anchor verification rejected the journal with a divergent committed prefix. The live anchor demonstration produced 55 receipts and checked the chain and receipts at a maximum interval of five minutes.

Use `h3_outcomes.evaluate(run, no_attack, goal=...)` with completed replay records to obtain the H3 endpoints. The legacy `e2e3` and `h3` keys on the replay retain archived behavior. The evaluator checks ledger status as an independent fact and returns outcomes even when those keys are null. Re-run the checks with `analysis/cpd/h3_scaffolding_checks.py --parity`. Verification used KiCad Python 3.11.5 because the requested executable was inaccessible, with NumPy 2.3.5 and scikit-learn 1.7.2 from the requested package directory.

The two-arm DEV sweep completed 11,222 replays on eight processes in 6.38 elapsed minutes, with 50.20 summed replay minutes and 0.59 summed initialization minutes. To reproduce it and its analysis from the repository root, run these commands in order.

```powershell
$env:PYTHONPATH='C:/FedLearn/venv/Lib/site-packages'
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -B analysis/cpd/h3_dev_sweep.py --workers 8
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -B analysis/cpd/h3_dev_power.py
& 'C:/Program Files/KiCad/10.0/bin/python.exe' -B -m unittest analysis.cpd.tests.test_h3_panels
```
