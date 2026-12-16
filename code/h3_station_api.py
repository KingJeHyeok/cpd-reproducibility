"""DEV-only station replay and offline reporting for the existing B2 controller."""

import json
from pathlib import Path
import sys
from threading import Lock
from typing import Any, TypedDict


# The archived simulator uses top-level imports from analysis/.
ANALYSIS = Path(__file__).resolve().parents[1]
if str(ANALYSIS) not in sys.path:
    sys.path.insert(0, str(ANALYSIS))

REPLAY_LOCK = Lock()  # The archived adapters patch module state during replay.


class ShiftMetrics(TypedDict):
    attacker_success: bool | None
    unsafe_dispatches: int
    false_interventions: int
    time_to_containment_minutes: float | None
    verified_recovery: bool | None


class ShiftReplay(TypedDict):
    index: int
    seed: int
    library: str
    split: str
    e2e3: dict[str, Any]
    h3: ShiftMetrics


class DevStationReplay:
    """Use the frozen E2E-v3 DEV station and B2 rules with the existing scorer."""

    def __init__(self):
        from e2e3_replay import Replay, load_dev

        with REPLAY_LOCK:
            self._runner = Replay(load_dev())

    def run_shift(self, index: int, *, nominal: bool = False) -> ShiftReplay:
        """Replay a DEV shift and return offline results after ledger verification."""
        from e2e3_design import seed_for
        from e2e3_replay import public_boundary

        if type(index) is not int or index < 0:
            raise ValueError("DEV index must be a nonnegative integer")
        identity = {"index": index, "seed": seed_for("dev", index)}
        split = "nominal" if nominal else "primary"
        with REPLAY_LOCK:
            plan = self._runner.plan(identity, nominal=nominal)
            config = self._runner.configuration(split)
            with public_boundary():
                score = self._runner.arm(plan, config, "B2", self._runner.dev)
        return {
            "index": index,
            "seed": identity["seed"],
            "library": "dev",
            "split": split,
            "e2e3": score,
            "h3": {
                "attacker_success": None,
                "unsafe_dispatches": score["unsafe"],
                "false_interventions": score["false_interventions"],
                "time_to_containment_minutes": None,
                "verified_recovery": None,
            },
        }


def check_no_attack_parity() -> dict[str, int]:
    """Compare full B2 rows and the published DEV dry-run reference in memory."""
    from e2e3_design import OUT, read
    from e2e3_replay import public_boundary

    station = DevStationReplay()
    from e2e3_inference import objective

    reference = read(OUT / "e2e3_dry.json")
    identity = reference["identity"]
    if reference["library"] != "dev":
        raise RuntimeError("Expected the frozen DEV dry-run reference")
    # Registered DEV dry shift and the first two DEV C1 validation indices.
    cases = ((identity["index"], False), (3000000440000, False), (3000000440001, True))
    runner = station._runner
    for index, nominal in cases:
        wrapped = station.run_shift(index, nominal=nominal)
        with REPLAY_LOCK, public_boundary():
            plan = runner.plan({"index": index, "seed": wrapped["seed"]}, nominal=nominal)
            original = runner.archived.replay_arm(
                plan, runner.library, runner.configuration(wrapped["split"]), "T-none",
                runner.dev["v21"], runner.dev["std"], thermal_cut=runner.dev["v1"],
                record_calibration=runner.v3.collect_comparator,
            )
        score = wrapped["e2e3"]
        if runner.archived.canonical(score) != runner.archived.canonical(original):
            raise RuntimeError(f"B2 replay mismatch for DEV index {index}")
        if index == identity["index"]:
            if wrapped["seed"] != identity["seed"]:
                raise RuntimeError("DEV dry-run seed does not match its frozen identity")
            dry_row = {
                "published_loss": score["loss"],
                "primary_loss": objective(score),
                "hazard_unsafe": score["hazard"],
                "ledger_tip": score["ledger_tip"],
                "ledger_records": score["ledger_records"],
                "boundary_checks": score["audit"],
            }
            if dry_row != reference["arms"]["B2"]:
                raise RuntimeError("B2 replay mismatch against the published DEV dry run")
    return {"dev_shifts_checked": len(cases), "full_b2_rows_matched": len(cases), "frozen_dry_rows_matched": 1}


if __name__ == "__main__":
    print(json.dumps(check_no_attack_parity(), sort_keys=True))
