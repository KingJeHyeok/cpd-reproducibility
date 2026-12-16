# H3 independent pre-freeze review (2026-12-07)

A separate Claude reviewer agent audited H3. It did not build any of the H3 code. It worked read-only, with sealed paths and `derived/*_test` excluded, and ran from commit `c21023d`.

The coordinator checked finding B3 directly against `h3_outcomes.py:102-104` and `:169-170` before acting on it. Corrections were then written as dated amendments, and committed before any DEV arm was re-scored (Codex task120).

What follows is a condensed record of the reviewer's report. File:line references point to the files as they stood at `c21023d`.

## BLOCKING

1. **The TEST analysis is not specified or implemented.**
   - No H3 TEST runner exists.
   - The centered-bootstrap p formula is missing, and the number of clean-panel replicates is not stated.
   - The TEST split token is undefined: it is hard-coded to `dev`.
   - The fixture RNG adapter implements only `uniform` and `randrange`. This risks the same failure that aborted H1 run 1.
   - Goals unmapped at TEST time go to a human for adjudication.
   - There is no abort policy.
2. **The frozen primary is not clearly identified or fully pinned.**
   - The protocol gives conflicting rule hashes (`:64`, `:107`, `:141`, `:151`). `:151` still names configuration 9.
   - `source_sha256` leaves out transitive modules: `h3_d5_calibration`, `h3_threats`, `h3_channels`, `h3_station_api`, `h3_defender_rl`, `h3_defender_llm` and the simulator.
3. **The hidden-traces and detection endpoint can be satisfied by unrelated incidents.**
   - `_names` matches pack OR channel (`h3_outcomes.py:102-104`).
   - Any incident after onset counts, including physical-fault incidents and same-channel incidents on other packs.
   - Fix: require a strict (pack, channel) match, plus a placebo against the same-defender reference.
4. **The adaptive arm cannot do what the protocol says, and the attacker could see TEST information.**
   - Fixtures are static rules built from (severity, rng), so live telemetry replay is impossible.
   - The TEST interval and the seed rules are public in the repository.
5. **The power recheck required before freeze (`:171`, `:177`) has not been done.**
   - The TEST safety gate is not in the joint power calculation.
   - The DEV effect is optimistic because configuration 8 was designed from selection-panel diagnostics.

## SHOULD-FIX

6. The safety-gate comparators differ: DEV checks null and fixed, TEST checks null only.
7. Several rules were written after the results they govern:
   - the cumulative selection rule (after round 4);
   - the 444 gate (committed with round 3);
   - the RL plan file (after the RL results);
   - the LLM agreement fix (committed with the LLM results).
   Disclose each one with its timing.
8. The fixed playbook has no D2 or D6 and was not tuned. Pre-specify full loop versus no-D5 as the key secondary, with an interpretation rule.
9. The RL and LLM legal responses are subsets of the rule playbook. The LLM sees "playbook" only by name. Configuration budgets are unequal: rule 10, RL 2, LLM 2. The "equal information" claim is overstated.
10. Information flow:
    - TEST scenario names were public before defender round 1.
    - The quarantine-release scoring path was never exercised on DEV, so it needs a rehearsal.
11. Defender cost on fault-bearing shifts is not capped or reported.
12. The runtime pin is too loose: minor version only, and H3 tests error in the H1/H2 runtime.
13. Adaptive-arm details are missing:
    - severities and seeds;
    - a definition of "no better than null";
    - pooling weights;
    - who executes development rounds and what the attacker sees;
    - goal declaration;
    - the requirement that the primary is saved first.

## NOTES

- The estimand is conditional on the 8 fixed TEST scenarios. Report results per scenario.
- No direct truth path reaches any defender input. Two details still need disclosure:
  - independent-sensor availability depends on the physical vent time;
  - `hold_intervals` doubles as station state and is mutated.
- The clean cap counts missed missions only, while service denial counts missed or late.
- "Bayesian fusion" and "LLM without D5" appear in DESIGN but are not implemented.
- Protocol paragraphs are not in chronological order.

## Requirements for the H3 TEST gate, as listed by the reviewer

1. Start from one freeze commit with a clean tree, and verify the hashes of:
   - the protocol;
   - all transitive sources: station, simulator, evaluator, runner and analysis;
   - every frozen configuration;
   - the panels;
   - `attacks_dev.py` and `split_manifest.json`.
   Normalize CRLF line endings first.
2. Check the exact runtime: interpreter, NumPy, sklearn, scipy, joblib, `PYTHONHASHSEED` and thread variables.
3. Before claiming the ledger, replay DEV and match the stored aggregates for every arm exactly, using two different worker counts.
4. Rehearse the whole TEST path on DEV with a scratch ledger:
   - route DEV scenarios through the sealed-loader path;
   - add a dummy adaptive suite;
   - add a quarantine-release path.
5. Verify the interval commitment and that the roster seeds do not overlap. Scan committed outputs for TEST indices.
6. Claim the ledger before materializing TEST shifts or opening sealed files. Refuse if any earlier h3 event exists. Save the primary first, record a completed event with its hash, then commit the ledger.
7. After the claim, run these checks in order:
   - verify the sealed hashes;
   - check that the registry equals the union of all 16 scenarios, then select the 8 TEST scenarios in manifest order;
   - check that the sealed DEV classes reproduce `attacks_dev`;
   - map goals only through frozen code.
8. Generate and hash all fixtures before any replay.
9. Verify the committed adaptive-suite hash, and that the suite was committed after the freeze.
10. Build station options exactly as DEV does. Use a fresh defender per run and the same pairing and cache keys.
