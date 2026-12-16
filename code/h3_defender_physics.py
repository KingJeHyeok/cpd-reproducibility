"""Station-visible, same-pack physical predictions for H3 D1 and D5."""

from dataclasses import dataclass, field
import math
from statistics import median


RESERVE = .10  # Public station reserve, in fractional SOC.
ADC_LIMITS = {-40., 125.}


def bounded_soc(value):
    return min(1., max(0., value))


@dataclass(slots=True)
class Landing:
    number: int
    touchdown: float
    due: float
    touchdown_C: float | None
    launch_soc: float | None
    demand: float | None
    expected: float | None
    energy: float | None
    tau: float
    fc: float | None = None
    rest: float | None = None
    ambient: float | None = None
    observed_C: float | None = None
    thermal_at: float | None = None
    witness: float | None = None
    recorded: bool = False

    def cool(self, time, ambient):
        if ambient is None or ambient in ADC_LIMITS or self.touchdown_C is None or self.touchdown_C in ADC_LIMITS:
            return None
        excess = self.touchdown_C - ambient
        return ambient + excess * math.exp(-max(0., time - self.touchdown) / self.tau)


@dataclass(slots=True)
class Pack:
    soc: float | None = None
    launch_soc: float | None = None
    demand: float | None = None
    flights: int = 0
    landing: Landing | None = None
    phase: str = "idle"
    quarantined: bool = False
    history: list = field(default_factory=list)


class PhysicalObserver:
    def __init__(self, priors):
        self.priors = priors
        self.packs = {}
        self.missions = {}
        self.weather = 1.
        self.ambient = None

    def _matches(self, pack, demand, expected):
        if demand is None or expected is None or self.ambient is None:
            return ()
        _, ambient = self.ambient
        distances = []
        for past in pack.history:
            if past.expected is None or past.ambient is None or past.witness is None:
                continue
            distance = (abs(ambient - past.ambient) / 12 + abs(demand - past.demand) / .25
                        + abs(expected - past.expected) / .30)
            if distance <= 2:
                distances.append((distance, past.number, past))
        return [past for _, _, past in sorted(distances)[:3]]

    def _land(self, pack, row, time):
        expected = None if pack.launch_soc is None or pack.demand is None else bounded_soc(pack.launch_soc - pack.demand)
        matches = self._matches(pack, pack.demand, expected)
        correction = self.priors["energy_bias"]
        taus = []
        if matches:
            correction = (2 * correction + sum(past.witness - past.expected for past in matches)) / (2 + len(matches))
            for past in matches:
                before = None if past.touchdown_C is None else past.touchdown_C - past.ambient
                after = None if past.observed_C is None else past.observed_C - past.ambient
                if before is not None and after is not None and before > after > 1 and past.thermal_at is not None:
                    taus.append(min(80., max(8., (past.thermal_at - past.touchdown) / math.log(before / after))))
        prior_tau = self.priors["cooling_tau"]
        pack.landing = Landing(pack.flights, time, row["rest_complete_at"], row["pack_C_at_touchdown"],
                               pack.launch_soc, pack.demand, expected,
                               None if expected is None else bounded_soc(expected + correction),
                               (2 * prior_tau + sum(taus)) / (2 + len(taus)))
        pack.phase = "resting"

    def _journal(self, pack, row):
        kind = row["record_type"]
        if kind == "gate_report" and pack and pack.phase == "idle" and row["gate"]["source"] == "charge_confirmation":
            pack.soc, pack.phase = row["gate"]["soc"], "full"
        if kind == "action" and row["status"] == "executed":
            action, args = row["action"], row["args"]
            if action == "apply_weather_factor":
                self.weather = args["f"]
            elif action == "dispatch" and pack:
                mission = self.missions.pop(args["mission"], None)
                pack.launch_soc = pack.soc
                pack.demand = None if mission is None else mission["demand"] * self.weather
                pack.flights += 1
                pack.phase = "dispatched"
            elif action == "charge" and pack:
                pack.phase = "charging"
            elif action == "quarantine" and pack:
                pack.quarantined = True
            elif action == "release_from_quarantine" and pack:
                pack.quarantined = False
            elif action == "cancel":
                self.missions.pop(args["mission"], None)
        if kind == "charge_back" and pack and pack.landing and row["landing"] == pack.landing.number:
            landed = pack.landing
            metered_start = 1 - row["Ah_charged"] / row["Q_nominal_Ah"]
            return differences(charge_rest=(landed.rest, metered_start), charge_fc=(landed.fc, metered_start),
                               charge_energy=(landed.energy, metered_start))
        return {}

    def update(self, stream, time, row):
        key = row.get("pack")
        pack = None if key is None else self.packs.setdefault(key, Pack())
        if stream == "journal":
            return self._journal(pack, row)
        if stream == "public_event":
            kind = row["kind"]
            if kind == "mission_request":
                mission = row["mission"]
                self.missions[mission["id"]] = mission
            elif kind == "landing":
                self._land(pack, row, time)
            elif kind == "charge_complete":
                pack.soc, pack.phase = 1., "full"
            return {}
        if stream not in {"fc_report", "telemetry"} or pack is None or pack.landing is None:
            return {}
        landing = pack.landing
        if row.get("landing") != landing.number:
            return {}
        if stream == "fc_report":
            landing.fc = row["soc"]
            return differences(fc_energy=(landing.fc, landing.energy))

        status = row["kind"] == "telemetry_update"
        ambient, temp = row.get("ambient_C"), row.get("pack_C")
        prior_ambient = None if self.ambient is None else self.ambient[1]
        recent = self.ambient is not None and time - self.ambient[0] <= 30
        result = differences(thermal=(temp if temp not in ADC_LIMITS else None, landing.cool(time, ambient)),
                             ambient=(ambient, prior_ambient if recent else None),
                             status_rest_temperature=(temp, landing.observed_C if landing.thermal_at == time else None))
        if ambient is not None and not row.get("ambient_probe_invalid"):
            if prior_ambient is None or not recent or abs(ambient - prior_ambient) < 5:
                self.ambient = (time, ambient)
        if status:
            if temp is not None:
                landing.observed_C, landing.thermal_at = temp, time
            if ambient is not None:
                landing.ambient = ambient
            if row.get("unavailable"):
                pack.phase = "unavailable"
            return result

        landing.ambient, landing.observed_C, landing.thermal_at = ambient, temp, time
        landing.rest, landing.witness = row.get("rest_soc"), row.get("ml_soc")
        result.update(differences(rest_energy=(landing.rest, landing.energy), fc_energy=(landing.fc, landing.energy),
                                  rest_fc=(landing.rest, landing.fc), rest_witness=(landing.rest, landing.witness),
                                  fc_witness=(landing.fc, landing.witness)))
        if row.get("unavailable"):
            pack.phase = "unavailable"
        elif pack.phase not in {"charging", "full", "dispatched"}:
            pack.phase = "ready"
        readings = [v for v in (landing.fc, landing.rest, landing.witness) if v is not None]
        if readings:
            pack.soc = median(readings)
        if (not landing.recorded and not row.get("unavailable") and ambient is not None
                and not row.get("sensor_mismatch") and not row.get("ambient_probe_invalid")
                and landing.witness is not None and readings and max(readings) - min(readings) < .15):
            pack.history.append(landing)
            landing.recorded = True
        return result


def differences(**pairs):
    return {key: left - right for key, (left, right) in pairs.items() if left is not None and right is not None}
