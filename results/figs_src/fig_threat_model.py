"""SwapGuard publication schematic. See _diagram.py for dimensions."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _diagram import Diagram, INK, BLUE, TEAL, RED, LINE, SOFT

d = Diagram(65)
d.label(18, 3, "Sources", INK, 8.8, True)
d.label(62, 3, "Exposed inputs", RED, 8.8, True)
d.label(107, 3, "Swap station", BLUE, 8.8, True)
d.label(160, 3, "Trusted sources", TEAL, 8.8, True)
for i, (src, threat) in enumerate([("Battery pack", "T1   False telemetry"),
                                  ("Flight controller", "T2   False SOC report"),
                                  ("Remote operator", "T3   False or replayed command")]):
    y = 12+i*13
    d.box(1, y-4.5, 35, 9, src, col=LINE, bg="#f6f8fa")
    d.label(62, y-2.75, threat, RED, 7.9)
    d.arrow([(36, y+.7), (88, y+.7)])
d.box(88, 7.5, 38, 35, "Controller", "Dispatch and charge")
d.label(107, 13, "SwapGuard", BLUE, 8.3, True)
d.label(107, 37, "Eligibility checks", INK, 7.65)
d.arrow([(107, 42.5), (107, 50)])
d.box(88, 50, 38, 13, "Station journal", "T4   Record tampering", RED, "#fff6f0")
d.box(139, 7.5, 42, 13, "Pack state", "Physical process", TEAL, "#ecf7f5")
d.arrow([(160, 20.5), (160, 29.5)], TEAL)
d.box(139, 29.5, 42, 13, "Independent sensor", "Temperature and SOC", TEAL, "#ecf7f5")
d.arrow([(139, 36), (126, 36)], TEAL)
d.box(139, 50, 42, 13, "External service", "Journal receipts", TEAL, "#ecf7f5")
d.arrow([(126, 56.5), (139, 56.5)], TEAL, both=True)
d.ax.plot([1, 83], [47.5, 47.5], color=SOFT, lw=.8)
d.label(1, 52.3, "T5   Delayed or missing deliveries", RED, 8.1, True, "left")
d.label(1, 58.2, "Delay or loss can affect the inputs above.", INK, 8, False, "left")
d.save("fig_threat_model")
