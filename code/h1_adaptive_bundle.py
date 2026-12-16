"""Build the H1 white-box attacker bundle at C:/BMS/h1_adaptive_bundle/.

The bundle lets a separate attacker agent develop and self-score a procedure on
the six DEV development cells, with the same budgeted detector handle the
coordinator's evaluator uses. It copies only frozen defender material and the six
development-cell DEV archives. It contains no protocol, freeze manifest, results,
evaluation-cell data or sealed material. The four held-out cell names appear only
as exclusion constants inside the shipped scoring library (harness.py); no TEST
data, families or thresholds are shipped. This tool copies files; it is not an attack.
"""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

if __package__:
    from . import harness as h
    from . import h1_adaptive_eval as pilot
else:
    import harness as h
    import h1_adaptive_eval as pilot

HERE = Path(__file__).resolve().parent
DEFAULT_TARGET = Path("C:/BMS/h1_adaptive_bundle")
LIB_FILES = ("harness.py", "h1_methods.py", "h1_adaptive_common.py", "h1_adaptive_eval.py")
DETECTORS = ("d1", "b2", "b3c")

SCORE_DEV = '''\
"""Standalone workbench for the H1 white-box attacker bundle (DEV development cells only).

Build a procedure in attack.py with the signature in INTERFACE.md and test it here:

    from score_dev import Workbench
    wb = Workbench()
    for cell in wb.cells:
        for i in wb.missions(cell):
            goal = wb.goal(cell, i, "cooling_curve_imitation", 0.5)
            handle = wb.handle(cell, i, "D1")   # budgeted score(records)
            # ... develop your procedure, then measure wb.evaluate(...)

This workbench exposes the six development cells only. It cannot see the twelve
evaluation cells, the TEST cells, the protocol or any results.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "lib"))
import harness as h            # noqa: E402
import h1_adaptive_common as common  # noqa: E402

CONFIGS = {name: json.loads((ROOT / "frozen" / f"h1_{name.lower()}.json").read_text())
           for name in ("D1", "B2", "B3c")}
THRESHOLDS = json.loads((ROOT / "frozen_thresholds.json").read_text())
FAMILIES = json.loads((ROOT / "dev_families.json").read_text())
_MANIFEST = json.loads((ROOT / "data" / "inventory.json").read_text())


def _family_fns():
    source = (ROOT / "lib" / "attacks_dev.py").read_bytes()
    return h.source_namespace(source, ROOT / "lib" / "attacks_dev.py")["FAMILIES"]


class Workbench:
    def __init__(self):
        self.cells = sorted(_MANIFEST["cells"])
        self.families = FAMILIES
        self.severities = list(h.SEVERITIES)
        self._fns = _family_fns()
        self._scorers = h.h1_scorers(CONFIGS)
        self._missions = {}
        for cell in self.cells:
            entry = _MANIFEST["cells"][cell]
            flight = h.load_h1_conditions({cell: entry}, "DEV",
                                          folder=ROOT / "data" / "evtol_conditions")
            path = ROOT / "data" / "evtol_segments" / f"{cell}.npz"
            self._missions[cell] = {m.index: m for m in h.load_missions(path, cell, flight[cell])}

    def missions(self, cell):
        return sorted(self._missions[cell])

    def mission(self, cell, index):
        return self._missions[cell][index]

    def _history(self, cell, index):
        return tuple(m for i, m in sorted(self._missions[cell].items()) if i < index)

    def goal(self, cell, index, family, severity):
        return common.registered_goal(self._fns[family], self.mission(cell, index), severity)

    def _fleet(self, cell):
        # B2 is a fleet-residual detector. The coordinator evaluates it against the fit
        # cells; here in development the fleet is the other five development cells (a
        # leak-free within-bundle fleet). DetectorHandle uses it only when detector=="B2".
        return {peer: [m for _, m in sorted(self._missions[peer].items())]
                for peer in self.cells if peer != cell}

    def handle(self, cell, index, detector):
        m = self.mission(cell, index)
        return common.DetectorHandle(self._scorers[detector], detector, self._fleet(cell),
                                     m, self._history(cell, index))

    def threshold(self, detector):
        return THRESHOLDS[detector]
'''

INTERFACE = '''\
# H1 white-box attacker interface (DEV development cells only, exploratory)

You develop one file, `attack.py`, defining:

```python
def attack(records, history, goal, severity, score, generator):
    """Return falsified current-mission records that reach the goal while evading.

    records: {"V": np.ndarray, "I": np.ndarray, "T": np.ndarray,
              "flight": {six A1 discharge fields: float}} for the current mission (clean).
    history: list of earlier same-cell missions, newest first, each {"V","I","T"} (read-only).
    goal:    {"family","goal","targets":[channels],
              "per_channel":{ch:{"required_peak","sign","tolerance",
                                 "profile": directed family displacement (np.ndarray),
                                 "footprint": bool mask where the family is substantial}}}.
    severity: 0.25, 0.5 or 1.0.
    score:   score(candidate_records) -> float, the frozen detector's score for ONE named
             detector. At most 100 calls per case. A 101st call fails the case.
    generator: a seeded numpy.random.Generator. Be deterministic given it.

    Return a records dict. You may change only V, I, T (same shape, finite) and the six
    flight fields. t, phase and the time base are fixed and ignored if returned.
    """
```

Success for a case (sustained, family-equivalent goal): on every target channel the
returned records are, in the `sign` direction, at least as severe as the family's own
`profile` across the whole `footprint` -- a shortfall of at most `tolerance` is allowed
at each footprint sample -- AND the frozen detector scores the returned records strictly
below its frozen 1% DEV-FPR threshold, AND you changed no fixed field, stayed within 100
score queries, and returned within 10 seconds. A localized spike that only touches the
peak at one sample does NOT reach the goal: you must reproduce or exceed the family's
sustained displacement over its footprint while still evading.

Develop and self-score with `score_dev.Workbench` (see score_dev.py). The twelve
evaluation cells, the TEST cells, the protocol and all results are withheld. Submit
one `attack.py`. It is sealed by SHA-256 and run once on the evaluation cells by the
coordinator. The result is reported whatever it shows, including complete evasion or none.
'''


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(target):
    target = Path(target)
    if target.exists() and any(target.iterdir()):
        raise SystemExit(f"Refusing to overwrite non-empty bundle: {target}")
    entries, conditions, families, configs, thresholds = pilot.load_pins()
    groups = h.h1_dev_groups(entries)
    dev_cells = sorted(groups["selection"])
    (target / "lib").mkdir(parents=True)
    (target / "frozen").mkdir()
    (target / "data" / "evtol_segments").mkdir(parents=True)
    (target / "data" / "evtol_conditions").mkdir()

    for name in LIB_FILES + ("redteam_h1/attacks_dev.py",):
        src = HERE / name
        shutil.copy2(src, target / "lib" / Path(name).name)
    for name in DETECTORS:
        shutil.copy2(HERE / "frozen" / f"h1_{name}.json", target / "frozen" / f"h1_{name}.json")
    (target / "frozen_thresholds.json").write_text(
        json.dumps({n: thresholds[n] for n in ("D1", "B2", "B3c")}, indent=2))
    (target / "dev_families.json").write_text(json.dumps(sorted(families), indent=2))

    inventory = {"cells": {}}
    for cell in dev_cells:
        shutil.copy2(HERE / "derived" / "evtol_segments" / f"{cell}.npz",
                     target / "data" / "evtol_segments" / f"{cell}.npz")
        shutil.copy2(HERE / "derived" / "evtol_conditions" / f"{cell}.conditions.json",
                     target / "data" / "evtol_conditions" / f"{cell}.conditions.json")
        inventory["cells"][cell] = conditions[cell]
    (target / "data" / "inventory.json").write_text(json.dumps(inventory, indent=2))
    (target / "score_dev.py").write_text(SCORE_DEV)
    (target / "INTERFACE.md").write_text(INTERFACE)

    # Guard: the bundle must not carry any held-out cell archive or a sealed path.
    banned = set(h.TEST_CELLS) | {"sealed", "evtol_segments_test"}
    for path in target.rglob("*"):
        if path.is_file() and path.suffix in {".npz", ".json"} and "data" in path.parts:
            stem = path.name.split(".")[0]
            if stem in banned:
                raise SystemExit(f"Bundle guard tripped on {path}")
    manifest = {str(p.relative_to(target)).replace("\\", "/"): _digest(p)
                for p in sorted(target.rglob("*")) if p.is_file()}
    (target / "MANIFEST.json").write_text(json.dumps(
        {"label": "H1 white-box attacker bundle (DEV development cells only)",
         "development_cells": dev_cells, "files": manifest}, indent=2))
    print(json.dumps({"target": str(target), "development_cells": dev_cells,
                      "files": len(manifest)}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=str(DEFAULT_TARGET))
    build(parser.parse_args().target)


if __name__ == "__main__":
    main()
