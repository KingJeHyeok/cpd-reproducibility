# SwapGuard

Reproducibility archive for *SwapGuard: Closed-Loop Defense Against False Telemetry in UAV Battery Swap Stations*

Je Hyeok Ahn, Jun-Hye Baek, Heui-Kyeong Yang, Dong-Seong Kim, and Jae-Min Lee
Kumoh National Institute of Technology

[Latest Zenodo record](https://doi.org/10.5281/zenodo.25270934) · [Release history](DEPOSIT_METHOD.md) · [Data sources](recipes/README.md)

## Rebuild the reported numbers

Extract the archive and run the following commands in the directory containing this README.
These steps use the Python standard library and the archived results. They work offline, including in a ZIP extraction without Git history. We tested Python 3.11.

```sh
python -I results/numbers.py
python -I recipes/check_outputs.py
```

The first command replaces `results/numbers.json`, `results/numbers.md` and `results/numbers.tex` with 7,715 entries derived from the recorded study outputs. The second checks their SHA-256 digests and compares 18,192 inventory entries with the archived list. The inventory contains recorded checksums. It does not establish that a separate copy of a source dataset is identical.

## Rebuild the eight figures

Install Matplotlib in the same Python environment. For an exact file comparison, use the pinned rendering version and run the following from the archive root.

```sh
python -m pip install matplotlib==3.10.8
python -I results/figs_src/build.py
python -I recipes/check_outputs.py --figures
```

The build writes eight vector PDFs, eight PNG previews and `results/figs/MANIFEST.md`. The manifest maps Figures 3–8 to the ledger keys used by each plot. Figures 1 and 2 are schematics. The optional byte comparison covers all 16 graphic files and the three numerical outputs. The reference graphics were rendered on Windows with Python 3.11.9 and Matplotlib 3.10.8. Fonts and rendering libraries on other platforms can change file hashes. The numerical check works independently.

## What the archive supports

| Study | Evidence | Primary results |
| --- | --- | --- |
| H1 | Laboratory cell trajectories | [Detection](results/out/h1_test_primary.json) |
| H2 | Vehicle network recordings | [Timely detections](results/out/h2_test_primary.json) |
| H3 | Simulated station shifts | [Dispatch decisions](results/out/h3_test_primary.json) |

The commands reconstruct the paper's numerical entries and plots from **recorded results**. They do not rerun held-out experiments, regenerate individual station shifts or repeat model inference. A fresh H3 simulation also requires the companion simulator and its calibration. Those materials, raw source data, model weights and the three large development diagnostics listed in [LARGE_FILES.sha256](LARGE_FILES.sha256) are outside this release.

The study source files preserve their original paths in citations and logs. [MANIFEST.txt](MANIFEST.txt) maps those paths to archive locations. See [input provenance](recipes/README.md) for the snapshot mapping, external datasets and limits of verification.

## Citation and licensing

For an exact citation, use the version DOI displayed by Zenodo for v1.0.4. The [all-versions DOI](https://doi.org/10.5281/zenodo.25270934) resolves to the latest release. Earlier releases used the study's working title.

The [MIT License](LICENSE) covers code and [CC BY 4.0](LICENSE-DATA) covers the authors' non-code records. External datasets retain their own terms. See the [licence manifest](LICENSE_MANIFEST.md).
