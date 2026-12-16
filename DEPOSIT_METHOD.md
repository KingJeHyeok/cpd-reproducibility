# How to deposit the reproducibility archive and mint the DOI

This is the author checklist to close reviewer blocker R19. A public git repository is **not** an
archive: reviewers need a public, immutable, DOI-bearing snapshot. Follow one of the two routes
below. Everything marked ⟨AUTHOR⟩ needs a human decision or credential.

## 0. Prerequisites (one-time decisions)

1. **Licensing** — read `LICENSE_MANIFEST.md`. Decide the code licence (recommended MIT) and the
   records licence (recommended CC BY 4.0). Accept the resolution in §3 there: do **not** ship the
   combined BY-SA + BY-NC-SA derived calibration files; ship rebuild recipes + hashes instead.
2. **Source set** — confirm the exact source datasets the CPD station calibration consumes and
   prune/extend the manifest table accordingly.
3. **Authorship/consent** — confirm all four authors approve the deposit and have ORCIDs for
   `zenodo.json`.

## 1. Assemble the bundle

From a clean checkout at the paper's frozen commit:

1. Create the `code/ configs/ protocols/ ledgers/ results/ hashes/ briefs/ recipes/` layout of
   `README_DEPOSIT.md` §1. Copy in the sources, frozen JSONs, protocols, ledgers, result JSONs,
   `numbers.py`/`numbers.tex`, and the DEV-only briefs.
2. **Exclude**: raw source datasets, the combined derived calibration inputs, and model weights.
3. Write `recipes/fetch_sources.py` (download each source from its DOI) and
   `recipes/build_derived_inputs.py` (rebuild the derived inputs). ⟨AUTHOR⟩ These likely already
   exist as internal preparation scripts — move/clean them in, and make them fail loudly on a hash
   mismatch.
4. Generate the hash manifest over **every input the paper used**, including the not-shipped ones:
   ```bash
   # run from the bundle root; lists path + sha256 for each input
   python -I recipes/make_input_hashes.py > hashes/INPUT_HASHES.sha256
   ```
   ⟨AUTHOR⟩ If no such script exists, a plain `sha256sum` over the input tree works; keep the paths
   relative so a reader can verify after rebuilding.
5. Add top-level `LICENSE` (MIT) and `LICENSE-DATA` (CC BY 4.0), `README_DEPOSIT.md`,
   `LICENSE_MANIFEST.md`, and `zenodo.json`.

## 2. Route A — Zenodo via a GitHub release (recommended; keeps git + gets a DOI)

1. Push the bundle to a **public** GitHub repository (a dedicated archive repo is fine; it need not
   be the private working repo).
2. On Zenodo (log in with GitHub), enable archiving for that repository.
3. **Reserve the DOI first** so it can go into the paper before publication: on Zenodo create the
   upload, open *Reserve DOI*, and copy the reserved concept/version DOI. (Zenodo issues a concept
   DOI for "all versions" and a version DOI for each release; cite the concept DOI in the paper.)
4. Put `zenodo.json` at the repo root so the metadata auto-populates, then cut a GitHub release
   (tag e.g. `v1.0.0`). Zenodo captures that tagged snapshot and activates the DOI.
5. Verify the Zenodo record: licence = MIT (+ note the data licences), access = open, related
   identifiers include the paper and the source dataset DOIs.

## 2'. Route B — IEEE DataPort (the IEEE-preferred portal)

1. Create a **Standard Open Access** dataset on IEEE DataPort (⟨AUTHOR⟩ note any fee/eligibility via
   the author's IEEE membership).
2. Upload the same bundle (a single `.zip` is accepted). Fill title, abstract, authors, keywords,
   and the licence statement from `LICENSE_MANIFEST.md`.
3. IEEE DataPort mints a DOI on publication. Link the dataset to the article.

Either route is acceptable to IEEE Access; Route A is simplest if the code already lives on GitHub.

## 3. Wire the DOI into the paper

1. In `paper/cpd/access_cpd.tex`, replace the `\pending{archive DOI}` box in the Data and Code
   Availability section with the real DOI, e.g.
   `The archive is available at \artifact{https://doi.org/⟨DOI⟩}.`
2. Replace the licence sentence there with the concrete statement from `LICENSE_MANIFEST.md` §2–§3
   (which sources under which licence; derived inputs rebuilt via recipes).
3. Set the self DOI and the paper DOI in `zenodo.json` `related_identifiers`.
4. Rebuild the ledger and PDFs (§5) and re-run a mock review to confirm the R19 blocker is cleared.

## 4. Also pending alongside R19 (author actions)

- Fill `\pending{Funding statement, conflict-of-interest disclosure, and author approval}` in the
  Acknowledgment.
- Add author photos/bios if the IEEE Access template requires them.

## 5. Verify and build

```bash
# from paper/cpd, with Tectonic on PATH (C:/tools/tectonic/tectonic.exe)
python -I numbers.py                     # regenerate numbers.tex/json/md from committed blobs
tectonic -X compile supplement.tex  -Z search-path=../dt/submission -Z search-path=figs
tectonic -X compile access_cpd.tex  -Z search-path=../dt/submission -Z search-path=figs
```
Then, as a final reproducibility check, clone the public archive fresh, run
`recipes/fetch_sources.py` and `recipes/build_derived_inputs.py`, confirm all SHA-256 match
`hashes/INPUT_HASHES.sha256`, and re-run at least one study end to end.

## Notes
- The reserved-DOI step (Route A §3) is what lets the DOI appear in the submitted PDF; do it before
  the camera-ready.
- Keep the git history private if desired — only the archived snapshot needs to be public.
- Do not place any private contact address in the deposit; use the institutional emails already in
  the paper.
