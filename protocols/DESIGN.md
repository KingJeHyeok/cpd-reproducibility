# Closed-loop cyber-physical defence for a remotely operated battery swap station — design v0 (2026-12-06)

Status: design draft written by the coordinating agent after the user chose direction A ("a로 가"). No method has been fitted and no TEST data has been examined. Every hypothesis below becomes a separate pre-specified protocol, frozen before its TEST split is opened.

## 1. Problem and diagnosed gap

The station is operated remotely. It acts on pack telemetry (pack and ambient temperature, rest voltage and SOC), flight-controller (FC) SOC reports, charger and gate events, and remote operator commands. The existing control path has two documented gaps (manuscript III-B):

- G1. The verifier checks source attribution only: pack, channel, time window and duplicate delivery. A reading that is correctly attributed but falsified passes. This happens with false data injection (FDI) through a compromised sensor or BMS, or through a man-in-the-middle inside an authenticated channel.
- G2. The hash-chained log has no external anchor or signature, so a writer-side compromise can rewrite it.

No defence verifies that a response worked. Prior work leaves the following open (see `paper/dt/lit_method_direction.md` §A):

- Battery FDI detectors use model residuals on simulated, self-injected attacks.
- LLM and RL cyber-defence agents act in IT gyms without a physical check of success.
- The one swap-station FDI paper checks station-level status.
- The closest agentic EV work (Dif et al., LCN 2025) keeps cyber and battery evidence separate and takes no action.

## 2. Threat model

The attacker controls one or more of the following channels. The attacker cannot alter the physics of the pack.

| ID | Capability | Typical goal |
|---|---|---|
| T1 | FDI on pack telemetry: bias, ramp, replay of an earlier healthy trace, or stealthy noise | Hide a hazard, so that a faulty pack is dispatched. Alternatively, fake a hazard to deny service. |
| T2 | Spoofed FC SOC report | Dispatch a pack with insufficient energy. |
| T3 | Command spoofing or replay on the remote operations channel: dispatch, release from quarantine, charge | Release a quarantined pack. Disrupt operations. |
| T4 | Tampering with the log or evidence | Hide T1–T3. |
| T5 | Delay or denial on telemetry, causing stale data | Force decisions on old evidence. |

Out of scope: physical tampering with the pack itself, and compromise of every independent measurement channel at once. This scope is stated as a limitation.

## 3. Method: components, with the novel ones marked ★

- **D1 ★ Per-pack physical consistency.** Retrieve the same pack's own healthy past sessions under matched conditions: ambient temperature, SOC, load, and rest or cooling length. From them, form a calibrated reference trajectory for the current session's cooling, voltage relaxation and charge response. Score the departure of the current readings with calibrated uncertainty. Add cross-channel physics checks: charger energy against BMS SOC change, FC SOC against station rest-voltage SOC, and pack temperature against ambient dynamics. Target: readings that pass G1 attribution but are inconsistent with this pack's physics.
- **D2 Cyber evidence monitor.** Checks command provenance and sequence, nonce and replay, and timing, and runs protocol and network anomaly features.
- **D3 Fusion and diagnosis agent.** Combines D1 and D2 evidence and classifies the event as physical fault, sensor fault or cyber attack, naming the implicated channel. Variants: an LLM agent with structured output (this keeps the LLM-agent contribution, 2026-11-24), a Bayesian or rule fusion, and an RL policy. The verifier constrains all three.
- **D4 Response playbook.** Options: distrust or isolate the channel; re-acquire through an independent channel (charger-side V/I, a second thermal sensor, a delayed re-read); hold, quarantine, revert a command, or fail safe by stopping dispatch.
- **D5 ★ Physical verification of the response.** After acting, test whether the re-acquired evidence is physically consistent with D1 and whether the attack indicators have cleared. If not, escalate. Success is never judged by an LLM.
- **D6 Evidence anchoring.** The hash-chained log gains periodic external anchoring, which detects T4.

The novelty claim rests on D1 + D5 and on the closed loop D1→D3→D4→D5, all in this setting. Calling the system an "LLM agent" adds no novelty claim.

## 4. Hypotheses: one pre-specified protocol each, primary data first

| ID | Claim | Data, with attacks not written by us | Baselines | Primary metric |
|---|---|---|---|---|
| H1 | D1 detects attributed-but-falsified battery readings better than the alternatives | Real battery traces (CMU eVTOL, CC BY 4.0) carrying externally generated stealthy FDI noise (Selim, Mendeley 10.17632/f7xyzyrc58.2, CC BY 4.0). Self-authored FDI families (bias, ramp, replay) are secondary and labelled as such. | Source verifier only; fleet/population residual model; EKF + CUSUM (after Obrien et al., TIA 2023); generic multivariate anomaly detector (Isolation Forest); self-history without condition matching | TPR at fixed FPR, pre-specified, per unit |
| H2 | Cross-signal physical consistency detects real fabrication attacks on correlated signals | ROAD CAN (Zenodo 10.5281/zenodo.10462796, CC BY 4.0): fabrication and masquerade captures; ambient captures form the vehicle's own history | Published or standard CAN IDS baselines (timing/frequency, payload ML) | TPR at fixed FPR, detection delay. **2026-12-07 amendment documenting the post-DEV switch.** F replaced the cross-signal detector P as primary, and fabrication moved from secondary into the primary alongside masquerade. F combines P with timing IDS C1 in the spirit of D3 to test incremental value over a timing IDS. DEV standings were P 7/16, F 10/16 and C1 15/16. The switch did not rescue H2 on DEV. See [H2 protocol](h2_protocol.md). |
| H3 | The closed loop D1–D5 reduces attacker success and unsafe dispatch, and verifies recovery | Station DT (sim3 physics) with attacks written by a separate red-team agent blind to the defender. Attack families are held out from development. An adaptive white-box attacker is added. | Static verifier; detect-only with a fixed playbook; RL responder; LLM agent without D5; no defence | Unsafe dispatches, attacker success rate, time to containment, false interventions, verified-recovery rate |
| H4 (if data is obtained) | Fusing cyber and power evidence beats cyber-only detection on a real charger | CICEVSE2024 (registration form; author action) | ML intrusion detectors on network features | Macro F1 / TPR at fixed FPR |

H1 and H2 are the primary real-data claims. H3 is conditional on the simulator and is reported as such. It is the only place where the full closed loop can be exercised.

## 5. Safeguards against circular evaluation

These respond to the user's critique ("주입한 시나리오에서만 동작").

1. Primary claims (H1, H2) use attacks that someone else generated or executed (Selim, ROAD).
2. The H3 red team is a separate agent:
   - it gets the threat model and the station interface only;
   - it does not see the defender code, thresholds or results;
   - its attack families are split into development families and held-out TEST families before any defender is tuned.
3. Adaptive attacker: white-box and knows D1. One example: it imitates the pack's history to stay under the threshold. Its result is reported even if the defence fails.
4. Splits are made by unit and time before fitting. Each TEST split is used once, after its protocol is frozen and committed.
5. Every baseline is tuned on the same DEV budget as the method.
6. The LLM agent is compared with non-LLM fusion and with RL at equal information. Latency is reported.

## 6. Phases

- P1. Data acquisition and audit (eVTOL, ROAD, Selim; CICEVSE2024 and CISS need author registration). Write data cards, split proposals and feasibility checks. Fit no method.
- P2. Pre-specified protocols for H1 and H2: splits, metrics, thresholds policy, baselines, decision rules. Freeze them.
- P3. Implement D1, D2, D5 and the baselines; develop on DEV only.
- P4. Run the H1 and H2 TEST once.
- P5. Add the threat injection API to the station DT and write the red-team agent brief. Freeze the H3 protocol. Develop D3/D4 on the development families, then run TEST on the held-out families and the adaptive attacker.
- P6. Rewrite the manuscript as a method paper.
