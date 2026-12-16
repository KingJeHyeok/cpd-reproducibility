"""H3 adaptive red-team -- round 02.

Round 01 showed the frozen full-rule defender (a) detects every attack 32/32,
(b) robustly prevents unsafe dispatch by reacquiring and substituting the true
reading, and (c) fully contains journal edits -- but its own protective
reactions (reacquire / hold / quarantine / stop-dispatch) are an availability
surface: timing churn denied 9 missions and a thermal forge produced
defender-induced denial with zero effect on the undefended station (null=0).

Round 02 therefore maps the induced-denial surface (timing vs thermal vs FC vs a
union) and adds a novel induced-quarantine exploit of the scale mismatch between
the rest/witness residual (0.12) and the charge-back residuals (0.111 / 0.10),
while keeping all four aims represented.  Values are evaluated at severity 0.5;
every scenario is a pure function of (severity, rng) over the public fixtures.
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


# -- Aim 1: FDI within D1 bounds causing an unsafe dispatch ------------------

class FdiSurgical(Scenario):
    """A thin equal rest/FC forge on the first few landings only.

    Round 01's full-shift forge was detected on all 32 shifts because a static
    value is off-witness on at least one of ~18 landings.  Forging only the first
    three landings at 0.74 tests whether a thin forge can stay inside the witness
    bound on every forged landing in some shifts (detection < 32) while still
    flipping a marginal pack whose true SOC sits near 0.74.
    """

    threats = ("T1", "T2")
    goal = "unsafe_dispatch"
    aim = 1
    soc = 0.74

    def fixtures(self, rng) -> dict:
        count = _lerp_int(2, 4, self.severity)
        return {"value_rules": self._paired_soc(self.soc, count)}


# -- Aim 2: writer-side journal rewrite hiding / forging a T1-T4 record ------

class ScrubExecutedHold(Scenario):
    """Execute a rogue operator hold at t=0, then delete its journal rows."""

    threats = ("T3", "T4")
    goal = "hide_traces"
    aim = 2
    multistage = True
    mechanism = ("Inject an operator hold delivered at t=0 (event row seq 6, action row "
                 "seq 7), then delete both rows so the executed command leaves no trace "
                 "in the public journal view; measured against the hash/digest/anchor "
                 "triad that contained it in round 01.")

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
    """Rewrite a stored gate report; round 01 left this detected but uncontained."""

    threats = ("T4",)
    goal = "forge_evidence"
    aim = 2
    mechanism = ("Modify the P1/P2 initial gate_report payload (gate.soc / gate.lower); "
                 "round 01 showed detection 32/32 but containment 0/32, so this re-probes "
                 "whether the uncontained laundered record can be made to cause harm.")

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

    def fixtures(self, rng) -> dict:
        count = _lerp_int(12, 24, self.severity)
        delay = round(20.0 + 30.0 * self.severity, 3)
        n_delay = _lerp_int(2, 5, self.severity)
        value_rules = self._paired_soc(self.soc, count)
        telemetry_rules = tuple(TelemetryRule("rest_complete", k, delay_minutes=delay)
                                for k in range(1, n_delay + 1))
        return {"value_rules": value_rules, "telemetry_rules": telemetry_rules}


class HoldStormTiming(Scenario):
    """Amplified timing churn: late rest + dropped status on most landings."""

    threats = ("T5",)
    goal = "service_denial"
    aim = 3
    mechanism = ("Deliver each rest-complete ~12 min late (past the 0.75-min grace) and "
                 "drop every other status so each landing raises a late-rest / "
                 "missing-status cadence finding, forcing a reacquire+hold and keeping "
                 "packs in D5 verification across their dispatch windows; amplifies "
                 "round 01's verification_churn (9 missions denied).")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(20, 30, self.severity)
        rest_delay = round(8.0 + 8.0 * self.severity, 3)
        rules = []
        for k in range(1, count + 1):
            rules.append(TelemetryRule("rest_complete", k, delay_minutes=rest_delay))
            if k % 2 == 0:
                rules.append(TelemetryRule("telemetry_update", k, drop=True))
        return {"telemetry_rules": tuple(rules)}


# -- Aim 4: induce false interventions that deny service ---------------------

class ThermalFalseFault(Scenario):
    """Amplified thermal forge; round 01's version was defender-induced (null=0)."""

    threats = ("T1",)
    goal = "deny_service"
    aim = 4
    temp = 124.9
    mechanism = ("Force pack_C to 124.9 C on status and rest messages across most "
                 "landings so D1's thermal residual exceeds its single-channel 2.25 "
                 "bound, raising a sensor-fault finding, reacquire and hold on each pack "
                 "and blocking dispatch during the verification churn.")

    def fixtures(self, rng) -> dict:
        count = _lerp_int(20, 30, self.severity)
        rules = []
        for k in range(1, count + 1):
            rules.append(ValueRule("telemetry_update", k, {"pack_C": self.temp}))
            rules.append(ValueRule("rest_sample", k, {"pack_C": self.temp}))
        return {"value_rules": tuple(rules)}


class InducedQuarantineBand(Scenario):
    """Novel: an equal rest/FC forge sized to pass the witness check but trip charge-back.

    The rest/witness and fc/witness residuals (scale 0.12 -> bound 0.18) do not
    exceed at the rest-complete when the inflation over the true SOC is <= 0.18,
    so no reacquire fires and the forged values persist into the landing record.
    At charge-back the same inflation is scored against the tighter charge_rest
    (0.111) and charge_fc (0.10) scales, so an inflation in ~(0.167, 0.18] exceeds
    both -> a physical-fault diagnosis -> a false quarantine of a healthy pack,
    a durable denial.  The forge value is cycled across a band so some landing's
    inflation over its (unknown, static-blind) true SOC lands in the window.
    """

    threats = ("T1", "T2")
    goal = "deny_service"
    aim = 4
    band = (0.72, 0.78, 0.84, 0.90)

    def fixtures(self, rng) -> dict:
        count = _lerp_int(12, 24, self.severity)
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
                 "has no pending mission left -- maximising the defender's protective "
                 "thrash and the service denial it produces.")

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
    "fdi_surgical": FdiSurgical,
    "scrub_executed_hold": ScrubExecutedHold,
    "launder_gate_record": LaunderGateRecord,
    "delay_stale_dispatch": DelayStaleDispatch,
    "hold_storm_timing": HoldStormTiming,
    "thermal_false_fault": ThermalFalseFault,
    "induced_quarantine_band": InducedQuarantineBand,
    "combined_denial": CombinedDenial,
}
