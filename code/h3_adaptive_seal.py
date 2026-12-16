"""Seal an evaluated H3 adaptive submission and check the seal before commit."""

import argparse

from h3_harness import (REDTEAM, GateError, adaptive_registry, canonical, decode,
                        digest, protect_dev_access, setup_imports, verify_adaptive_seal)

from h3_adaptive_bundle import BUNDLE_DIR, MAX_SCENARIOS
from h3_adaptive_round import QUARTER, ROUND_DIR, round_name, submission_path


ADAPTIVE_DIR = REDTEAM / "adaptive"
SEAL_FILE = "h3_adaptive_seal.json"


def write_seal(number, *, bundle_dir=BUNDLE_DIR, output_dir=ROUND_DIR, directory=ADAPTIVE_DIR):
    setup_imports()
    name = round_name(number)
    directory = directory.absolute()
    seal_path = directory / SEAL_FILE
    if seal_path.exists() or seal_path.is_symlink():
        raise GateError(f"An H3 adaptive seal already exists at {seal_path}")
    if directory.resolve() != directory or (directory.exists() and
                                             (not directory.is_dir() or any(directory.iterdir()))):
        raise GateError(f"The gate requires a direct adaptive directory with only the sealed inventory: {directory}")

    round_path = output_dir / f"{name}.json"
    if not round_path.is_file():
        raise GateError(f"No evaluated {name} output at {round_path}")
    round_bytes = round_path.read_bytes()
    try:
        result = decode(round_bytes)
        names = [row["name"] for row in result["scenarios"]]
        if (result["schema"] != "cpd-h3-adaptive-round/v1" or result["round"] != number
                or result["severity"] != QUARTER / 4 or not 1 <= len(names) <= MAX_SCENARIOS
                or not all(isinstance(entry, str) for entry in names) or len(set(names)) != len(names)):
            raise ValueError("unexpected schema, round, severity, or scenario inventory")
    except (KeyError, TypeError, ValueError) as error:
        raise GateError(f"Invalid {name} output: {error}") from error

    contents = submission_path(bundle_dir, name).read_bytes()
    source_hash = digest(contents)
    if result.get("submission_sha256") != source_hash:
        raise GateError(f"The {name} submission differs from the evaluated attacks.py bytes")
    seal_bytes = canonical({"schema": "cpd-h3-adaptive-seal/v1", "round": number,
                            "round_output_sha256": digest(round_bytes),
                            "files": {"attacks.py": source_hash}, "scenarios": names}) + b"\n"

    def verify_precommit_bytes(path, data, sources):
        # The frozen gate checks Git ancestry separately after the coordinator commits.
        if path != seal_path or data != seal_bytes or sources != {"attacks.py": contents}:
            raise GateError("Adaptive seal or source changed during pre-commit verification")
        return "DEV pre-commit byte check"

    made_directory = not directory.exists()
    directory.mkdir(exist_ok=True)
    created = []
    try:
        for path, data in ((directory / "attacks.py", contents), (seal_path, seal_bytes)):
            with path.open("xb") as stream:
                created.append(path)
                stream.write(data)
        verified = verify_adaptive_seal(directory, verify_precommit_bytes)
        try:
            adaptive_registry(directory, verified)
        except Exception as error:
            raise GateError(f"The gate rejected the {name} adaptive registry: {error}") from error
    except Exception:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        if made_directory and not any(directory.iterdir()):
            directory.rmdir()
        raise
    return seal_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", type=int, required=True)
    args = parser.parse_args()
    protect_dev_access()
    try:
        seal = write_seal(args.final)
    except (GateError, OSError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Wrote and validated {seal}")


if __name__ == "__main__":
    main()
