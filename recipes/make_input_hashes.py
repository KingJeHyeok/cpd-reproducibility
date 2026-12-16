"""Collect checksums from the archived inventories and configuration files.

From the archive root run python -I recipes/make_input_hashes.py.
The output includes hash-shaped values already recorded in those files.
It does not recompute digests of the original datasets.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results" / "out"
FROZEN = REPO / "configs" / "frozen"

HEX = re.compile(r"^[0-9a-fA-F]{32}$|^[0-9a-fA-F]{40}$|^[0-9a-fA-F]{64}$")
HASH_KEYS = {"sha256", "sha_256", "sha", "md5", "checksum", "digest", "hash", "p1_audit_sha256"}


def walk(node, trail, sink):
    """Collect (hash, json-path) pairs: any string that is a bare hex digest, or a dict/list of them."""
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{trail}.{key}" if trail else str(key)
            if isinstance(value, str) and (key.lower() in HASH_KEYS or HEX.match(value)):
                if HEX.match(value):
                    sink.append((value.lower(), here))
            else:
                walk(value, here, sink)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            walk(value, f"{trail}[{i}]", sink)
    elif isinstance(node, str) and HEX.match(node):
        sink.append((node.lower(), trail))


def from_json(path):
    rows = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"# WARNING: {path} not found — run the prep scripts first", file=sys.stderr)
        return rows
    walk(data, "", rows)
    return [(h, f"{path.name}::{where}") for h, where in rows]


def from_frozen_sha256(path):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        digest = parts[0].lower()
        name = parts[-1] if len(parts) > 1 else path.stem
        if HEX.match(digest):
            rows.append((digest, f"frozen/{path.name}::{name}"))
    return rows


def main():
    rows = []
    for name in ("p1_audit.json", "p1b_manifest.json", "h3_input_inventory_attempt_1.json"):
        rows += from_json(OUT / name)
    for sha in sorted(FROZEN.glob("*.sha256")):
        rows += from_frozen_sha256(sha)

    seen = set()
    emitted = 0
    for digest, label in rows:
        key = (digest, label)
        if key in seen:
            continue
        seen.add(key)
        print(f"{digest}  {label}")
        emitted += 1
    print(f"# {emitted} input hashes aggregated", file=sys.stderr)
    if not emitted:
        sys.exit("No hashes found — did the preparation scripts run?")


if __name__ == "__main__":
    main()
