# SwapGuard manuscript figures

Run `python -I figs_src/build.py` in `results` with Matplotlib installed.
A full build writes eight vector PDFs with embedded fonts, 300 dpi PNG
previews and the data inventory in `figs/MANIFEST.md`. For a partial
build, append stems such as `fig_h1 fig_h2`. Rebuild the full set after
changing a source or the ledger so the inventory matches every panel.

## Schematics

Figures 1 and 2 describe the station boundary and the controller in
Sections III and IV. The scripts use `_diagram.py` to draw paths, boxes
and labels and check label positions before saving. Both span two columns.

## Results

`fig_data.py` reads `numbers.json` through the Ledger in `_ledger.py`.
Figure 7 also uses its adaptive scenario specification. The build reads
recorded estimates and intervals. It does not run any experiments.
Captions and column widths are set in `access_cpd.tex`.

| Figure | Stem | Width | Reading the plot |
| --- | --- | --- | --- |
| 3 | fig_h1 | Two columns | Family detection rates and D1 minus each baseline |
| 4 | fig_h2 | One column | Timing and fusion share the same detection time or miss |
| 5 | fig_h3_primary | Two columns | Rule minus base on held-out shifts |
| 6 | fig_h3_components | Two columns | Each ablation minus the full rule |
| 7 | fig_h3_adaptive | One column | Rule minus base on the separate adaptive scenarios |
| 8 | fig_h3_cost | One column | Each policy minus base on no-attack shifts with faults |

The safety panels count attack-induced unsafe dispatches per run.
The adaptive failure rule uses observed rates. The nominal cost limits
use a separate set of shifts from the exploratory cost plot.
