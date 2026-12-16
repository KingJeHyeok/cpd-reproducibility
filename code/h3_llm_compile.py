"""Compile the H3 D3 prompt tables or rebuild them from recorded Ollama calls."""

import argparse
from hashlib import sha256
from http.client import HTTPException
import json
from math import isfinite
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from time import perf_counter
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

from h3_defender_llm import FALLBACK_SECONDS, LEGAL_SETS, TABLE_SCHEMA
from h3_defender_rl import PLAYBOOK
from h3_llm_prompt import DIAGNOSES, VARIANTS, build_prompt, output_schema, training_evidence


HERE = Path(__file__).resolve().parent
BASE_URL = "http://127.0.0.1:11434"
MODEL = "qwen2.5:14b"
OPTIONS = dict(temperature=0, seed=2026120701, num_ctx=4096, num_predict=200)
DECISION_FIELDS = ("diagnosis", "implicated_channel", "response")


class Ollama:
    def __init__(self, base_url=BASE_URL, timeout=FALLBACK_SECONDS):
        self.base_url = base_url
        self.timeout = timeout
        self.opener = build_opener(ProxyHandler({}))

    def request(self, endpoint, payload=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(f"{self.base_url}/api/{endpoint}", data=data,
                          headers={"Content-Type": "application/json"})
        result = Queue(maxsize=1)

        def read():
            try:
                with self.opener.open(request, timeout=self.timeout) as response:
                    result.put((response.read().decode("utf-8", errors="replace"), None))
            except (HTTPException, OSError, ValueError) as error:
                result.put((None, error))

        # urllib's socket timeout bounds idle I/O. The queue also bounds the entire call.
        Thread(target=read, daemon=True).start()
        try:
            body, error = result.get(timeout=self.timeout)
        except Empty:
            raise TimeoutError(f"Ollama /api/{endpoint} exceeded {self.timeout:g} s") from None
        if isinstance(error, URLError) and isinstance(error.reason, TimeoutError):
            raise TimeoutError(str(error.reason)) from error
        if error is not None:
            raise error
        return body


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON object key")
    return result


def parse_output(raw, legal):
    data = json.loads(raw, object_pairs_hook=unique_object)
    fields = set(output_schema(legal)["required"])
    if (not isinstance(data, dict) or data.keys() != fields or not all(isinstance(value, str) for value in data.values())
            or data["diagnosis"] not in DIAGNOSES or data["response"] not in legal
            or len(data["rationale"].split()) > 40):
        raise ValueError("Output does not satisfy the decision schema")
    return data


def call(client, payload, legal):
    started = perf_counter()
    raw = envelope = None
    decision = None
    latency = None
    try:
        envelope = client.request("chat", payload)
        latency = perf_counter() - started
        raw = json.loads(envelope)["message"]["content"]
        decision = parse_output(raw, legal)
    except (HTTPException, OSError, KeyError, TypeError, ValueError) as error:
        status = ("timeout" if isinstance(error, TimeoutError) else
                  "http_error" if isinstance(error, (HTTPException, OSError)) else "invalid_output")
        return dict(raw_output=raw if isinstance(raw, str) else envelope,
                    latency_seconds=latency if latency is not None else perf_counter() - started,
                    valid=False, status=status, error=str(error)), None
    if latency > client.timeout:
        return dict(raw_output=raw, latency_seconds=latency, valid=False, status="timeout"), None
    return dict(raw_output=raw, latency_seconds=latency, valid=True, status="valid"), decision


def context_pairs(contexts_bytes):
    contexts = json.loads(contexts_bytes)
    pairs = [(row["context"], tuple(row["legal"])) for row in contexts["pairs"]]
    if (contexts["schema"] != "cpd-h3-llm-contexts/v1" or contexts["rule_configuration"] != 8
            or not pairs or len(set(pairs)) != len(pairs) or not all(legal in LEGAL_SETS for _, legal in pairs)):
        raise ValueError("Invalid context manifest")
    return sorted(pairs)


def decision_entry(context, legal, calls, left, right):
    both_valid = left is not None and right is not None
    full = both_valid and left == right
    agrees = both_valid and all(left[field] == right[field] for field in DECISION_FIELDS)
    latency = sum(item["latency_seconds"] for item in calls) / 2 if agrees else FALLBACK_SECONDS
    entry = dict(context=context, legal=list(legal), response=left["response"] if agrees else PLAYBOOK,
                 latency_seconds=latency, fallback=not agrees)
    return entry, left if agrees else None, full, agrees


def make_table(variant, metadata, training_hash, rows):
    return dict(schema=TABLE_SCHEMA, variant=variant, rule_configuration=8,
                metadata=metadata | ({"training_sha256": training_hash} if variant == "P2" else {}) | dict(
                    full_output_agreement=sum(full for _, _, full, _ in rows),
                    decision_field_agreement=sum(agrees for _, _, _, agrees in rows)),
                entries=[entry | {"output": output} for entry, output, _, _ in rows])


def write_table(frozen_dir, variant, table):
    path = frozen_dir / f"h3_llm_table_{variant}.json"
    document = json.dumps(table, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    path.write_text(document, encoding="utf-8", newline="\n")
    digest = sha256(path.read_bytes()).hexdigest()
    fallbacks = sum(row["fallback"] for row in table["entries"])
    print(f"Wrote {path} SHA-256 {digest} ({fallbacks} fallbacks)", flush=True)
    return digest, fallbacks


def rebuild_tables(contexts_path, training_path, frozen_dir, log_path):
    contexts_bytes = contexts_path.read_bytes()
    pairs = context_pairs(contexts_bytes)
    with log_path.open(encoding="utf-8") as log:
        records = [json.loads(line, object_pairs_hook=unique_object) for line in log]
    start = records[0]
    prompt_hash = sha256((HERE / "h3_llm_prompt.py").read_bytes()).hexdigest()
    training_hash = sha256(training_path.read_bytes()).hexdigest()
    if (start["event"] != "start" or start["pair_count"] != len(pairs)
            or start["context_sha256"] != sha256(contexts_bytes).hexdigest()
            or start["training_sha256"] != training_hash or start["prompt_sha256"] != prompt_hash):
        raise ValueError("Compile log does not match the context manifest, prompt or training evidence")
    metadata = {key: value for key, value in start.items() if key not in {"event", "training_sha256", "pair_count"}}
    decisions = {}
    for row in records[1:]:
        if row["event"] != "decision":
            continue
        key = row["variant"], row["context"], tuple(row["legal"])
        if key in decisions or len(row["calls"]) != 2:
            raise ValueError(f"Expected exactly two logged calls for {key}")
        decisions[key] = row["calls"]
    if decisions.keys() != {(variant, context, legal) for variant in VARIANTS for context, legal in pairs}:
        raise ValueError("Compile log does not cover the registered context pairs for both variants")

    tables = {}
    for variant in VARIANTS:
        rows = []
        for context, legal in pairs:
            calls = decisions[variant, context, legal]
            outputs = []
            for item in calls:
                latency = item["latency_seconds"]
                if (not isfinite(latency) or latency < 0 or type(item["valid"]) is not bool
                        or item["valid"] != (item["status"] == "valid")
                        or item["valid"] and latency > metadata["timeout_seconds"]):
                    raise ValueError(f"Invalid logged call metadata for {variant} {context} {legal}")
                outputs.append(parse_output(item["raw_output"], legal) if item["valid"] else None)
            rows.append(decision_entry(context, legal, calls, *outputs))
        tables[variant] = make_table(variant, metadata, training_hash, rows)
    for variant, table in tables.items():
        write_table(frozen_dir, variant, table)
    return tables


def compile_tables(contexts_path, training_path, frozen_dir, log_path, client):
    contexts_bytes, training_bytes = contexts_path.read_bytes(), training_path.read_bytes()
    pairs = context_pairs(contexts_bytes)
    evidence = training_evidence(json.loads(training_bytes))
    tables = {}
    with log_path.open("w", encoding="utf-8", newline="\n") as log:
        def record(**entry):
            log.write(json.dumps(entry, ensure_ascii=False, allow_nan=False) + "\n")
            log.flush()

        tags = json.loads(client.request("tags"))["models"]
        digest = next((row.get("digest") for row in tags if MODEL in (row.get("name"), row.get("model"))), None)
        if not digest:
            raise ValueError(f"Local model digest not found in /api/tags: {MODEL}")
        version = json.loads(client.request("version"))["version"]
        metadata = dict(model=MODEL, model_digest=digest, ollama_version=version, options=OPTIONS,
                        timeout_seconds=client.timeout, context_sha256=sha256(contexts_bytes).hexdigest(),
                        prompt_sha256=sha256((HERE / "h3_llm_prompt.py").read_bytes()).hexdigest())
        training_hash = sha256(training_bytes).hexdigest()
        record(event="start", training_sha256=training_hash, pair_count=len(pairs), **metadata)
        try:
            for variant in VARIANTS:
                rows = []
                for context, legal in pairs:
                    payload = dict(model=MODEL, messages=build_prompt(variant, context, legal, evidence),
                                   format=output_schema(legal), options=OPTIONS, stream=False)
                    first, left = call(client, payload, legal)
                    second, right = call(client, payload, legal)
                    calls = [first, second]
                    entry, output, full, agrees = decision_entry(context, legal, calls, left, right)
                    record(event="decision", variant=variant, **entry, calls=calls, agreement=agrees,
                           full_output_agreement=full)
                    rows.append((entry, output, full, agrees))
                tables[variant] = make_table(variant, metadata, training_hash, rows)
        finally:
            try:
                reply = json.loads(client.request("chat", dict(model=MODEL, keep_alive=0, stream=False)))
                if not isinstance(reply, dict) or reply.get("done") is not True:
                    raise ValueError(f"Ollama did not confirm unload: {reply}")
                record(event="unload", success=True, reply=reply)
            except (HTTPException, OSError, ValueError) as error:
                record(event="unload", success=False, error=str(error))
                raise
        for variant, table in tables.items():
            digest, fallbacks = write_table(frozen_dir, variant, table)
            record(event="table_written", variant=variant, sha256=digest, fallback_entries=fallbacks)
    return tables


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-log", action="store_true", help="Rebuild both tables without contacting Ollama")
    args = parser.parse_args()
    paths = (HERE / "out/h3_llm_contexts.json", HERE / "out/h3_rl_training.json", HERE / "frozen",
             HERE / "out/h3_llm_compile.jsonl")
    if args.from_log:
        rebuild_tables(*paths)
    else:
        compile_tables(*paths, Ollama())


if __name__ == "__main__":
    main()
