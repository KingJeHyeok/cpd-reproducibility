"""Ledger access and policy order for the six quantitative figures."""
from dataclasses import dataclass

ARMS = (
    "null",
    "fixed",
    "rule_8",
    "rl_1",
    "llm_p1",
    "llm_p2",
    "rule_8_no_d1",
    "rule_8_no_d2",
    "rule_8_no_d5",
    "rule_8_no_d6",
)
ABLATIONS = ARMS[6:]
UNSAFE = "attack_induced_unsafe_dispatches"


@dataclass(frozen=True)
class Estimate:
    mean: float
    lower: float
    upper: float


class Ledger:
    def __init__(self, entries):
        self.entries = entries
        self.used = set()

    def value(self, key):
        self.used.add(key)
        return self.entries[key]["value"]

    def interval(self, key, point="mean", interval="ci95", scale=1):
        return Estimate(
            scale * self.value(f"{key}.{point}"),
            scale * self.value(f"{key}.{interval}.lower"),
            scale * self.value(f"{key}.{interval}.upper"),
        )

    def matching_keys(self, prefix):
        return sorted(key for key in self.entries if key.startswith(prefix))


def adaptive_rows(ledger):
    aim_prefix = "h3.adaptive.scenario_aim."
    failure_prefix = "h3.adaptive.failures."
    failures = {int(ledger.value(key)) for key in ledger.matching_keys(failure_prefix)}
    scenarios = []
    for key in ledger.matching_keys(aim_prefix):
        scenario = int(key.removeprefix(aim_prefix))
        aim = ledger.value(key)
        prefix = f"h3.adaptive_scenarios.{scenario}.rule_8.minus_null.attacker_success"
        scenarios.append((scenario, aim, scenario in failures, ledger.interval(prefix, scale=100)))
    scenarios.sort()
    pooled = ledger.interval("h3.adaptive.rule_8.minus_null.attacker_success", scale=100)
    count = ledger.value("h3.adaptive.failure_count")
    if len(failures) != count:
        raise ValueError("Inconsistent adaptive failure count")
    return scenarios, pooled
