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

**Finding (traced in code, 2026-12-16).** The H3 station harness `analysis/cpd/h3_harness.py` imports
the companion simulation model `e2e3_replay` (`analysis/e2e3_replay.py` + `analysis/dt_sim.py`), which
`read`s a frozen `CALIBRATION` artifact — this is the Tier B inherited calibration fit from the cell
datasets, SB LiMotive and Plett among them. **That simulator and its calibration are NOT in this
deposit** (the bundle ships `analysis/cpd/` and `paper/cpd/` only). Consequences:

- **The shipped CPD artifacts do not redistribute any SB LiMotive / Plett adaptation.** The deposited
  detector, harness, frozen configs, committed shift replays, primary decisions, aggregate/stratified
  results, and hashes are MIT (code) / CC BY 4.0 (records) and are self-contained for **verifying** the
  reported H3 endpoints (a reader reads the committed result JSONs; no re-simulation needed). No SA/NC
  obligation is triggered by what is shipped.
- **Re-running the H3 station simulation** additionally requires the companion simulator and its
  inherited calibration, which is regenerated from the separately-licensed sources (CC BY 4.0 plus the
  two ShareAlike sources) via the companion pipeline. The deposit does not redistribute it; §3 applies
  to anyone reconstructing it.

**Do not vendor the simulator into this deposit.** Its import closure is **78 companion modules
(~1 MB)** spanning the separate companion study (ablation, fleet, RAG, ledger, and detector-variant
code unrelated to H3), traced 2026-12-16. Re-simulation should therefore **reference** the companion
simulation-model pipeline as a separate artifact, not copy it here; the CPD deposit stays scoped to the
CPD-specific detector, harness, configs, and committed results. ⟨AUTHOR⟩ If you want full re-simulation
to be self-contained, archive the companion simulation model as its own deposit (same authors, MIT
code + recipe-rebuilt calibration) and cite its DOI here; otherwise the reference above is sufficient
for the paper's claims, since the shipped artifacts already let a reader verify every reported H3
endpoint. For the no-DOI Plett toolbox, prefer depositing the exact files used to a non-commercial
Zenodo record and citing that DOI (see the §3 bullet below).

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
- **Plett ESC toolbox has no DOI (link-rot risk).** Pin it so the central experiment stays
  reconstructable. Verified facts (from `paper/dt/refs_licence_audit.md`): URL
  `http://mocha-java.uccs.edu/BMS1/CH02/ESCtoolbox.zip`, size `1,189,898,118` bytes, Last-Modified
  `2023-07-24`, Web Archive fallback
  `http://web.archive.org/web/20230103094538/http://mocha-java.uccs.edu/BMS1/CH02/ESCtoolbox.zip`.
  SHA-256 `104fc98dcad5edfcf25f0faa64e46e6ef64c1ae798d0378fe974ebd50a1a85c6` (full archive, downloaded
  and verified 2026-12-16; the size and Last-Modified `Mon, 24 Jul 2023 15:03:30 GMT` match the audit,
  so this pins the exact current server file). ⟨AUTHOR⟩ Optionally deposit the used files to a
  non-commercial Zenodo record under CC BY-NC-SA 4.0 and cite that DOI for a persistent identifier.
- **Model weights:** never redistribute; list tag + digest. Qwen2.5-14B Apache-2.0; nomic-embed-text
  v1.5 Apache-2.0; Meta-Llama-3-8B-Instruct under the Llama 3 Community License; Ollama and
  llama.cpp MIT.

## 4. Per-file notices

Place a short header in each shipped derived data file (if the alternative in §3 is used):

```
# Source: <dataset name>, <DOI/URL>, licensed <CC BY 4.0 | CC BY-SA 4.0 | CC BY-NC-SA 4.0>.
# This file is a derived/adapted input; changes: <one line>. Released under <same/compatible licence>.
```
