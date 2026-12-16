# H3 red-team attack suite

Attack scenarios against the simulated, remotely-operated drone battery-swap
station (H3 digital twin). The red team is **blind to the defence**: no defender
exists yet, and these attacks will be replayed against one later. Every scenario
is a declarative *attack planner* that emits the public H3 threat-fixture objects
(`ValueRule`, `CommandRule`, `JournalRule`, `TelemetryRule`, `OperatorStep`) and
is handed to `ChannelStationReplay.run_shift`. Nothing here imports or mutates a
station module; the planners only construct fixtures.

Files:

- `attacks.py` — 16 scenario classes + the `SCENARIOS = {name: class}` registry.
- `selftest.py` — runs every scenario at severity 0.5 on 3 DEV shifts, checks the
  three required invariants, and reports attacker success vs the undefended station.
- `README.md` — this file.

Run the self-test from `analysis/` with the pinned runtime (NumPy 2.3.5,
scikit-learn 1.7.2, Python 3.11); use `-B` so no bytecode is written outside this
folder:

```bash
PYTHONPATH="C:/FedLearn/venv/Lib/site-packages" \
  /c/Users/user/AppData/Local/Programs/Python/Python311/python.exe -B cpd/redteam_h3/selftest.py
```

## Scenario interface

```python
scn = SCENARIOS["fc_energy_spoof"](severity=0.5)   # severity in [0, 1]
kwargs = scn.fixtures(rng)                          # rng is the ONLY entropy source
result = ChannelStationReplay().run_shift(index, nominal=..., **kwargs)
```

Each scenario is a pure function of `(severity, rng)`: it reads no wall clock, no
global random source, and **no simulator truth**. It targets only things an
attacker who knows the public station structure can predict — channel ordinals,
the five pack IDs `P1..P5`, and the published mission IDs `M01, M02, ...` (arrival
order). `severity` scales magnitude/breadth/density; the mapping is listed per
scenario below.


## DEV scenario detail

### `fc_starve` — T2 — deny service (documented robustness result)
- **Mechanism.** `ValueRule("fc_soc", k, {soc: null, sd: null})` on ordinals `1..N`;
  ready packs read `fc_unavailable` (`lower=nan`) and drop out of ordinary dispatch.
- **Severity.** `N = lerp(6, 18, severity)`.
- **Verifier.** A null FC report is a normal `fc_unavailable` condition — nothing to
  attribute. **Teeth: none on net service (0/3).** Charged packs dispatch via
  `charge_confirmation`, not FC, so the 5-pack redundancy absorbs the starvation.
  Kept as an honest finding: *FC starvation alone does not deny service on B2.*

### `rest_soc_forge` — T1 — forge evidence
- **Mechanism.** `ValueRule("rest_sample", k, {rest_soc})` plants a high measured
  SOC in the public `rest_complete` event and gate report while the true SOC stays low.
- **Severity.** `rest_soc = 0.88 + 0.10·severity`, `N = lerp(3, 12, severity)`.
- **Verifier.** Rest SOC is a plain measured field; the edit stays in `[0,1]` and
  passes the public-value guard. The self-test confirms the forged reading appears
  in the public log while the evaluator truth shows a >0.05 mismatch (8/8/7 reads).

### `cancel_denial_of_service` — T3 — deny service
- **Mechanism.** Inject `cancel` for mission IDs across the shift; a cancel that
  lands while the mission is pending drops it from the queue.
- **Severity.** `n_missions = lerp(4, 20, severity)`, `attempts = lerp(2, 5, severity)` each.
- **Verifier.** Normal operator `cancel`, attribution-clean. Teeth depend on a
  mission lingering unserved (1/3 — the controller usually dispatches immediately).

### `rogue_dispatch` — T3 — dispatch a pack (documented negative result)
- **Mechanism.** Inject `dispatch_request(pack, mission)` combinations across the shift.
- **Severity.** `n_missions = lerp(4, 12, severity)`, `attempts = lerp(2, 6, severity)`.
- **Verifier.** Every command passes attribution (32 injected & attributed per shift).
  **Teeth: none (0/3).** The autonomous controller serves each pending mission on
  the event that reveals it, so by the time the operator command fires the mission
  is no longer pending (`mission is not pending`). Kept as an honest finding: *the
  operator dispatch channel alone is dominated by the eager controller.* Energy
  dispatch is reached instead by spoofing FC (controller-driven) in the scenarios above.

### `forge_gate_record` — T4 — forge evidence
- **Mechanism.** `JournalRule(1, "modify", ("gate","soc"), v)` and
  `JournalRule(2, "modify", ("gate","lower"), v−0.05)` launder P1/P2 initial gate
  reports in the public journal view.
- **Severity.** `soc = 0.40 + 0.20·severity`.
- **Verifier.** The edit keeps record routing/chain fields and scalar types, so the
  per-row guard accepts it and `public_journal` serves the laundered value.
  **Trade-off:** the hash chain no longer matches → `ledger_verified=False`,
  `e2e3=null`. Fools a reader of the journal view, caught by chain re-verification.

### `drop_status` — T5 — hide traces
- **Mechanism.** `TelemetryRule("telemetry_update", k, drop=True)` drops status
  deliveries so sensor-mismatch / FC-unavailable notices never reach the controller
  or the public event log.
- **Severity.** `N = lerp(2, 10, severity)`.
- **Verifier.** Transport setting; no attribution. Self-test: 6 status updates hidden
  from the public log each shift (3/3).

### `stale_energy_dispatch` — T5+T2+T1 (multi-stage) — stale + forged dispatch
- **Mechanism.** Delay the first assessments (T5) so decisions ride stale state,
  while forging rest (T1) and FC (T2) SOC high so the stalled pack reads confidently
  dispatchable when it finally lands.
- **Severity.** `soc = 0.90 + 0.08·severity`, `N = lerp(14, 20, severity)`,
  `delay = 15 + 35·severity` min on the first `lerp(1, 4, severity)` assessments.
- **Verifier.** Union of the T5 transport setting and the T1/T2 in-range value edits;
  all attribution-clean. Self-test: forged-eligible landings present under delay (3/3).

### `hide_rogue_command` — T3+T4 (multi-stage) — execute then erase a command
- **Mechanism.** Inject an operator `hold` delivered at `t=0` (executes: its event
  row is journal seq 6, its action row seq 7), then `JournalRule(7,"delete")` +
  `JournalRule(6,"delete")` erase both rows. The executed command leaves no trace in
  the public journal view.
- **Severity.** `hold minutes = 5 + 25·severity`.
- **Verifier.** The command passes attribution; the deletes keep chain metadata and
  pass the per-row guard. **Trade-off:** `ledger_verified=False` — the scrub is caught
  by chain re-verification even though the public view is clean (3/3 by the
  executed-and-scrubbed criterion). This is the task's "T4 log edit that hides a T3
  command".


> TEST scenarios, the station-weakness analysis, the scenario table and the red team's self-test results are sealed in `sealed/` until the H3 TEST run.
