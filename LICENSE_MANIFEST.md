# Licence manifest for the reproducibility archive

Authoritative source: the repository licence audit `paper/dt/refs_licence_audit.md` (Section B,
read from each repository API / in-archive README on 2026-12-03). Licence facts below are copied
from there; the URLs are the licence-statement pages.

## 1. This archive's own content

| Component | Licence | Notes |
|---|---|---|
| Code (`code/`, `recipes/`, harnesses, simulator, evaluator, `numbers.py`) | **MIT** ⟨AUTHOR: confirm⟩ | ShareAlike terms bind adapted *data*, not separately licensed code. MIT keeps the code reusable. |
| Frozen configs, manifests, protocols, ledgers, result JSONs, hash lists, briefs | **CC BY 4.0** ⟨AUTHOR: confirm⟩ | The paper's own records. CC BY 4.0 matches the IEEE Access article licence. |
| Derived station-calibration inputs that mix BY-SA + BY-NC-SA sources | **Not distributed** | Rebuild via `recipes/`; see §3. |

Add a top-level `LICENSE` (MIT) for the code and a `LICENSE-DATA` (CC BY 4.0) for the records,
and state both in the Zenodo record description.

## 2. Source datasets (fetch from the original DOI; not redistributed here)

The CPD studies have two tiers of source data. **Tier A** is what the harnesses read directly; it is
all CC BY 4.0. **Tier B** is the *inherited station calibration* carried over from the companion
simulation-model pipeline, and it is the only place the ShareAlike / NonCommercial licences enter.

### 2A. Direct inputs (confirmed from `analysis/cpd/data_cards.md` + `p1_audit.py`/`p1b_prepare.py`)

| Dataset | Identifier | Local path | Licence | Used by |
|---|---|---|---|---|
| CMU eVTOL Battery Dataset (22 Sony-Murata VTC-6 cells) | figshare `10.1184/R1/14226830.v3` | `C:/BMS/external/cmu_evtol` | CC BY 4.0 | H1 (per-pack rest consistency) |
| ROAD CAN intrusion dataset | Zenodo `10.5281/zenodo.10462796` | `C:/BMS/external/road/road.zip` | CC BY 4.0 | H2 (CAN cross-signal) |
| Selim stealthy-FDI noise | Mendeley `10.17632/f7xyzyrc58.2` | `C:/BMS/external/selim` ⟨AUTHOR: confirm path⟩ | CC BY 4.0 | station FDI offsets / D-stage |

All three permit redistribution of raw files and derived inputs with attribution; this archive still
ships them as recipes (§3) only to keep the deposit small, not out of licence need.

### 2B. Inherited station calibration (the encumbered subset — SA/NC live here only)

The station simulation model reuses the companion pipeline's cell-dataset calibration. Two of those
sources carry copyleft licences:

| Dataset | Identifier | Licence | Constraint |
|---|---|---|---|
| **SB LiMotive 5 Ah** (Kollmeyer & Skells) | Borealis `10.5683/SP3/LFPKAS` (v1.0) | **CC BY-SA 4.0** | Adaptations must be released under CC BY-SA 4.0 (ShareAlike) |
| **Plett ESC toolbox** (6 cells) | `http://mocha-java.uccs.edu/BMS1/CH02/ESCtoolbox.zip` (no DOI) | **CC BY-NC-SA 4.0**, © 2015 G. L. Plett | Non-commercial only, under CC BY-NC-SA 4.0 |

The companion pipeline's other calibration sources (Morrow, Tesla, LG HG2, Samsung 30T, Turnigy,
Uwalaka, Khan, UCCS) are all CC BY 4.0 — see `paper/dt/refs_licence_audit.md` §B for the full map.

⟨AUTHOR⟩ Confirm whether the shipped CPD artifacts contain any value *derived from* the Tier B
calibration. If the station calibration enters only as a frozen constant already published in the
companion work (not as a redistributed SB LiMotive / Plett adaptation), the CPD deposit triggers no
SA/NC obligation and §3's recipe route is a courtesy, not a requirement. If any shipped file is a
direct adaptation of SB LiMotive or Plett, apply §3.

## 3. The ShareAlike / NonCommercial resolution (Tier B only)

- **SB LiMotive = CC BY-SA 4.0** and **Plett ESC toolbox = CC BY-NC-SA 4.0** are not compatible
  with each other. A single derived file adapted from **both** cannot be released under one licence.
- **Recommended (this archive):** do not ship any combined derived calibration file. Ship
  `recipes/` + `hashes/INPUT_HASHES.sha256` so a reader rebuilds them locally from the originals.
  The Zenodo record then redistributes only MIT code and CC BY 4.0 records — no SA/NC obligation
  is triggered.
- **Alternative (if a derived file must ship):** split derived inputs by provenance and ship each
  as a separate file with a per-file `*.LICENSE` note —
  - derived only from CC BY 4.0 sources → CC BY 4.0;
  - derived from SB LiMotive → CC BY-SA 4.0;
  - derived from Plett → CC BY-NC-SA 4.0 (this also makes the whole archive effectively
    non-commercial, which ⟨AUTHOR⟩ must accept);
  - a file adapted from both SB LiMotive **and** Plett → still cannot ship; rebuild via recipe.
- **Model weights:** never redistribute; list tag + digest. Qwen2.5-14B Apache-2.0; nomic-embed-text
  v1.5 Apache-2.0; Meta-Llama-3-8B-Instruct under the Llama 3 Community License; Ollama and
  llama.cpp MIT.

## 4. Per-file notices

Place a short header in each shipped derived data file (if the alternative in §3 is used):

```
# Source: <dataset name>, <DOI/URL>, licensed <CC BY 4.0 | CC BY-SA 4.0 | CC BY-NC-SA 4.0>.
# This file is a derived/adapted input; changes: <one line>. Released under <same/compatible licence>.
```
