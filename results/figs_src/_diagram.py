"""Vector schematics for Sections III and IV. Coordinates are in millimeters."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

OUT = Path(__file__).resolve().parents[1] / "figs"
INK, BLUE, TEAL, RED = "#1d354b", "#195f94", "#00736a", "#a5411a"
LINE, SOFT = "#64798a", "#d0dce5"
plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})


class Diagram:
    def __init__(self, height):
        self.fig = plt.figure(figsize=(182/25.4, height/25.4))
        self.ax = self.fig.add_axes((0, 0, 1, 1), xlim=(0, 182), ylim=(height, 0))
        self.ax.axis("off")
        self.labels = []

    def label(self, x, y, s, col=INK, size=8, bold=False, ha="center"):
        self.labels.append(self.ax.text(x, y, s, fontsize=size, color=col,
                           fontweight="bold" if bold else "normal", va="center", ha=ha, zorder=4))

    def box(self, x, y, w, h, title, line="", col=BLUE, bg="#eff5fa"):
        self.ax.add_patch(Rectangle((x, y), w, h, facecolor=bg, edgecolor=col, linewidth=.75))
        mid = y+h/2
        self.label(x+w/2, mid-2.45 if line else mid, title, col, 8.25, True)
        if line:
            self.label(x+w/2, mid+2.5, line, INK, 7.65)

    def arrow(self, points, color=LINE, dashed=False, both=False):
        if len(points) > 2:
            self.ax.plot(*zip(*points[:-1]), lw=1, color=color, zorder=2)
        self.ax.add_patch(FancyArrowPatch(points[-2], points[-1], arrowstyle="<|-|>" if both else "-|>",
                          color=color, linewidth=1, mutation_scale=9, shrinkA=.3, shrinkB=.4,
                          linestyle=(0, (3, 2)) if dashed else "-", zorder=3))

    def save(self, name):
        self.fig.canvas.draw()
        boxes = [txt.get_window_extent() for txt in self.labels]
        for i, box in enumerate(boxes):
            if not self.fig.bbox.contains(*box.min) or not self.fig.bbox.contains(*box.max):
                raise RuntimeError("Outside canvas: " + self.labels[i].get_text())
            for j, other in enumerate(boxes[:i]):
                if box.overlaps(other):
                    raise RuntimeError(f"Overlapping labels: {self.labels[j].get_text()} and {self.labels[i].get_text()}")
        for ext in ("pdf", "png"):
            self.fig.savefig(OUT / f"{name}.{ext}", facecolor="white", dpi=300,
                             metadata={"CreationDate": None} if ext == "pdf" else None)
        print("[layout] OK", name)
        plt.close(self.fig)
