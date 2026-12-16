"""Assemble the public reproducibility bundle from git-tracked CPD artifacts.

Run from the repository root with the isolated interpreter:

    python -I paper/cpd/deposit/recipes/build_bundle.py --out ../cpd-archive

It copies only files git already tracks (so nothing untracked, generated, or local leaks in), sorts
them into the archive layout, and writes MANIFEST.txt mapping every destination back to its source.
It copies NO raw data, NO derived inputs, NO sealed/TEST material, and NO PDFs — those are rebuilt
from recipes/ or regenerated. Review MANIFEST.txt before pushing the bundle anywhere.

⟨AUTHOR⟩ The CATEGORIES patterns below encode one reasonable mapping. Adjust them to taste, then
re-run; the script is idempotent (it clears --out first unless you pass --keep).
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]

# A path is dropped if any fragment below appears in it (case-insensitive). This is what keeps
# held-out TEST material, sealed red-team briefs, raw/derived data, and PDFs out of the public bundle.
EXCLUDE = (
    "sealed/", "/derived/", "_test/", "rehearsal", "holdout", "external",
    "/.",            # dotfiles under out/ (e.g. out/.h3_round4_full.json)
)
EXCLUDE_SUFFIX = (".pdf",)

# GitHub rejects any file over 100 MB. Skip files above this and list them in LARGE_FILES.sha256
# instead, so the bundle always pushes; such files can be uploaded straight to Zenodo if wanted.
MAX_BYTES = 95 * 1024 * 1024

# (destination subdir, tuple of path fragments). First match wins; order matters.
CATEGORIES = (
    ("recipes",   ("paper/cpd/deposit/recipes/",)),
    ("configs",   ("analysis/cpd/frozen/", "_freeze.json", "h3_panels.json", ".sha256")),
    ("protocols", ("_protocol.md", "deviation", "prefreeze", "data_cards.md", "selim_card.md",
                   "design.md", "freeze_checklist.md", "_interface.md")),
    ("briefs",    ("redteam_h1/", "redteam_h3/", "adaptive_plan.md", "adaptive_findings.md",
                   "adaptive_report.md", "_seal.json", "adaptive_development.md",
                   "defender_dev.md", "defender_round")),
    ("ledgers",   ("ledger", ".log")),
    ("results",   ("analysis/cpd/out/", "paper/cpd/numbers.", "paper/cpd/review_map.md",
                   "paper/cpd/refs_verified.md", "_results.md", "_report.md", "_dev_results.md",
                   "_test_report.md", "_dev_log.md", "_dev.md", "_dev_sweep.md")),
    ("code",      ("analysis/cpd/",)),           # catch-all for the remaining .py sources + tests
)


def tracked_files():
    out = subprocess.run(
        ["git", "ls-files", "analysis/cpd", "paper/cpd/numbers.py", "paper/cpd/numbers.tex",
         "paper/cpd/numbers.json", "paper/cpd/numbers.md", "paper/cpd/review_map.md",
         "paper/cpd/refs_verified.md", "paper/cpd/deposit/recipes"],
        cwd=REPO, capture_output=True, text=True, check=True,
    )
    return [line.strip().replace("\\", "/") for line in out.stdout.splitlines() if line.strip()]


def classify(rel):
    low = rel.lower()
    if any(frag in low for frag in EXCLUDE) or low.endswith(EXCLUDE_SUFFIX):
        return None
    for dest, frags in CATEGORIES:
        if any(frag in low for frag in frags):
            return dest
    return "code"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="target bundle directory")
    ap.add_argument("--keep", action="store_true", help="do not clear --out first")
    args = ap.parse_args()

    out = Path(args.out).resolve()
    if out.exists() and not args.keep:
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    manifest, skipped, copied, oversized = [], 0, 0, []
    import hashlib
    for rel in tracked_files():
        dest_sub = classify(rel)
        if dest_sub is None:
            skipped += 1
            continue
        src = REPO / rel
        if not src.is_file():
            continue
        if src.stat().st_size > MAX_BYTES:
            digest = hashlib.sha256(src.read_bytes()).hexdigest()
            oversized.append((digest, src.stat().st_size, rel))
            skipped += 1
            continue
        # flatten analysis/cpd/... under the category dir, preserving sub-structure below analysis/cpd;
        # recipes land flat (strip the deposit/recipes/ prefix)
        tail = rel.split("analysis/cpd/", 1)[-1].split("paper/cpd/", 1)[-1]
        if dest_sub == "recipes":
            tail = Path(rel).name
        dest = out / dest_sub / tail
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        manifest.append(f"{dest_sub}/{tail}\t<-  {rel}")
        copied += 1

    (out / "MANIFEST.txt").write_text(
        "# destination <- repository source (git-tracked only)\n"
        f"# {copied} files copied, {skipped} excluded (sealed/test/derived/external/pdf)\n"
        "# ⟨AUTHOR⟩ review this mapping, then add LICENSE, LICENSE-DATA, .zenodo.json, and the\n"
        "# deposit/*.md docs at the bundle root before pushing. See ../DEPOSIT_METHOD.md.\n\n"
        + "\n".join(sorted(manifest)) + "\n",
        encoding="utf-8",
    )
    if oversized:
        (out / "LARGE_FILES.sha256").write_text(
            "# Files over 95 MiB, excluded so the bundle pushes to GitHub (<100 MB/file limit).\n"
            "# Upload these directly to the Zenodo record if you want them archived.\n"
            "# <sha256>  <size-bytes>  <repository-source>\n"
            + "".join(f"{h}  {n}  {rel}\n" for h, n, rel in oversized),
            encoding="utf-8",
        )
    print(f"Bundle staged at {out}: {copied} files, {skipped} excluded "
          f"({len(oversized)} oversized -> LARGE_FILES.sha256). See MANIFEST.txt.", file=sys.stderr)
    if not copied:
        sys.exit("Nothing copied — run from the repository root?")


if __name__ == "__main__":
    main()
