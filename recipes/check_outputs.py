"""Verify the ledger, recorded input inventory and optionally the eight figures."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figures", action="store_true", help="also check PDF and PNG bytes")
    args = parser.parse_args()
    checks = (ROOT / "hashes/outputs.sha256").read_text(encoding="utf-8").splitlines()
    checked = 0
    for line in checks:
        expected, name = line.split("  ", 1)
        if name.startswith("results/figs/") and not args.figures:
            continue
        file = ROOT / name
        if not file.is_file():
            sys.exit(f"Missing output: {name}. Run the build steps in README.md first.")
        if hashlib.sha256(file.read_bytes()).hexdigest() != expected:
            sys.exit(f"SHA-256 mismatch: {name}. For plots, check the rendering environment.")
        checked += 1
    expected_count = 19 if args.figures else 3
    if checked != expected_count:
        sys.exit("Incomplete output checksum list")
    inventory = subprocess.check_output(
        [sys.executable, "-I", str(ROOT / "recipes/make_input_hashes.py")], cwd=ROOT)
    if inventory.splitlines() != (ROOT / "hashes/INPUT_HASHES.sha256").read_bytes().splitlines():
        sys.exit("Recorded input inventory differs from the archived list")
    print(f"Verified {checked} outputs and {len(inventory.splitlines()):,} inventory entries.")


if __name__ == "__main__":
    main()
