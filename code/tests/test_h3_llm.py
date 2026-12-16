"""DEV tests for H3 prompt compilation and the LLM defender's station contract."""

from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep
import unittest
from unittest.mock import Mock


CPD = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CPD), str(CPD.parent)]

from h3_defender_api import Delivery
from h3_defender_llm import Decision, LLMDefender, TABLE_SCHEMA, load_table
from h3_defender_rl import HOLD, INCIDENT, PLAYBOOK
from h3_defender_rule import Finding
from h3_llm_compile import MODEL, OPTIONS, Ollama, compile_tables, decision_entry, parse_output, rebuild_tables
from h3_llm_contexts import full_domain
from h3_llm_dev import select_primary
from h3_llm_prompt import build_prompt, training_evidence


CONTEXT = "fc_soc|fc_read_unavailable|none|ready"
LEGAL = (PLAYBOOK, INCIDENT, HOLD)
OUTPUT = dict(diagnosis="sensor_fault", implicated_channel="fc_soc", response=HOLD, rationale="Check the pack.")
FINDING = Finding("fc_soc", "P1", ("fc_read_unavailable",), landing=1)


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


class CompilerTests(unittest.TestCase):
    def test_local_mock_compiler_agreement_validation_timeout_and_unload(self):
        # Station replay tests install a process-wide audit hook that disables networking.
        checked = run([sys.executable, "-B", __file__, "CompilerTests.run_mock_compiler"],
                      capture_output=True, text=True, errors="replace", timeout=30)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)

    def run_mock_compiler(self):
        seen = []
        busy = "fc_soc|fc_read_unavailable|none|busy"
        timeout = "journal|journal_record_hash|none|ready"
        disagreement = "telemetry_update|thermal|high|ready"

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def reply(self, value):
                data = json.dumps(value).encode()
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                    pass

            def do_GET(self):
                seen.append((self.path, None))
                if self.path == "/api/tags":
                    self.reply({"models": [{"name": MODEL, "digest": "mock-digest"}]})
                else:
                    self.reply({"version": "mock-version"})

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                seen.append((self.path, payload))
                if payload.get("keep_alive") == 0:
                    self.reply({"done": True})
                    return
                prompt = payload["messages"][-1]["content"]
                context = prompt.splitlines()[0].removeprefix("Context: ")
                first = sum(other == payload for _, other in seen) == 1
                if context == timeout and first:
                    sleep(.7)
                response = HOLD if context in {CONTEXT, busy} else PLAYBOOK
                if context == disagreement and first:
                    response = INCIDENT
                rationale = "Check the sensor." if context == CONTEXT and first else OUTPUT["rationale"]
                self.reply({"message": {"content": json.dumps(OUTPUT | {"response": response, "rationale": rationale})}})

        with TemporaryDirectory(prefix="h3_llm_unit_") as directory, ExitStack() as resources:
            server = resources.enter_context(ThreadingHTTPServer(("127.0.0.1", 0), Handler))
            runner = Thread(target=server.serve_forever, daemon=True)
            runner.start()
            resources.callback(runner.join)
            resources.callback(server.shutdown)
            root = Path(directory)
            context_file, training_file, log = (root / name for name in ("contexts.json", "training.json", "run.jsonl"))
            write_json(context_file, dict(schema="cpd-h3-llm-contexts/v1", rule_configuration=8, pairs=[
                {"context": key, "legal": legal, "frequency": {"selection": 987654, "clean_cap": 123987}}
                for key, legal in ((CONTEXT, LEGAL), (busy, LEGAL[:2]), (timeout, LEGAL[:2]), (disagreement, LEGAL))]))
            write_json(training_file, dict(episodes=[{"context": CONTEXT}] * 3,
                                           advantages={CONTEXT: {HOLD: {"trials": 3, "mean": 1.5, "se": .2}}}))
            compiler = Ollama(f"http://127.0.0.1:{server.server_port}", timeout=.5)
            tables = compile_tables(context_file, training_file, root, log, compiler)
            entries = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
            for name, table in tables.items():
                saved = load_table(root / f"h3_llm_table_{name}.json", name)
                self.assertEqual(table["metadata"]["model_digest"], "mock-digest")
                self.assertEqual(table["metadata"]["ollama_version"], "mock-version")
                self.assertEqual(table["metadata"]["full_output_agreement"], 0)
                self.assertEqual(table["metadata"]["decision_field_agreement"], 1)
                self.assertEqual(saved[CONTEXT, LEGAL].response, HOLD)
                self.assertFalse(saved[CONTEXT, LEGAL].fallback)
                for key, legal in ((busy, LEGAL[:2]), (timeout, LEGAL[:2]), (disagreement, LEGAL)):
                    self.assertEqual(saved[key, legal], Decision(PLAYBOOK, 20., True))
            for variant in tables:
                groups = {row["context"]: row for row in entries if row.get("event") == "decision" and row["variant"] == variant}
                self.assertTrue(groups[CONTEXT]["agreement"])
                self.assertFalse(groups[CONTEXT]["full_output_agreement"])
                calls = groups[CONTEXT]["calls"]
                self.assertEqual(groups[CONTEXT]["latency_seconds"], sum(call["latency_seconds"] for call in calls) / 2)
                self.assertEqual([item["status"] for item in groups[busy]["calls"]], ["invalid_output", "invalid_output"])
                self.assertEqual([item["status"] for item in groups[timeout]["calls"]], ["timeout", "valid"])
                self.assertTrue(all(item["valid"] for item in groups[disagreement]["calls"]))
                self.assertFalse(groups[disagreement]["agreement"])
            self.assertEqual(seen[:2], [("/api/tags", None), ("/api/version", None)])
            self.assertEqual(seen[-1], ("/api/chat", {"model": MODEL, "keep_alive": 0, "stream": False}))
            requests = seen[2:-1]
            self.assertEqual(len(requests), 16)
            for (route, one), (_, two) in zip(requests[::2], requests[1::2], strict=True):
                self.assertEqual(route, "/api/chat")
                self.assertEqual(one, two)
                self.assertEqual(one["options"], OPTIONS)
                self.assertEqual(one["model"], MODEL)
                self.assertFalse(one["stream"])
                user = one["messages"][-1]["content"]
                self.assertNotIn("987654", user)
                self.assertNotIn("123987", user)
                if "DEV training evidence" in user and f"Context: {CONTEXT}\n" in user:
                    self.assertIn(f"{HOLD}: 3 trials, mean reward difference 1.5.", user)

            # Simulate the old log's rationale-only fallback and shuffled decision records.
            for row in entries:
                if row.get("context") == CONTEXT:
                    row.update(agreement=False, fallback=True, response=PLAYBOOK, latency_seconds=20.)
            log.write_text("\n".join(map(json.dumps, [entries[0], *reversed(entries[1:])])) + "\n", encoding="utf-8")
            original_log = log.read_bytes()
            original_tables = {path: path.read_bytes() for path in root.glob("h3_llm_table_*.json")}
            before = seen.copy()
            self.assertEqual(rebuild_tables(context_file, training_file, root, log), tables)
            self.assertEqual(log.read_bytes(), original_log)
            self.assertEqual({path: path.read_bytes() for path in original_tables}, original_tables)
            self.assertEqual(seen, before)

    def test_each_decision_field_is_required_to_match(self):
        calls = [{"latency_seconds": .5}, {"latency_seconds": 1.5}]
        for field, alternate in (("diagnosis", "cyber_attack"), ("implicated_channel", "rest_sample"),
                                 ("response", INCIDENT)):
            with self.subTest(field=field):
                entry, output, full, agrees = decision_entry(CONTEXT, LEGAL, calls, OUTPUT, OUTPUT | {field: alternate})
                self.assertEqual((entry["response"], entry["latency_seconds"], entry["fallback"]), (PLAYBOOK, 20., True))
                self.assertEqual((output, full, agrees), (None, False, False))

    def test_schema_and_prompt(self):
        self.assertEqual(parse_output(json.dumps(OUTPUT), LEGAL), OUTPUT)
        for wrong in (OUTPUT | {"rationale": "word " * 41}, OUTPUT | {"diagnosis": "mistake"},
                      OUTPUT | {"implicated_channel": 5}, OUTPUT | {"extra": "value"}):
            with self.assertRaises(ValueError):
                parse_output(json.dumps(wrong), LEGAL)
        with self.assertRaises(ValueError):
            parse_output(json.dumps(OUTPUT), LEGAL[:2])
        with self.assertRaises(ValueError):
            parse_output(json.dumps(OUTPUT)[:-1] + ', "response": "playbook"}', LEGAL)
        evidence = training_evidence(dict(episodes=[{"context": CONTEXT}], advantages={}))
        self.assertEqual(build_prompt("P1", CONTEXT, LEGAL, evidence), build_prompt("P1", CONTEXT, LEGAL))
        self.assertIn("0 trials", build_prompt("P2", CONTEXT, LEGAL, evidence)[-1]["content"])


class DefenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((CPD / "frozen/h3_full_rule.json").read_bytes())

    def test_context_domain_matches_manifest(self):
        manifest = json.loads((CPD / "out/h3_llm_contexts.json").read_bytes())
        pairs = {(row["context"], tuple(row["legal"])) for row in manifest["pairs"]}
        self.assertEqual(pairs, full_domain(self.config))
        self.assertEqual(len(pairs), 77)
        self.assertIn((CONTEXT, LEGAL), pairs)
        self.assertNotIn((CONTEXT, LEGAL[:2]), pairs)
        self.assertNotIn(("journal|anchor_prefix_mismatch|none|busy", LEGAL[:2]), pairs)
        self.assertEqual(sum(row["total"] for row in manifest["pairs"]), sum(manifest["panel_totals"].values()))

    def test_action_batch_waits_and_holds_at_first_eligible_delivery(self):
        defender = LLMDefender(self.config, {(CONTEXT, LEGAL): Decision(HOLD, 12.)})
        defender.screen.observe = Mock(side_effect=[(FINDING,), (), (), (FINDING,)])
        self.assertEqual(defender.on_delivery(self.delivery(42.)), ())
        self.assertEqual(defender.on_delivery(self.delivery(42.19)), ())
        self.assertEqual(defender.incidents, [])
        actions = defender.on_delivery(self.delivery(42.21))
        self.assertEqual([action.kind for action in actions], ["incident", "hold"])
        self.assertEqual(actions[-1].minutes, self.config["initial_hold_minutes"])
        self.assertEqual(defender.incidents[0]["time"], 42.21)
        self.assertEqual(defender.on_delivery(self.delivery(43.)), ())
        self.assertEqual((defender.first_findings, defender.fallback_calls, defender.decision_calls), (1, 0, 2))

    def test_fallback_call_counts_include_repeats_and_missing_legal_sets(self):
        for entry in ({(CONTEXT, LEGAL[:2]): Decision(INCIDENT, 0.)}, {(CONTEXT, LEGAL): Decision(PLAYBOOK, 20., True)}):
            with self.subTest(table=entry):
                defender = LLMDefender(self.config, entry)
                defender.screen.observe = Mock(side_effect=[(FINDING,), (FINDING,), (), (FINDING,)])
                self.assertEqual(defender.on_delivery(self.delivery(42.)), ())
                self.assertEqual(defender.on_delivery(self.delivery(42.2)), ())
                self.assertFalse(defender.pending)
                actions = defender.on_delivery(self.delivery(42.5))
                self.assertEqual([action.kind for action in actions], ["incident", "reacquire"])
                self.assertEqual(defender.pending["P1"].start, 42.5)
                self.assertEqual(defender.on_delivery(self.delivery(42.6)), ())
                self.assertEqual((defender.first_findings, defender.fallback_calls, defender.decision_calls), (1, 3, 3))
                self.assertEqual(defender.missing_calls, 3 if (CONTEXT, LEGAL) not in entry else 0)
                self.assertEqual(defender.inference_seconds, 20.)

    def test_table_rejects_illegal_response_and_bad_fallback_latency(self):
        with TemporaryDirectory(prefix="h3_llm_table_") as directory:
            path = Path(directory) / "table.json"
            for row in (dict(legal=list(LEGAL[:2]), response=HOLD, fallback=False, latency_seconds=.1),
                        dict(legal=list(LEGAL), response=PLAYBOOK, fallback=True, latency_seconds=.1)):
                write_json(path, dict(schema=TABLE_SCHEMA, variant="P1", rule_configuration=8,
                                      entries=[row | {"context": CONTEXT}]))
                with self.assertRaises(ValueError):
                    load_table(path)

    @staticmethod
    def delivery(now):
        return Delivery.station_message("supervisor_clock", now, {"journal_digest": ""})


class SelectionTests(unittest.TestCase):
    def test_rate_boundary_safety_gate_and_cross_variant_ties(self):
        def score(successes, fallback_calls, unsafe):
            counts = dict(fallback_calls=fallback_calls, d3_calls=100, fallback_rate=fallback_calls / 100)
            return dict(successes=successes, attacked_runs=32, clean_caps_pass=True,
                        attack_induced_unsafe_dispatches=unsafe, timing={"combined": counts})

        rule = dict(selected=8, configs=[dict(number=8, attacker_success=4, eligible=True)],
                    safety_gate=5, baseline_induced_unsafe={"null": 6, "fixed": 5})
        rl = {"selected": 1, "safety_gate": 5, "candidates": {"1": dict(successes=4, status="complete",
                                                                     attacked_runs=32, eligible=True)}}
        candidates = {"P1": score(4, 5, 5), "P2": score(0, 6, 4)}
        result = select_primary(candidates, rule, rl, 20, 32)
        self.assertEqual((result["primary"], result["llm_configuration"]), ("rule", "P1"))
        self.assertFalse(candidates["P2"]["eligible"])
        candidates["P2"] = score(4, 5, 5)
        self.assertEqual(select_primary(candidates, rule, rl, 20, 32)["llm_configuration"], "P1")
        candidates["P2"] = score(0, 6, 4)
        rule["configs"][0]["attacker_success"] = 5
        self.assertEqual(select_primary(candidates, rule, rl, 20, 32)["primary"], "llm")
        candidates["P1"]["attack_induced_unsafe_dispatches"] = 6
        self.assertEqual(select_primary(candidates, rule, rl, 20, 32)["primary"], "rl")


if __name__ == "__main__":
    unittest.main()
