# Licence manifest for the reproducibility archive

Authoritative source: the repository licence audit `paper/dt/refs_licence_audit.md` (Section B,
read from each repository API / in-archive README on 2026-12-03). Licence facts below are copied
from there; the URLs are the licence-statement pages.

## 1. This archive's own content

| Component | Licence | Notes |
|---|---|---|
| Code (`code/`, `recipes/`, harnesses, evaluator, plotting scripts, `numbers.py`) | **MIT** | ShareAlike terms bind adapted *data*, not separately licensed code. MIT keeps the code reusable. |
| Frozen configs, manifests, protocols, ledgers, result JSONs, hash lists, briefs | **CC BY 4.0** | The paper's own records. See LICENSE-DATA. |
| Derived station-calibration inputs that mix BY-SA + BY-NC-SA sources | **Not distributed** | See §3 for the sources and exclusions. |

See [LICENSE](LICENSE) for the code and [LICENSE-DATA](LICENSE-DATA) for the records.

## 2. Source datasets (fetch from the original DOI; not redistributed here)

The CPD studies have two tiers of source data. **Tier A** is what the harnesses read directly; it is
all CC BY 4.0. **Tier B** is the *inherited station calibration* carried over from the companion
simulation-model pipeline, and it is the only place the ShareAlike / NonCommercial licences enter.

### 2A. Direct inputs (confirmed from `analysis/cpd/data_cards.md` + `p1_audit.py`/`p1b_prepare.py`)

| Dataset | Identifier | Local path | Licence | Used by |
|---|---|---|---|---|
| CMU eVTOL Battery Dataset (22 Sony-Murata VTC-6 cells) | figshare `10.1184/R1/14226830.v3` | `C:/BMS/external/cmu_evtol` | CC BY 4.0 | H1 (per-pack rest consistency) |
| ROAD CAN intrusion dataset | Zenodo `10.5281/zenodo.10462796` | `C:/BMS/external/road/road.zip` | CC BY 4.0 | H2 (CAN cross-signal) |
| Selim stealthy-FDI noise | Mendeley `10.17632/f7xyzyrc58.2` | `C:/BMS/external/selim` | CC BY 4.0 | H1 external offsets |

The [source guide](recipes/README.md) links each dataset to the recorded checksums.

### 2B. Inherited station calibration (the encumbered subset — SA/NC live here only)

The station simulation model reuses the companion pipeline's cell-dataset calibration. Two of those
sources carry copyleft licences:

| Dataset | Identifier | Licence | Constraint |
|---|---|---|---|
| **SB LiMotive 5 Ah** (Kollmeyer & Skells) | Borealis `10.5683/SP3/LFPKAS` (v1.0) | **CC BY-SA 4.0** | Adaptations must be released under CC BY-SA 4.0 (ShareAlike) |
| **Plett ESC toolbox** (6 cells) | `http://mocha-java.uccs.edu/BMS1/CH02/ESCtoolbox.zip` (no DOI) | **CC BY-NC-SA 4.0**, © 2015 G. L. Plett | Non-commercial only, under CC BY-NC-SA 4.0 |

The companion pipeline's other calibration sources (Morrow, Tesla, LG HG2, Samsung 30T, Turnigy,
Uwalaka, Khan, UCCS) are all CC BY 4.0 — see `paper/dt/refs_licence_audit.md` §B for the full map.

The H3 study used a separate simulation model and a calibration derived from the
companion study. This archive contains the station study code and aggregate results.
It excludes the companion simulation modules and the combined calibration files.
The [H3 inventory](results/out/h3_input_inventory_attempt_1.json) identifies the
inputs used in the recorded study.

## 3. Exclusions and source verification

The companion study used the two calibration sources above under different
ShareAlike terms. No combined calibration inputs or model weights are distributed here.
The [recorded checksums](hashes/INPUT_HASHES.sha256) support provenance checks.
Reproducing the original calibration requires the separate companion workflow.

- **Plett ESC toolbox.** Recorded source details (from `paper/dt/refs_licence_audit.md`): URL
  `http://mocha-java.uccs.edu/BMS1/CH02/ESCtoolbox.zip`, size `1,189,898,118` bytes, Last-Modified
  `2023-07-24`, Web Archive fallback
  `http://web.archive.org/web/20230103094538/http://mocha-java.uccs.edu/BMS1/CH02/ESCtoolbox.zip`.
  SHA-256 `104fc98dcad5edfcf25f0faa64e46e6ef64c1ae798d0378fe974ebd50a1a85c6` (full archive, downloaded
  and verified 2026-12-16; the size and Last-Modified `Mon, 24 Jul 2023 15:03:30 GMT` match the audit,
  so this pins the exact current server file).
