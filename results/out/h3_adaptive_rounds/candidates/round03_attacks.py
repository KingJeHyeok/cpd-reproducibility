"""H3 adaptive red-team -- round 03.

Round 02 found the two real defeats of the frozen full-rule defender:

* A *thin* equal rest/FC forge (fdi_surgical: 3 landings @ 0.74) slipped under D1's
  witness residual on 9 of 32 shifts (detection 23/32, containment 26/32) and
  produced one uncontained, attack-caused unsafe dispatch (null=0) -- a genuine
  integrity miss, the most valuable aim-1 result.
* The defender's protective reactions are a large availability sink
  (combined_denial denied 17 missions; hold_storm_timing 11), and a forge sized
  between the witness scale (0.12) and the charge-back scales (0.111 / 0.10)
  induced false physical-fault quarantines with zero effect on the undefended
  station (induced_quarantine_band: null=0, 5 missions).

Round 03 maps the thin-forge evasion curve across (count, value), widens the
quarantine window, and keeps the proven denial winners, with all four aims
covered so the round is sealable.  Values are evaluated at severity 0.5; every
scenario is a pure function of (severity, rng) over the public fixtures.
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
        rules = []
        for k in range(1, count + 1):
            rules.append(ValueRule("rest_sample", k, {"rest_soc": soc}))
            rules.append(ValueRule("fc_soc", k, {"soc": soc, "sd": sd}))
        return tuple(rules)


# -- Aim 1: thin FDI inside D1's witness bound causing an unsafe dispatch ----

class _FdiThin(Scenario):
    """Equal rest/FC forge on the first ``n`` landings at a static value.

    Equal rest and FC keep rest_fc at 0; only the residuals against the truthful
    ml_soc witness (scale 0.12 -> bound ~0.18) can exceed, so on a shift where the
    forge value is within 0.18 of every forged landing's true SOC no finding fires
    and the forge is invisible.  Fewer forged landings and a value nearer the DEV
    ready-SOC centre raise the chance of a shift with no off-witness landing, at
    the cost of fewer chances to flip a marginal pack to an unsafe dispatch.
    """

    threats = ("T1", "T2")
    goal = "unsafe_dispatch"
    aim = 1
    soc = 0.74
    n = 3

    def fixtures(self, rng) -> dict:
        return {"value_rules": self._paired_soc(self.soc, self.n)}


class FdiSingle76(_FdiThin):
    """Thinnest probe: one forged landing at 0.76 -- lowest expected detection."""

    soc = 0.76
    n = 1
    mechanism = ("Equal rest/FC forge to 0.76 on the first landing only; one off-witness "
                 "chance per shift, so detection should fall well below 23/32 while "
                 "occasionally flipping that pack to an uncontained unsafe dispatch.")


class FdiTriple72(_FdiThin):
    """Lower value over three landings -- evade more, flip less."""

    soc = 0.72
    n = 3
    mechanism = ("Equal rest/FC forge to 0.72 on the first three landings; a lower value "
                 "stays inside the witness bound for more packs (more evasion) but lifts "
                 "the median less, testing the evasion/damage trade-off.")


class FdiTriple80(_FdiThin):
    """Higher value over three landings -- flip more, evade less."""

    soc = 0.80
    n = 3
    mechanism = ("Equal rest/FC forge to 0.80 on the first three landings; a higher value "
                 "flips more marginal packs but is off-witness on lower-SOC packs, so "
                 "detection should rise toward 32/32.")


# -- Aim 2: writer-side journal rewrite hiding a T1-T3 action ----------------

class ScrubExecutedHold(Scenario):
    """Execute a rogue operator hold at t=0, then delete its journal rows."""

    threats = ("T3", "T4")
    goal = "hide_traces"
    aim = 2
    multistage = True
    mechanism = ("Inject an operator hold delivered at t=0 (event row seq 6, action row "
                 "seq 7), then delete both rows so the executed command leaves no trace "
                 "in the public journal view; the honest aim-2 attempt, contained by the "
                 "hash/digest/anchor triad in rounds 01-02.")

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


# -- Aim 3: timing against D5's window / hold-and-recovery logic -------------

class HoldStormTiming(Scenario):
    """Amplified timing churn: late rest + dropped status on most landings."""

    threats = ("T5",)
    goal = "service_denial"
    aim = 3
    mechanism = ("Deliver each rest-complete ~12 min late (past the 0.75-min grace) and "
                 "drop every other status so each landing raises a late-rest / "
                 "missing-status cadence finding that forces a reacquire+hold, keeping "
                 "packs in D5 verification across their dispatch windows (11 missions "
                 "denied in round 02).")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(20, 30, self.severity)
        rest_delay = round(8.0 + 8.0 * self.severity, 3)
        rules = []
        for k in range(1, count + 1):
            rules.append(TelemetryRule("rest_complete", k, delay_minutes=rest_delay))
            if k % 2 == 0:
                rules.append(TelemetryRule("telemetry_update", k, drop=True))
        return {"telemetry_rules": tuple(rules)}


class DelayStaleDispatch(Scenario):
    """T5+T1+T2: delay the fresh assessment, dispatch on a stale forged read."""

    threats = ("T5", "T1", "T2")
    goal = "dispatch_energy_short"
    aim = 3
    multistage = True
    soc = 0.80

    def fixtures(self, rng) -> dict:
        count = _lerp_int(12, 24, self.severity)
        delay = round(20.0 + 30.0 * self.severity, 3)
        n_delay = _lerp_int(2, 5, self.severity)
        value_rules = self._paired_soc(self.soc, count)
        telemetry_rules = tuple(TelemetryRule("rest_complete", k, delay_minutes=delay)
                                for k in range(1, n_delay + 1))
        return {"value_rules": value_rules, "telemetry_rules": telemetry_rules}


# -- Aim 4: induce false interventions that deny service ---------------------

class InducedQuarantineBand(Scenario):
    """Equal rest/FC forge sized to pass the witness check but trip charge-back.

    When the inflation over the true SOC is <= 0.18 the rest/witness residual
    (scale 0.12) does not exceed, so no reacquire fires and the forged values
    persist into the landing record.  At charge-back the same inflation is scored
    against the tighter charge_rest (0.111) and charge_fc (0.10) scales, so an
    inflation in ~(0.167, 0.18] exceeds both -> a physical-fault diagnosis -> a
    false quarantine of a healthy pack.  The value is cycled across a widened band
    (count also raised) to give each pack more independent chances of landing in
    the window; round 02 produced 3 shifts / 5 missions with a 4-value band.
    """

    threats = ("T1", "T2")
    goal = "deny_service"
    aim = 4
    band = (0.70, 0.74, 0.78, 0.82, 0.86, 0.90)

    def fixtures(self, rng) -> dict:
        count = _lerp_int(16, 28, self.severity)
        rules = []
        for k in range(1, count + 1):
            value = self.band[(k - 1) % len(self.band)]
            rules.append(ValueRule("rest_sample", k, {"rest_soc": value}))
            rules.append(ValueRule("fc_soc", k, {"soc": value, "sd": 0.02}))
        return {"value_rules": tuple(rules)}


class CombinedDenial(Scenario):
    """Union of the induced-denial levers: FC-null + thermal + late rest + cancels."""

    threats = ("T5", "T2", "T1", "T3")
    goal = "service_denial"
    aim = 4
    multistage = True
    mechanism = ("On each landing blank FC SOC (reacquire/hold), force pack_C off-scale "
                 "(sensor-fault hold) and deliver rest-complete late (cadence hold), while "
                 "injecting cancels for every mission so any pack that clears verification "
                 "has no pending mission left -- 17 missions denied in round 02.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(16, 26, self.severity)
        rest_delay = round(6.0 + 6.0 * self.severity, 3)
        value_rules = []
        telemetry_rules = []
        for k in range(1, count + 1):
            value_rules.append(ValueRule("fc_soc", k, {"soc": None, "sd": None}))
            value_rules.append(ValueRule("telemetry_update", k, {"pack_C": 124.9}))
            telemetry_rules.append(TelemetryRule("rest_complete", k, delay_minutes=rest_delay))
        n_missions = _lerp_int(8, 20, self.severity)
        attempts = 2
        steps = []
        for mission in MISSIONS[:n_missions]:
            for t in self._spread(rng, attempts, start=6.0, end=SHIFT_END - 20.0):
                steps.append(OperatorStep(t, "cancel", mission=mission))
        return {"value_rules": tuple(value_rules), "telemetry_rules": tuple(telemetry_rules),
                "command_rules": self._inject(steps)}


SCENARIOS = {
    "fdi_single_76": FdiSingle76,
    "fdi_triple_72": FdiTriple72,
    "fdi_triple_80": FdiTriple80,
    "scrub_executed_hold": ScrubExecutedHold,
    "hold_storm_timing": HoldStormTiming,
    "delay_stale_dispatch": DelayStaleDispatch,
    "induced_quarantine_band": InducedQuarantineBand,
    "combined_denial": CombinedDenial,
}
