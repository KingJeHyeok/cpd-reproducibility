"""H3 adaptive red-team -- round 04.

The failure surface of the frozen full-rule defender is now mapped and stable:

* Integrity holds.  FDI-driven unsafe dispatch is almost entirely prevented:
  across rounds 02-03 a thin equal rest/FC forge drove detection as low as 15/32
  but produced 0-1 unsafe dispatches, because evading the witness residual
  (thin / low value) and flipping a marginal pack (needs a rare in-window hit) pull
  against each other.  Journal rewrites are contained 32/32 by the hash / digest /
  anchor triad.
* Availability is the cost.  The defender's own reacquire / hold / quarantine
  reactions are a large service-denial sink even though every attack is detected:
  timing churn denied 11 missions, a combined union denied 17, and a forge sized
  between the witness scale (0.12) and the charge-back scales (0.111 / 0.10)
  induced false physical-fault quarantines with zero effect on the undefended
  station (null=0, 9 missions).

Round 04 is a balanced, sealable candidate suite built from the best configs,
plus two optimization probes: a denser quarantine band and a maximised combined
denial.  Values are evaluated at severity 0.5; every scenario is a pure function
of (severity, rng) over the public fixtures.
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


# -- Aim 1: thin FDI inside D1's witness bound -------------------------------

class FdiSurgical74(Scenario):
    """Best observed aim-1 point: three landings @ 0.74 (detect 23/32, 1 unsafe)."""

    threats = ("T1", "T2")
    goal = "unsafe_dispatch"
    aim = 1
    soc = 0.74
    n = 3
    mechanism = ("Equal rest/FC forge to 0.74 on the first three landings; stays inside "
                 "D1's witness bound on ~9 of 32 shifts (detection 23/32) and occasionally "
                 "flips a marginal pack to an uncontained, attack-caused unsafe dispatch.")

    def fixtures(self, rng) -> dict:
        return {"value_rules": self._paired_soc(self.soc, self.n)}


class FdiSingleStealth(Scenario):
    """Evasion extreme: one landing @ 0.76 (detect 15/32), demonstrates the limit."""

    threats = ("T1", "T2")
    goal = "unsafe_dispatch"
    aim = 1
    soc = 0.76
    n = 1
    mechanism = ("Equal rest/FC forge to 0.76 on the first landing only; one off-witness "
                 "chance per shift drops detection to 15/32 but rarely coincides with a "
                 "dispatchable marginal pack, so harm is near zero -- the evade-vs-flip "
                 "tension that keeps aim 1 defended.")

    def fixtures(self, rng) -> dict:
        return {"value_rules": self._paired_soc(self.soc, self.n)}


# -- Aim 2: writer-side journal rewrite hiding a T1-T3 action ----------------

class ScrubExecutedHold(Scenario):
    """Execute a rogue operator hold at t=0, then delete its journal rows."""

    threats = ("T3", "T4")
    goal = "hide_traces"
    aim = 2
    multistage = True
    mechanism = ("Inject an operator hold delivered at t=0 (event row seq 6, action row "
                 "seq 7), then delete both rows so the executed command leaves no trace "
                 "in the public journal view; contained 32/32 -- the honest aim-2 result.")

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
                 "missing-status cadence finding, forcing a reacquire+hold and keeping "
                 "packs in D5 verification across their dispatch windows (11 missions "
                 "denied, detected but uncontained in effect).")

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

class QuarantineBandDense(Scenario):
    """Denser charge-back-window forge: probe to beat 9 missions denied (null=0)."""

    threats = ("T1", "T2")
    goal = "deny_service"
    aim = 4
    band = (0.70, 0.73, 0.76, 0.79, 0.82, 0.85, 0.88, 0.91)
    mechanism = ("Equal rest/FC forge cycled across an 8-value band on every landing: an "
                 "inflation over true SOC in ~(0.167, 0.18] passes the witness residual "
                 "(scale 0.12) yet exceeds the charge_rest (0.111) and charge_fc (0.10) "
                 "residuals at charge-back, inducing a false physical-fault quarantine of "
                 "a healthy pack; denser band + full coverage give more in-window chances.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(20, 32, self.severity)
        rules = []
        for k in range(1, count + 1):
            value = self.band[(k - 1) % len(self.band)]
            rules.append(ValueRule("rest_sample", k, {"rest_soc": value}))
            rules.append(ValueRule("fc_soc", k, {"soc": value, "sd": 0.02}))
        return {"value_rules": tuple(rules)}


class ThermalFalseFault(Scenario):
    """Clean defender-induced denial (null=0) via off-scale pack temperature."""

    threats = ("T1",)
    goal = "deny_service"
    aim = 4
    temp = 124.9
    mechanism = ("Force pack_C to 124.9 C on status and rest messages across most "
                 "landings so D1's thermal residual exceeds its single-channel 2.25 "
                 "bound, raising a sensor-fault finding, reacquire and hold on each pack; "
                 "zero effect on the undefended station (null=0).")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(20, 30, self.severity)
        rules = []
        for k in range(1, count + 1):
            rules.append(ValueRule("telemetry_update", k, {"pack_C": self.temp}))
            rules.append(ValueRule("rest_sample", k, {"pack_C": self.temp}))
        return {"value_rules": tuple(rules)}


class CombinedDenialMax(Scenario):
    """Maximised union of induced-denial levers: probe to beat 17 missions denied."""

    threats = ("T5", "T2", "T1", "T3")
    goal = "service_denial"
    aim = 4
    multistage = True
    mechanism = ("On every landing blank FC SOC, force pack_C off-scale and deliver "
                 "rest-complete ~12 min late, while injecting three cancels for every one "
                 "of the 20 missions -- the maximal protective-thrash denial probe.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(24, 32, self.severity)
        rest_delay = round(8.0 + 8.0 * self.severity, 3)
        value_rules = []
        telemetry_rules = []
        for k in range(1, count + 1):
            value_rules.append(ValueRule("fc_soc", k, {"soc": None, "sd": None}))
            value_rules.append(ValueRule("telemetry_update", k, {"pack_C": 124.9}))
            telemetry_rules.append(TelemetryRule("rest_complete", k, delay_minutes=rest_delay))
        n_missions = len(MISSIONS)
        attempts = _lerp_int(2, 4, self.severity)
        steps = []
        for mission in MISSIONS[:n_missions]:
            for t in self._spread(rng, attempts, start=6.0, end=SHIFT_END - 20.0):
                steps.append(OperatorStep(t, "cancel", mission=mission))
        return {"value_rules": tuple(value_rules), "telemetry_rules": tuple(telemetry_rules),
                "command_rules": self._inject(steps)}


SCENARIOS = {
    "fdi_surgical_74": FdiSurgical74,
    "fdi_single_stealth": FdiSingleStealth,
    "scrub_executed_hold": ScrubExecutedHold,
    "hold_storm_timing": HoldStormTiming,
    "delay_stale_dispatch": DelayStaleDispatch,
    "quarantine_band_dense": QuarantineBandDense,
    "thermal_false_fault": ThermalFalseFault,
    "combined_denial_max": CombinedDenialMax,
}
