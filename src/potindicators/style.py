"""Chart style: the Plain design of priceofthinking.com (Dec 2026).

White ground, ink type, one orange series per chart (the one the title names), every
other series in ink or grey with its own dash. Labels are ink: orange type on white is
too faint to read.
"""
from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt

INK, SLATE, ASH, GRID, PAGE = "#141414", "#4a4d50", "#666a6d", "#dedfdb", "#ffffff"
EMPHASIS = "#ee7a3c"
SERIES = [EMPHASIS, INK, SLATE, ASH]
DASHES = ["-", "-", (0, (7, 4)), (0, (2, 4))]


def use() -> None:
    plt.rcdefaults()
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Forma DJR Text", "Helvetica", "Arial", "Liberation Sans", "DejaVu Sans"],
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "figure.facecolor": PAGE, "axes.facecolor": PAGE, "savefig.facecolor": PAGE,
        "figure.constrained_layout.use": True, "figure.constrained_layout.w_pad": 0.12,
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.edgecolor": INK, "axes.linewidth": 0.8, "axes.axisbelow": True,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
        "xtick.major.size": 3, "ytick.major.size": 0, "lines.linewidth": 1.5,
        "svg.fonttype": "none", "svg.hashsalt": "potindicators",
    })


def check(ax) -> list[str]:
    """What the code can see: no legend, bars from zero."""
    issues = []
    if ax.get_legend() is not None:
        issues.append("legend present: label the series directly")
    if ax.patches and ax.get_ylim()[0] > 0 and ax.get_xlim()[0] > 0:
        issues.append("bars not from zero")
    return issues
