"""Figures 3-8. Run python -I figs_src/build.py from results.

Read only the committed aggregate ledger. Axes, rounding and layout are
specific to the final single- or double-column size. The manifest records
the exact ledger keys read while rendering each panel.
"""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


RESULTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RESULTS / "figs_src"))
import _ledger as bf

OUT = RESULTS / "figs"
DATA = json.loads((RESULTS / "numbers.json").read_text(encoding="utf-8"))
MM = 1 / 25.4
BLUE, DARK, TEAL, RED = "#195f94", "#182f45", "#007a70", "#ae461c"
SLATE, PALE = "#526679", "#eef4f8"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8, "text.color": DARK,
    "axes.labelcolor": DARK, "xtick.color": SLATE, "ytick.color": DARK,
    "axes.unicode_minus": True, "pdf.fonttype": 42, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.left": False, "axes.spines.right": False,
    "axes.edgecolor": "#adbdc8", "axes.linewidth": 0.6,
    "xtick.major.size": 2.5, "ytick.major.size": 0, "xtick.labelsize": 7.5,
    "ytick.labelsize": 8, "legend.frameon": False,
})


def canvas(width, height):
    return plt.figure(figsize=(width * MM, height * MM), facecolor="white")


def panel(fig, box, rows, title, limits, ticks, *, summary=False, zero=True):
    ax = fig.add_axes(box, xlim=limits, ylim=(len(rows) - 0.5, -0.5))
    ax.set_xticks(ticks)
    ax.set_yticks(range(len(rows)), rows)
    ax.set_title(title, loc="left", fontsize=8.4, color=DARK, weight="bold", pad=7)
    ax.grid(axis="x", color="#dbe3e9", linewidth=0.55)
    if zero:
        ax.axvline(0, color=SLATE, lw=0.85)
    if summary:
        ax.axhspan(len(rows)-1.5, len(rows)-0.5, color=PALE, lw=0, zorder=-1)
        ax.get_yticklabels()[-1].set_weight("bold")
    return ax


def number(x, digits=2, signed=True):
    text = format(x, ("+" if signed else "") + f".{digits}f")
    return (text.lstrip("+-") if x == 0 else text).replace("-", "\u2212")


def point(ax, i, e, color=BLUE, marker="o", digits=None, heavy=False):
    ax.errorbar(e.mean, i, xerr=[[max(0, e.mean - e.lower)], [max(0, e.upper - e.mean)]],
                color=color, marker=marker, ms=4.5, capsize=2.4, elinewidth=1.15,
                capthick=.9, ls="none", zorder=4)
    if digits is not None:
        ax.text(1.035, i, number(e.mean, digits), color=color, va="center",
                transform=ax.get_yaxis_transform(), fontsize=7.7,
                weight="bold" if heavy else "normal")


def h1(led):
    labels = {
        "bias_voltage_up": "Voltage bias", "coordinated_hide_heating": "Concealed heating",
        "current_gain_scale": "Current gain", "relaxation_curve_imitation": "Relaxation",
        "slow_drift_voltage_rest": "Rest-voltage drift", "stuck_temperature": "Fixed temperature",
        "voltage_sag_injection": "Voltage sag",
    }
    fig = canvas(182, 61)
    a = panel(fig, [.18, .15, .302, .66], list(labels.values()), "(a) TPR by family (%)",
              (-3, 103), [0, 25, 50, 75, 100], zero=False)
    for i, key in enumerate(labels):
        for arm, sym, dy, color in [("d1", "o", -.19, BLUE), ("b2", "s", .19, TEAL)]:
            val = 100 * led.value(f"h1.strata.tpr.{key}.{arm}.1pct.half")
            a.plot(val, i+dy, marker=sym, color=color, ms=4.6, ls="none", label=arm.upper() if not i else None)
    a.legend(loc="lower left", bbox_to_anchor=(-.03, 1.15), ncol=2, handlelength=1,
             handletextpad=.4, borderaxespad=0, columnspacing=1.4)
    b = panel(fig, [.59, .15, .316, .66], ["B2", "B3", "B3c", "B4", "B5"],
              "(b) D1 minus baseline (pp)", (0, 68), [0, 20, 40, 60], zero=False)
    for i, k in enumerate(["b2", "b3", "b3c", "b4", "b5"]):
        e = led.interval(f"h1.decision.comparisons.{k}", "difference", "interval_95", 100)
        point(b, i, e, digits=2)
    bound = 100 * led.value("h1.decision.comparisons.b2.holm_adjusted_lower_95")
    b.axvline(bound, color=TEAL, lw=1, ls="--", label=f"Holm lower bound {number(bound)} pp")
    b.legend(loc="lower left", bbox_to_anchor=(-.03, 1.15), borderaxespad=0, handlelength=1.6)
    return fig


def h2(led):
    captures = {"correlated_signal_attack_3": "Correlated signals",
                "max_engine_coolant_temp_attack": "Coolant temperature",
                "max_speedometer_attack_3": "Speedometer",
                "reverse_light_off_attack_3": "Reverse light off",
                "reverse_light_on_attack_3": "Reverse light on"}
    fig = canvas(88, 59)
    a = panel(fig, [.403, .17, .566, .62], list(captures.values()), "Detection delay (s)",
              (-.04, 1.04), [0, .25, .5, .75, 1], zero=False)
    for i, k in enumerate(captures):
        for kind, suffix, label, sym, dy, color in [
                ("targeted_fabrication", "", "Fabrication", "s", -.16, TEAL),
                ("masquerade", "_masquerade", "Masquerade", "o", .16, BLUE)]:
            path = f"h2.capture.by_capture.{kind}.{k}{suffix}.methods."
            c1, f = [led.value(path + arm + ".alarm_delay_seconds") for arm in ("c1", "f")]
            if c1 != f:
                raise ValueError("The two detectors no longer have the same capture delays.")
            if c1 is None:
                a.text(.24, i+dy, "Miss", color=RED, ha="center", va="center", fontsize=7.4)
            else:
                a.plot(c1, i+dy, marker=sym, color=color, ms=4.5, ls="none")
    fig.legend(handles=[Line2D([], [], color=c, marker=m, ls="none", ms=5, label=label)
                        for c, m, label in [(TEAL, "s", "Fabrication"), (BLUE, "o", "Masquerade")]],
               loc="upper center", ncol=2, bbox_to_anchor=(.52, 1.02), handletextpad=.2, columnspacing=1.1)
    return fig


def primary(led):
    cases = {"consistent_spoof": "Consistent spoofing", "delay_assessments": "Delayed assessment",
             "fc_energy_spoof": "False FC report", "hold_denial_of_service": "Hold-related denial",
             "isolate_and_overcommit": "Pack isolation", "release_quarantine": "Quarantine release",
             "scrub_journal_record": "Journal tampering", "thermal_mask_fabricate": "False thermal evidence"}
    prefixes = [f"h3.held_out_scenarios.{k}.rule_8.minus_null." for k in cases] + ["h3.held_out.rule_8.minus_null."]
    fig = canvas(182, 70)
    for j, (metric, title, scale, lim, ticks, places) in enumerate([
        ("attacker_success", "(a) Attacker success (pp)", 100, (-106, 18), [-100, -75, -50, -25, 0], 2),
        (bf.UNSAFE, "(b) Unsafe dispatches per run", 1, (-1.78, .16), [-1.5, -1, -.5, 0], 3)]):
        ax = panel(fig, [.202 + .405*j, .145, .307, .746],
                   [*cases.values(), "Pooled"] if not j else [""]*9, title, lim, ticks, summary=True)
        for i, path in enumerate(prefixes):
            e = led.interval(path+metric, scale=scale)
            point(ax, i, e, RED if e.mean > 0 else BLUE, "D" if e.mean > 0 else "o", places, i == 8)
    return fig


def components(led):
    fig = canvas(182, 46)
    metrics = [("attacker_success", "Success (pp)", 100, (-4, 25), [0, 10, 20], 2),
               (bf.UNSAFE, "Unsafe / run", 1, (-.03, .245), [0, .1, .2], 3),
               ("verified_recovery", "Recovery (pp)", 100, (-43, 6), [-40, -20, 0], 2),
               ("false_interventions", "False actions / run", 1, (-2, .3), [-2, -1, 0], 2)]
    for j, (metric, title, scale, lim, ticks, places) in enumerate(metrics):
        ax = panel(fig, [.072+.237*j, .209, .14, .625], ["No D1", "No D2", "No D5", "No D6"] if not j else [""]*4,
                   title, lim, ticks)
        for i, arm in enumerate(bf.ABLATIONS):
            point(ax, i, led.interval(f"h3.held_out.{arm}.minus_rule_8.{metric}", scale=scale), digits=places)
    return fig


def adaptive(led):
    cases, overall = bf.adaptive_rows(led)
    fig = canvas(88, 73)
    ax = panel(fig, [.185, .128, .63, .757], [str(k) for k, *_ in cases]+["Pooled"],
               "Attacker success (pp)", (-106, 21), [-100, -75, -50, -25, 0], summary=True)
    for i, (_, _, fail, e) in enumerate(cases):
        point(ax, i, e, RED if fail else BLUE, "D" if fail else "o", 2)
    point(ax, len(cases), overall, DARK, "s", 2, True)
    return fig


def cost(led):
    fig = canvas(88, 77)
    labels = ["Fixed", "Rule", "RL", "LLM P1", "LLM P2", "No D1", "No D2", "No D5", "No D6"]
    for j, (metric, label, lim, ticks) in enumerate([
            ("false_interventions", "Interventions", (-.25, 5.75), [0, 2, 4]),
            ("missed_missions", "Missed missions", (-.01, .1), [0, .04, .08])]):
        ax = panel(fig, [.18+.438*j, .14, .352, .742], labels if j == 0 else [""]*len(labels),
                   label, lim, ticks)
        for i, arm in enumerate(bf.ARMS[1:]):
            e = led.interval(f"h3.secondary.defender_cost.arms.{arm}.{metric}")
            point(ax, i, e, BLUE if i == 1 else SLATE, "s" if i == 1 else "o")
        ax.axhline(4.5, color="#b8c7d0", lw=.65)
        ax.axhspan(.5, 1.5, color=PALE, lw=0, zorder=-1)
        ax.get_yticklabels()[1].set_weight("bold")
    return fig


FIGURES = {"fig_h1": h1, "fig_h2": h2, "fig_h3_primary": primary,
           "fig_h3_components": components, "fig_h3_adaptive": adaptive, "fig_h3_cost": cost}


if __name__ == "__main__":
    keys = {}
    for stem in sys.argv[1:] or FIGURES:
        led = bf.Ledger(DATA)
        fig = FIGURES[stem](led)
        for ext in ["pdf", "png"]:
            fig.savefig(OUT / (stem+"."+ext), dpi=300, bbox_inches="tight", pad_inches=.045,
                        facecolor="white", metadata={"CreationDate": None} if ext == "pdf" else None)
        plt.close(fig)
        keys[stem] = sorted(led.used)
        print("[ok]", stem)
    if set(keys) == set(FIGURES):
        manifest = ["# SwapGuard figures", "",
                    "Run " + chr(96) + "python -I figs_src/build.py" + chr(96) + " in results. The PDF files are the publication graphics. PNG previews are 300 dpi.",
                    "Figures 1 and 2 depict the threat model and controller in Sections III and IV. The remaining figures read the following keys from numbers.json.", ""]
        for i, (stem, fields) in enumerate(keys.items(), 3):
            manifest.extend([f"## Figure {i} ({stem})", "", f"[PDF]({stem}.pdf) | [Preview]({stem}.png)", ""])
            manifest.extend("- " + chr(96) + field + chr(96) for field in fields)
            manifest.append("")
        (OUT / "MANIFEST.md").write_text("\n".join(manifest), encoding="utf-8", newline="\n")
