"""Tabular D3 policy using only the shared station-local screen and state."""

from h3_defender_api import Action
from h3_defender_rule import RuleDefender, THERMAL_EVIDENCE


PLAYBOOK = "playbook"
INCIDENT = "incident_only"
HOLD = "incident_and_hold"


class RLDefender(RuleDefender):
    def __init__(self, config, policy):
        super().__init__(config)
        self.policy = policy

    def _context(self, finding):
        channel, pack = finding.channel, finding.pack
        state = self.screen.physics.packs.get(pack)
        serviceable = state is None or state.phase in {"resting", "ready"}
        evidence = set(finding.evidence)
        if evidence & THERMAL_EVIDENCE:
            cue = "thermal"
        elif "charge_rest" in evidence:
            cue = self._diagnosis(finding)
        elif len(evidence) == 1:
            cue = finding.evidence[0]
        else:
            cue = "multiple"
        strength = max((abs(value) for value in finding.features.values()), default=None)
        band = "none" if strength is None else "low" if strength < 3 else "high"
        readiness = "ready" if serviceable and pack not in self.pending else "busy"
        return "|".join((channel, cue, band, readiness))

    def _choose(self, context, legal):
        choice = self.policy.get(context, PLAYBOOK)
        if choice not in legal:
            raise ValueError(f"Invalid learned D4 response for {context}: {choice}")
        return choice

    def _respond(self, delivery, findings):
        actions = []
        for item in findings:
            channel, pack = item.channel, item.pack
            key = (channel, pack, item.landing, item.evidence if channel == "operator_command" else ())
            # Repeated findings keep the same D4 deduplication and command handling.
            if key in self.seen:
                actions.extend(super()._respond(delivery, (item,)))
                continue
            context = self._context(item)
            legal = (PLAYBOOK, INCIDENT)
            if channel not in {"journal", "operator_command"} and pack is not None and context.endswith("|ready"):
                legal += (HOLD,)
            choice = self._choose(context, legal)
            if choice == PLAYBOOK:
                actions.extend(super()._respond(delivery, (item,)))
                continue
            self.seen.add(key)
            actions.append(self._record(delivery, item, self._diagnosis(item)))
            if choice == HOLD:
                actions.append(Action("hold", pack, channel, minutes=self.config["initial_hold_minutes"]))
        return actions
