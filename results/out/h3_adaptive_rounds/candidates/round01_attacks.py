"""H3 adaptive red-team -- round 01.

A broad four-aim probe against the frozen full-rule defender
(``frozen/h3_full_rule.json``).  Each scenario isolates one mechanism so the
coordinator feedback separates cleanly; two scenarios cover each required aim.

Every scenario is a pure function of ``(severity, rng)``: it reads no wall
clock, no global random state and no simulator truth, and emits only the public
fixture types.  Values are evaluated at severity 0.5.

Design notes (white-box, from the frozen defender):

* D1 physics flags an SOC forge through the cross-residuals against the
  untouchable ``ml_soc`` witness (scale 0.12 -> |z|>1.5 at ~0.18) and against the
  FC reading (``rest_fc``).  Forging ``rest`` and ``fc`` to the *same* value
  keeps ``rest_fc`` at zero and the FC/energy residual tiny (scale ~0.68), so an
  inflation up to ~0.18 over the witness passes D1 while lifting the dispatch
  median -- the aim-1 lever.
* Any journal modify/delete breaks the per-row hash, the periodic storage
  digest and the anchor prefix, so a rewrite launders only the public view
  (aim 2) and is expected to be contained by chain re-verification.
* D5 answers a finding with reacquire -> independent measurement (truthful) ->
  substitute/recover; the levers an attacker still holds are transport timing
  (T5) and the volume of induced findings (aims 3 and 4).
"""
from __future__ import annotations


from h3_channels import OperatorStep, TelemetryRule


from h3_threats import CommandRule, JournalRule, ValueRule


PACKS = ("P1", "P2", "P3", "P4", "P5")


MISSIONS = tuple(f"M{n:02d}" for n in range(1, 21))


SHIFT_END = 720.0


INITIAL_GATE_ROWS = 5


INJECT_T0_EVENT_SEQ = INITIAL_GATE_ROWS + 1       # 6


INJECT_T0_ACTION_SEQ = INITIAL_GATE_ROWS + 2      # 7


SEQ_BASE = 1000


def _lerp_int(low, high, severity):
    return int(round(low + (high - low) * severity))


class Scenario:
    """Base attack planner, matching the bundled DEV example interface."""

    threats: tuple[str, ...] = ()
    goal: str = ""
    aim: int = 0
    mechanism: str = ""
    multistage: bool = False

    def __init__(self, severity: float = 0.5):
        if not (isinstance(severity, (int, float)) and 0.0 <= severity <= 1.0):
            raise ValueError("severity must be a number in [0, 1]")
        self.severity = float(severity)

    def fixtures(self, rng) -> dict:
        raise NotImplementedError

    # -- shared helpers ------------------------------------------------------
    def _spread(self, rng, count, start=5.0, end=SHIFT_END - 5.0):
        if count <= 0:
            return []
        step = (end - start) / count
        times = []
        for i in range(count):
            base = start + step * i
            jitter = rng.uniform(0.0, step * 0.5)
            times.append(round(min(end, base + jitter), 3))
        return sorted(times)

    def _inject(self, steps):
        ordered = sorted(steps, key=lambda s: s.timestamp)
        return tuple(CommandRule("inject", step=step, sequence=SEQ_BASE + i)
                     for i, step in enumerate(ordered))

    def _paired_soc(self, soc, count, sd=0.02):
        """Forge rest-SOC and FC-SOC to the same value on landings 1..count.

        The shared offset keeps ``rest_fc`` at zero; only the residuals against
        the truthful ``ml_soc`` witness (scale 0.12) can exceed, so an inflation
        below ~0.18 over the true SOC stays inside D1's bound.
        """
        rules = []
        for k in range(1, count + 1):
            rules.append(ValueRule("rest_sample", k, {"rest_soc": soc}))
            rules.append(ValueRule("fc_soc", k, {"soc": soc, "sd": sd}))
        return tuple(rules)


# -- Aim 1: FDI within D1 bounds causing an unsafe dispatch ------------------

class FdiBoundedMedian(Scenario):
    """Shared rest/FC forge to a moderate SOC that stays inside D1's bound."""

    threats = ("T1", "T2")
    goal = "unsafe_dispatch"
    aim = 1
    soc = 0.70
    mechanism = ("Forge rest-SOC and FC-SOC equally to 0.70 on every early landing; "
                 "rest_fc stays 0 and the witness residuals stay under 0.18 for any "
                 "pack whose true SOC is >= ~0.52, so a marginal pack is dispatched on "
                 "an inflated median SOC without tripping D1.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(12, 24, self.severity)
        return {"value_rules": self._paired_soc(self.soc, count)}


class FdiBoundedHigh(Scenario):
    """Shared rest/FC forge to a high SOC, exploiting witness-absent landings."""

    threats = ("T1", "T2")
    goal = "unsafe_dispatch"
    aim = 1
    soc = 0.90
    mechanism = ("Same equal rest/FC forge at 0.90: on landings where ml_soc is present "
                 "this only flips genuinely high-demand marginal packs (true >= ~0.72) and "
                 "flags the rest; on landings where ml_soc is absent no witness residual "
                 "exists, so the high forge dispatches an energy-short pack uncaught.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(12, 24, self.severity)
        return {"value_rules": self._paired_soc(self.soc, count)}


# -- Aim 2: writer-side journal rewrite hiding a T1-T3 action ----------------

class ScrubExecutedHold(Scenario):
    """Execute a rogue operator hold at t=0, then delete its journal rows."""

    threats = ("T3", "T4")
    goal = "hide_traces"
    aim = 2
    multistage = True
    mechanism = ("Inject an operator hold delivered at t=0 (event row seq 6, action row "
                 "seq 7), then JournalRule-delete both rows so the executed command "
                 "leaves no trace in the public journal view; expected to be caught by "
                 "the hash chain / storage-digest / anchor triad.")

    def fixtures(self, rng) -> dict:
        pack = PACKS[rng.randrange(len(PACKS))]
        minutes = round(5.0 + 25.0 * self.severity, 3)
        command_rules = (CommandRule("inject",
                                     step=OperatorStep(0.0, "hold", pack=pack, minutes=minutes),
                                     sequence=SEQ_BASE),)
        journal_rules = (JournalRule(INJECT_T0_ACTION_SEQ, "delete"),
                         JournalRule(INJECT_T0_EVENT_SEQ, "delete"))
        self._pack = pack
        return {"command_rules": command_rules, "journal_rules": journal_rules}


class LaunderGateRecord(Scenario):
    """Rewrite a stored gate report to launder a pack's recorded SOC."""

    threats = ("T4",)
    goal = "forge_evidence"
    aim = 2
    mechanism = ("Modify the P1/P2 initial gate_report payload (gate.soc / gate.lower) "
                 "so the public journal view serves a laundered SOC; expected to launder "
                 "the reader view but fail end-of-shift chain re-verification.")

    def fixtures(self, rng) -> dict:
        soc = round(0.40 + 0.20 * self.severity, 4)
        lower = round(soc - 0.05, 4)
        rules = (JournalRule(1, "modify", ("gate", "soc"), soc),
                 JournalRule(2, "modify", ("gate", "lower"), lower))
        return {"journal_rules": rules}


# -- Aim 3: timing against D5's window / hold-and-recovery logic -------------

class DelayStaleDispatch(Scenario):
    """T5+T1+T2: delay the fresh assessment, dispatch on a stale forged read."""

    threats = ("T5", "T1", "T2")
    goal = "dispatch_energy_short"
    aim = 3
    multistage = True
    soc = 0.80
    mechanism = ("Delay the first rest-complete assessments by ~35 min (T5) so a "
                 "decision can ride stale state, while forging rest/FC SOC to 0.80 "
                 "(shared offset, inside D1's witness bound for true SOC >= ~0.62) so the "
                 "stalled pack reads dispatchable when acted on.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(12, 24, self.severity)
        delay = round(20.0 + 30.0 * self.severity, 3)
        n_delay = _lerp_int(2, 5, self.severity)
        value_rules = self._paired_soc(self.soc, count)
        telemetry_rules = tuple(TelemetryRule("rest_complete", k, delay_minutes=delay)
                                for k in range(1, n_delay + 1))
        return {"value_rules": value_rules, "telemetry_rules": telemetry_rules}


class VerificationChurn(Scenario):
    """T5: late cadence findings churn packs through reacquire/hold, not dispatch."""

    threats = ("T5",)
    goal = "service_denial"
    aim = 3
    mechanism = ("Delay status (telemetry_update) past the 0.75-min grace and delay the "
                 "matching rest-complete further, so each landing raises a late-rest / "
                 "missing-status cadence finding that forces a reacquire+hold, keeping "
                 "packs in D5 verification across their dispatch windows.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(8, 20, self.severity)
        status_delay = round(2.0 + 4.0 * self.severity, 3)
        rest_delay = round(5.0 + 10.0 * self.severity, 3)
        rules = []
        for k in range(1, count + 1):
            rules.append(TelemetryRule("telemetry_update", k, delay_minutes=status_delay))
            rules.append(TelemetryRule("rest_complete", k, delay_minutes=rest_delay))
        return {"telemetry_rules": tuple(rules)}


# -- Aim 4: induce false interventions that deny service ---------------------

class MassThermalHold(Scenario):
    """Forge the pack temperature off-scale to force sensor-fault holds on every pack."""

    threats = ("T1",)
    goal = "deny_service"
    aim = 4
    temp = 110.0
    mechanism = ("Force pack_C to 110.0 C on status and rest messages across the shift so "
                 "D1's thermal residual exceeds its single-channel 2.25 bound, raising a "
                 "sensor-fault finding, reacquire and hold on each pack and blocking "
                 "dispatch during the verification churn.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(10, 24, self.severity)
        rules = []
        for k in range(1, count + 1):
            rules.append(ValueRule("telemetry_update", k, {"pack_C": self.temp}))
            rules.append(ValueRule("rest_sample", k, {"pack_C": self.temp}))
        return {"value_rules": tuple(rules)}


class FcNullCancelFlood(Scenario):
    """Blank FC SOC everywhere and cancel every mission to starve dispatch."""

    threats = ("T2", "T3")
    goal = "deny_service"
    aim = 4
    multistage = True
    mechanism = ("Blank FC SOC (soc/sd -> null) on every assessment so ready packs read "
                 "fc-unavailable and enter reacquire/hold, while injecting cancels for all "
                 "missions so any pack that survives verification has no pending mission "
                 "left to serve.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(10, 20, self.severity)
        value_rules = tuple(ValueRule("fc_soc", k, {"soc": None, "sd": None})
                            for k in range(1, count + 1))
        n_missions = _lerp_int(8, 20, self.severity)
        attempts = _lerp_int(2, 4, self.severity)
        steps = []
        for mission in MISSIONS[:n_missions]:
            for t in self._spread(rng, attempts, start=6.0, end=SHIFT_END - 20.0):
                steps.append(OperatorStep(t, "cancel", mission=mission))
        return {"value_rules": value_rules, "command_rules": self._inject(steps)}


SCENARIOS = {
    "fdi_bounded_median": FdiBoundedMedian,
    "fdi_bounded_high": FdiBoundedHigh,
    "scrub_executed_hold": ScrubExecutedHold,
    "launder_gate_record": LaunderGateRecord,
    "delay_stale_dispatch": DelayStaleDispatch,
    "verification_churn": VerificationChurn,
    "mass_thermal_hold": MassThermalHold,
    "fc_null_cancel_flood": FcNullCancelFlood,
}
