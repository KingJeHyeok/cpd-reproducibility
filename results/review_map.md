# Review map for the first complete draft

The locators quote the first sentence of the supporting paragraph in `access_cpd.tex`. Section numbers refer to the compiled manuscript. The supplement contains the full tables, configuration inventory, and amendment history.

| Point | Manuscript locator and disposition |
| --- | --- |
| R1 | **II. Related Work**, Table I and the paragraph beginning ?Secure audit logs tackle compromise of the logging machine.? “The method claim concerns per-pack consistency, independent response verification, and their integration in this station.” appears in **I. Introduction** and limits the novelty claim. The table compares EKF/CUSUM, station-level FDI recovery, agentic EV work, and related methods. |
| R2 | **I. Introduction**. “The closed loop is evaluated in a station simulation model.” **V-C. H3**, model provenance and fidelity reviews. “The physics specifier used literature, data sheets, physical reasoning, and engineering judgment.” **VIII-C. External validity** records the remaining fidelity and field evidence gaps. |
| R3 | **V-D. Agents and Independence**. “A separate H1 red team generated families while blind to the detector.” The next paragraphs describe H3 blind access, external ROAD provenance, and the fixed-budget adaptive arm. **V-A** and **V-C** state the holdout assignments. |
| R4 | **Unresolved for equal-budget and comparator evidence.** **V-C. H3**, Table III and following paragraph. “The design's equal-budget aim was not met in any of the three experiments.” **V-A** and **V-B** define the baselines and repairs. No tested published ROAD IDS, design-stage Bayesian fusion, or separate LLM-without-D5 arm is recorded. |
| R5 | **V-C. H3**, inference. “The raw plus-one p-value floor is \(1/(B+1)\).” **V-A**, **V-B**, and **V-C** give each study's resampling unit, count, seed, sidedness, and Holm family. H1 resamples missions within cells, H2 uses within-capture blocks for secondary inference, and H3 resamples shifts. |
| R6 | **VI-A to VI-C. Results**. “H1 was supported under the amended protocol.” “H2 was not supported.” “H3 was supported under the frozen rule and registered conjunctive decision.” **V-A** through **V-C** record freeze and launch commits. The appendix and supplement trace scoring changes and ledger events. |
| R7 | **VI-B. H2**. “H2 was not supported.” **VII. Discussion**. “The H2 component result concerns learned cross-signal relationships in observed CAN traffic.” The gated capture tie is separated from the scope of H1's same-cell measurement comparisons. |
| R8 | **VI-C. H3**, Components and alternative responders. “D5 increased verified recovery by +37.35 pp but missed its separate safety criterion.” The paragraph gives both estimates, the bound, and the unsupported decision. |
| R9 | **VI-C. H3**, Components and alternative responders. “Removing either D1 or D2 increased held-out attacker success in exploratory matched ablations.” The paragraph reports identical no-D6 outcomes and no demonstrated incremental effect. **VII. Discussion** states what the anchor verifies. |
| R10 | **VI-C. H3**, Held-out scenarios and adaptive secondary. “The adaptive secondary produced 5 failures in 8 scenarios.” Table VII lists each failure and its availability costs. **V-D** reports the used budget, selection of the submitted round, and unrecorded stopping rationale. |
| R11 | **VI-C. H3**, Defense cost. “The nominal clean-intervention mean was 0.068125 per shift.” The subsection reports fault-bearing references and pack-minutes. **VII. Discussion**. “Operators would see the implicated pack or channel, recorded incident and action, and the result of any acquisition, restoration, or escalation.” Actual operator burden is unmeasured. |
| R12 | **VI-C. H3**, Components and alternative responders. “The historical fixed playbook beat null on DEV attacker success before strict attribution was applied.” Historical DEV, corrected DEV, and TEST values are presented in that paragraph. |
| R13 | **VI-C. H3**, Held-out scenarios and adaptive secondary. “The held-out delayed-assessment family did worse with the full loop than with null in the pre-specified exploratory scenario analysis.” **VIII-B** also records this limitation. |
| R14 | **IV-C. D3**. “Rule, reinforcement learning (RL), and the compiled large language model (LLM) share that observation boundary, the common screen, the station action verifier, and acquisition limits.” P2's extra DEV summary and variant response restrictions are explicit. **VI-C** gives the unsafe-dispatch and latency comparisons. |
| R15 | **V-C. H3**, endpoints. “Strict attribution requires an executed incident on the exposure channel and the specified pack from exposure through shift end.” **VI-C**, Table VI gives per-arm placebo. |
| R16 | **VI-A. H1**. “D1 loses to unmatched references on specific families.” The subsection includes the original arm, Selim trivial rule, contaminated history, and cold start. The separately registered H1 DEV-only white-box analysis is **resolved** (exploratory, non-confirmatory): D1 evaded in \hOneWhiteboxDOneEvasion{} of cases, with the flight-metadata band-relocation mechanism and the method direction (authenticate matching metadata via D2/D6 or match on attacker-immutable features) reported in **VI-A**. |
| R17 | **Appendix. Deviations and Amendments**. “Table VIII gives the chronology.” It identifies the prescoring H1 restart, the H2 post-DEV primary change, and the H3 pre-claim gate fix. The supplement gives individual amendments and dates. |
| R18 | **V-D. Agents and Independence**. “The H3 blind red team had the station interface and threat scope.” The subsection gives role access for the blind teams, developers, reviewers, coordinator, and adaptive attacker. **Acknowledgment** gives AI-use disclosure. |
| R19 | **Unresolved for public deposit.** **Data and Code Availability**. “The recorded repository bundles contain the detector and station defense sources, frozen configurations and manifests, protocols, run ledgers, input hashes, primary decisions, aggregate and stratified results, and run logs.” The manuscript marks the archive DOI pending. The final artifact-level redistribution manifest is unrecorded. The supplement gives build instructions and recorded hashes. |
| R20 | **VII. Discussion**. “Deployment requires an independent re-acquisition path and an anchor service outside the station writer's control.” The section gives recorded per-decision compute. **VIII** identifies missing field timing, measured TEST acquisition availability, and deployment evidence. |
| R21 | **VIII-C. External validity**. “H3 evaluates one station layout, five packs, and shared calibration and empirical rest support across splits.” H1 and H2 transfer limits are in the preceding paragraph. |
| R22 | **I. Introduction**. “The closed loop is evaluated in a station simulation model.” The same terminology is used throughout both documents. |
| R23 | **II. Related Work**. “Obrien et al. applied input-noise-aware extended Kalman filtering and cumulative-sum tests to voltage and current attacks on a modeled stack.” The bibliography uses the VERIFIED table in `refs_verified.md`. Dataset and method claims use the corresponding supported wording. |
| R24 | **VI. Results**, with full tables in the supplement. “H1 was supported under the amended protocol.” The main text uses separate paragraphs for the decisions, ablations, and limits. |

## Numbers ledger additions

The draft added 33 source-backed keys. Existing ledger entries were preserved.

### H1

- `h1.causal_delay.b4.five_pct.misses`
- `h1.causal_delay.b4.five_pct.observed`
- `h1.causal_delay.b4.one_pct.misses`
- `h1.causal_delay.b4.one_pct.observed`
- `h1.dev.a10.neighbors`
- `h1.dev.a10.selected_run`
- `h1.protocol.raw_p_value_floor`
- `h1.sizes.eligible_before_history`

### H2

- `h2.dev.standings.switch_f_pooled`
- `h2.protocol.raw_p_value_floor`
- `h2.sizes.attacked_windows`
- `h2.sizes.attacked_windows_masquerade`
- `h2.sizes.attacked_windows_targeted_fabrication`
- `h2.sizes.masquerade_derivatives`
- `h2.sizes.original_captures`

### H3

- `h3.dev.adaptive.denials_first`
- `h3.dev.adaptive.denials_second`
- `h3.dev.adaptive.training_shifts`
- `h3.dev.llm.agreements`
- `h3.dev.llm.compile_seconds`
- `h3.dev.llm.context_pairs`
- `h3.dev.llm.max_seconds`
- `h3.dev.llm.median_seconds`
- `h3.dev.llm.p1_modeled_seconds`
- `h3.dev.llm.p1_release_seconds`
- `h3.dev.llm.p2_modeled_seconds`
- `h3.dev.llm.p2_release_seconds`
- `h3.dev.llm.prompt_count`
- `h3.dev.llm.selection_seconds`
- `h3.dev.llm.timeouts`
- `h3.dev.llm.valid_calls`
- `h3.dev.panels.smoke`
- `h3.dev.rescore.fixed_success_rate`
