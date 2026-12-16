# Reproducibility archive — Closed-loop cyber-physical defence for UAV battery-swap stations

This archive accompanies the IEEE Access paper *"Closed-Loop Cyber-Physical Defense With
Per-Pack Physical Consistency and Response Verification for Remotely Operated UAV Battery Swap
Stations"* (Ahn, Baek, Yang, Lee, Kumoh National Institute of Technology).

It lets an independent reader re-run the three pre-registered studies (H1, H2, H3) and rebuild
every number in the manuscript and supplement from committed inputs.

> ⟨AUTHOR⟩ Fill the archive DOI once minted (see `DEPOSIT_METHOD.md`) and paste it into the
> manuscript's `\pending{archive DOI}` box and into `zenodo.json`.

## 1. What is in this archive

| Path | Contents | Redistributable here? |
|---|---|---|
| `code/` | Detector (D1–D6) and station-defence sources, the H1/H2/H3 harnesses, the simulator, the evaluator, and the retrieval/preparation scripts | Yes — MIT (see `LICENSE_MANIFEST.md`) |
| `configs/` | Frozen configuration JSONs and manifests (`h1_d1.json`, `h3_full_rule.json`, `h3_freeze.json`, split manifests, …) | Yes |
| `protocols/` | Pre-registration protocols and the deviation/amendment records | Yes |
| `ledgers/` | Single-use TEST ledgers (`test_ledger.jsonl`), run logs | Yes |
| `results/` | Primary decisions, aggregate and stratified result JSONs, the numbers ledger (`numbers.py`, `numbers.tex/json/md`) | Yes |
| `hashes/` | `INPUT_HASHES.sha256` — SHA-256 of every input file, including the ones **not** shipped here | Yes |
| `briefs/` | DEV-only red-team / blind red-team / white-box attacker briefs (sealed TEST briefs are listed by hash only) | Yes |
| `recipes/` | Scripts + instructions to **re-fetch source datasets from their original DOIs and rebuild the derived station-calibration inputs** that are not shipped (see §3) | Yes |

**Not shipped** (fetch/rebuild via `recipes/`, verify against `hashes/INPUT_HASHES.sha256`):
- the raw source battery datasets (download from the DOIs in `LICENSE_MANIFEST.md`);
- the derived station-calibration inputs that combine ShareAlike and NonCommercial-ShareAlike
  sources, which **cannot** be redistributed together under one licence (see §3);
- model weights (identified by tag + digest only; pull from the model host).

## 2. How to reproduce

Environment (pinned):
- H1/H2: KiCad-bundled Python 3.11.5, NumPy 2.4.2.
- H3: KiCad-bundled Python 3.11.5, NumPy 2.3.5, SciPy 1.16.3, scikit-learn 1.7.2, joblib 1.5.2.
- Local LLM arm (optional, for the LLM comparator): Ollama 0.32.14 serving `qwen2.5:14b`.
- Document build: Tectonic (xetex driver, inline bibliography).

Steps:
1. `python recipes/fetch_sources.py` — downloads each source dataset from its DOI and verifies
   it against `hashes/INPUT_HASHES.sha256`. ⟨AUTHOR⟩ confirm this script lists every source.
2. `python recipes/build_derived_inputs.py` — rebuilds the derived station-calibration inputs from
   the fetched sources; stops if any rebuilt file's SHA-256 does not match the manifest.
3. Run each study's harness (see `code/README.md`) with the pinned interpreter in isolated mode
   (`python -I ...`). TEST harnesses are single-use and gated by the frozen pins.
4. `python -I results/numbers.py` from the archive root regenerates `numbers.tex/json/md`; every
   manuscript macro expands from it.
5. Build the PDFs with Tectonic (`DEPOSIT_METHOD.md` §5 gives the exact commands).

A reader who only wants to **verify the reported numbers** can skip the re-runs: `results/` already
contains the committed primary/aggregate/stratified JSONs that `numbers.py` reads.

## 3. Source data and the licence situation

The three datasets the studies read directly are all **CC BY 4.0**:

- **CMU eVTOL Battery Dataset** — figshare `10.1184/R1/14226830.v3` (H1);
- **ROAD CAN intrusion dataset** — Zenodo `10.5281/zenodo.10462796` (H2);
- **Selim stealthy-FDI noise** — Mendeley `10.17632/f7xyzyrc58.2` (station FDI offsets).

The only licence complication is in the **inherited station calibration** carried over from the
companion simulation-model pipeline, which additionally draws on **SB LiMotive 5 Ah** (Borealis
`10.5683/SP3/LFPKAS`, **CC BY-SA 4.0**) and the **Plett ESC toolbox** (`ESCtoolbox.zip`,
**CC BY-NC-SA 4.0**). ShareAlike and NonCommercial-ShareAlike are mutually incompatible, so a single
file adapted from both cannot be released under one licence.

This archive therefore ships `recipes/` to re-fetch every source from its DOI and rebuild the derived
inputs locally, plus `hashes/INPUT_HASHES.sha256` to prove the rebuild is bit-identical to what the
paper used — so the Zenodo record redistributes only MIT code and CC BY 4.0 records and triggers no
SA/NC obligation. See `LICENSE_MANIFEST.md` §2–§3 for the full map and the per-file alternative.

## 4. Citation

⟨AUTHOR⟩ Once the DOI is minted:

> J. H. Ahn, J.-H. Baek, H.-K. Yang, and J.-M. Lee, "Reproducibility archive for *Closed-Loop
> Cyber-Physical Defense … for Remotely Operated UAV Battery Swap Stations*," ⟨archive⟩, 2026,
> doi: ⟨DOI⟩.

Cite the source datasets as listed in `LICENSE_MANIFEST.md`; several require attribution.
