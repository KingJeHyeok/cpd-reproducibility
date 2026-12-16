# Recipes — re-fetch sources and rebuild derived inputs

These wrap the repository's existing, frozen preparation scripts. Nothing here re-derives results;
it only reconstructs the **inputs** a reader needs, then proves they match the paper's.

## 1. Fetch the source datasets

Download each from its DOI into the layout `p1_audit.py` / `p1b_prepare.py` expect:

| Dataset | DOI | Extract to |
|---|---|---|
| CMU eVTOL Battery Dataset (v3) | `10.1184/R1/14226830.v3` | `C:/BMS/external/cmu_evtol/` (44 files: 22 life-test CSV, 21 impedance CSV, README) |
| ROAD CAN intrusion dataset | `10.5281/zenodo.10462796` | `C:/BMS/external/road/road.zip` (kept zipped; `road.zip` sha256 `0e4fe6ed…aea5f6`) |
| Selim stealthy-FDI noise (v2) | `10.17632/f7xyzyrc58.2` | `C:/BMS/external/selim/` ⟨AUTHOR: confirm path and whether the station calibration consumes it⟩ |

On a machine other than the author's, change the `C:/BMS/external/...` roots at the top of
`analysis/cpd/p1_audit.py` and `p1b_prepare.py` (constants `EXTERNAL`, `EVTOL`, `ROAD`) to wherever
you extracted them. Do not rename the files inside — the manifests key on publisher checksums.

## 2. Verify source integrity

```bash
python -I analysis/cpd/p1_audit.py        # writes analysis/cpd/out/p1_audit.json
```
This checks every source file against its publisher MD5/SHA-256 (eVTOL 44/44, ROAD 213 ZIP paths,
Selim 4 payloads) and builds the inventory + mission index. It does **not** need the held-out TEST
material; for TEST cells it records metadata only.

## 3. Rebuild the derived study inputs

```bash
python -I analysis/cpd/p1b_prepare.py     # writes analysis/cpd/derived/ and out/p1b_manifest.json
```
`p1b_manifest.json` records `p1_audit_sha256` and the eVTOL/ROAD derived-input hashes. The H3 station
inputs are inventoried in `analysis/cpd/out/h3_input_inventory_attempt_1.json`
(`fixtures` / `label` / `shifts`).

> The derived `*_test/` partitions are single-use held-out material. A public reader rebuilds only the
> DEV partitions; the TEST endpoints are already committed in `results/`.

## 4. Build one input-hash manifest

```bash
python -I paper/cpd/deposit/recipes/make_input_hashes.py > hashes/INPUT_HASHES.sha256
```
Aggregates `p1_audit.json`, `p1b_manifest.json`, `h3_input_inventory_attempt_1.json`, and the frozen
`*.sha256` files into one list. A reader regenerates it after steps 2–3 and diffs against the shipped
copy; any difference means the fetched source or the rebuild drifted.

## 5. Assemble the public bundle

```bash
python -I paper/cpd/deposit/recipes/build_bundle.py --out ../cpd-archive
```
Copies the git-tracked CPD artifacts into the archive layout (`code/ configs/ protocols/ ledgers/
results/ hashes/ briefs/ recipes/`), excluding sealed, `_test`, `derived`, `external`, and PDF paths.
Review `--out`'s `MANIFEST.txt`, drop the `.zenodo.json`/`LICENSE`/`LICENSE-DATA` in, then push that
directory to the public archive repo and cut the release (see `../DEPOSIT_METHOD.md`).
