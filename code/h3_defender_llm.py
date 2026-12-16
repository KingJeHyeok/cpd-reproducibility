"""Configuration-8 defender with compiled LLM responses and modeled action latency."""

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
import json
from math import isfinite

from h3_defender_rl import HOLD, INCIDENT, PLAYBOOK, RLDefender


TABLE_SCHEMA = "cpd-h3-llm-table/v1"
FALLBACK_SECONDS = 20.
LEGAL_SETS = {(PLAYBOOK, INCIDENT), (PLAYBOOK, INCIDENT, HOLD)}


@dataclass(frozen=True, slots=True)
class Decision:
    response: str
    latency_seconds: float
    fallback: bool = False


FALLBACK = Decision(PLAYBOOK, FALLBACK_SECONDS, True)


def load_table(path, variant=None):
    document = json.loads(path.read_text(encoding="utf-8"))
    if (document["schema"] != TABLE_SCHEMA or document["variant"] not in {"P1", "P2"}
            or (variant is not None and document["variant"] != variant)
            or document["rule_configuration"] != 8):
        raise ValueError(f"Unexpected LLM table header in {path}")
    table = {}
    for row in document["entries"]:
        legal = tuple(row["legal"])
        key = row["context"], legal
        response, latency, fallback = row["response"], row["latency_seconds"], row["fallback"]
        if (not isinstance(row["context"], str) or len(row["context"].split("|")) != 4 or legal not in LEGAL_SETS
                or key in table or response not in legal or type(fallback) is not bool
                or type(latency) not in {int, float} or not isfinite(latency) or not 0 <= latency <= FALLBACK_SECONDS
                or (fallback and (response, latency) != (PLAYBOOK, FALLBACK_SECONDS))):
            raise ValueError(f"Invalid LLM table entry in {path}: {row}")
        table[key] = Decision(response, latency, fallback)
    return table


class LLMDefender(RLDefender):
    """Reuse RL's first-finding gate and return due batches on normal station deliveries."""

    def __init__(self, config, table, *, zero_latency=False, batch_events=None):
        super().__init__(config, {})
        self.table = table
        self.zero_latency = zero_latency
        self._batch_events = batch_events
        self.fallback_calls = self.missing_calls = self.first_findings = 0
        self.inference_seconds = 0.
        self.applied_first_findings = 0
        self.action_wait_seconds = 0.
        self._inherited = {}
        self._scheduled = []
        self._ordinal = count()
        self._decision = None
        self._defer_request = False
        self._deferred_request = None

    def _choose(self, context, legal):
        key = context, legal
        decision = self.table.get(key, FALLBACK)
        if self.zero_latency:
            decision = Decision(decision.response, 0., decision.fallback)
        self._decision = decision, key not in self.table, context
        return decision.response

    def _enqueue(self, context, now, due, actions, incidents, request):
        ordinal = next(self._ordinal)
        heappush(self._scheduled, (due, ordinal, actions, incidents, request))
        if self._batch_events is not None:
            self._batch_events.append(("queued", ordinal, context, now, due, tuple(actions)))

    def _request(self, finding, now, *, repeat=False):
        actions = super()._request(finding, now, repeat=repeat)
        if self._defer_request and actions and self._decision[0].latency_seconds > 0:
            # D5's two-minute window begins when the station receives the action.
            del self.pending[finding.pack]
            self.requested.discard((finding.pack, finding.channel, finding.landing))
            self._deferred_request = finding
        return actions

    def _respond(self, delivery, findings):
        immediate = []
        fallback_call = missing_call = False
        for item in findings:
            key = (item.channel, item.pack, item.landing, item.evidence if item.channel == "operator_command" else ())
            if key in self._inherited:
                due, fallback, missing, context = self._inherited[key]
                actions = super()._respond(delivery, (item,))
                if delivery.time >= due:
                    immediate.extend(actions)
                elif actions:
                    self._enqueue(context, delivery.time, due, actions, [], None)
            else:
                self._defer_request = True
                first_incident = len(self.incidents)
                try:
                    actions = super()._respond(delivery, (item,))
                finally:
                    self._defer_request = False
                decision, missing, context = self._decision
                fallback = decision.fallback
                due = delivery.time + decision.latency_seconds / 60.
                self._inherited[key] = due, fallback, missing, context
                self.first_findings += 1
                self.inference_seconds += decision.latency_seconds
                if decision.latency_seconds == 0:
                    self.applied_first_findings += 1
                    immediate.extend(actions)
                else:
                    incidents = self.incidents[first_incident:]
                    del self.incidents[first_incident:]
                    self._enqueue(context, delivery.time, due, actions, incidents, self._deferred_request)
                    self._deferred_request = None
            fallback_call |= fallback
            missing_call |= missing
        self.fallback_calls += fallback_call
        self.missing_calls += missing_call
        return immediate

    def on_delivery(self, delivery):
        immediate = super().on_delivery(delivery)
        due_actions = []
        while self._scheduled and self._scheduled[0][0] <= delivery.time:
            _, ordinal, actions, incidents, request = heappop(self._scheduled)
            if self._batch_events is not None:
                self._batch_events.append(("released", ordinal, delivery.time))
            if incidents:
                self.applied_first_findings += 1
                self.action_wait_seconds += (delivery.time - incidents[0]["time"]) * 60.
            self.incidents.extend(incident | {"time": delivery.time} for incident in incidents)
            for action in actions:
                if action.kind == "reacquire" and request is not None:
                    due_actions.extend(self._request(request, delivery.time))
                else:
                    due_actions.append(action)
        return (*due_actions, *immediate)
