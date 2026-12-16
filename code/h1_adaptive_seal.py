"""Record the SHA-256, size and submission time of the attacker's submitted attack.py.

Writes analysis/cpd/h1_adaptive_seal.json. The evaluator refuses to run a module
whose digest does not match this seal, so the procedure cannot change after sealing.
This tool reads a file and records a hash; it contains no attack.
"""

import argparse
import datetime as dt
import json
from pathlib import Path

if __package__:
    from . import h1_adaptive_common as common
else:
    import h1_adaptive_common as common

SEAL_PATH = Path(__file__).resolve().parent / "h1_adaptive_seal.json"


def seal(module_path):
    module_path = Path(module_path)
    if module_path.suffix != ".py" or not module_path.is_file():
        raise SystemExit(f"Not a Python file: {module_path}")
    record = {
        "label": "H1 white-box attack submission seal (DEV only, exploratory)",
        "module": module_path.name,
        "sha256": common.file_digest(module_path),
        "bytes": module_path.stat().st_size,
        "sealed_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    SEAL_PATH.write_text(json.dumps(record, indent=2) + "\n", encoding="ascii")
    print(json.dumps(record, indent=2))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", help="path to the submitted attack.py")
    seal(parser.parse_args().module)


if __name__ == "__main__":
    main()
