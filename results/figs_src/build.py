"""Generate the eight publication PDFs and their 300 dpi previews.

Run python -I figs_src/build.py [stem ...] from results.
A full build also records the ledger keys for Figures 3-8 in figs/MANIFEST.md.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = {"fig_threat_model": "fig_threat_model.py", "fig_loop": "fig_loop.py"}
DATA_STEMS = ["fig_h1", "fig_h2", "fig_h3_primary", "fig_h3_components", "fig_h3_adaptive", "fig_h3_cost"]


def run(args):
    r = subprocess.run([sys.executable, "-I", "-B", *args], cwd=HERE.parent, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "findfont" not in l)
    print(out.strip())
    return r.returncode == 0 and "WARNING" not in out


def main():
    stems = sys.argv[1:] or [*SCRIPTS, *DATA_STEMS]
    unknown = set(stems) - set(SCRIPTS) - set(DATA_STEMS)
    if unknown:
        sys.exit("Unknown figure(s): " + ", ".join(sorted(unknown)))
    (HERE.parent / "figs").mkdir(exist_ok=True)
    ok = True
    for stem in stems:
        if stem in SCRIPTS:
            ok &= run([str(HERE / SCRIPTS[stem])])
    data = [s for s in stems if s in DATA_STEMS]
    if data:
        ok &= run([str(HERE / "fig_data.py"), *data])
    print("all figures built" if ok else "FAILED or layout warnings")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
