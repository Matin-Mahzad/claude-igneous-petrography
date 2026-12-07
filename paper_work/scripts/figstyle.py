"""Shared figure style: Nature/Springer conventions (Arial, 5-7 pt, 89/183 mm widths)."""
import json, sys
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
STUDY = ROOT / "igneous_study"
WORK = ROOT / "paper_work"
FIG = WORK / "figures"; FIG.mkdir(parents=True, exist_ok=True)
PREV = WORK / "figures" / "_preview"; PREV.mkdir(parents=True, exist_ok=True)

for f in ["arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"]:
    p = Path("C:/Windows/Fonts") / f
    if p.exists(): fm.fontManager.addfont(str(p))

MM = 1 / 25.4
W1, W2 = 89 * MM, 183 * MM          # single / double column

INK, INK2, INK3 = "#191919", "#555555", "#8a8a8a"
GRID, AXIS, FILL = "#e7e7e7", "#b5b5b5", "#f3f3f3"
OPUS, SONNET = "#1b64be", "#e0601f"           # validated pair (dataviz validator, light)
OPUS_T, SONNET_T = "#a9cbf5", "#f6c3a6"       # tints of the same hues
COL = {"opus": OPUS, "sonnet": SONNET}
TINT = {"opus": OPUS_T, "sonnet": SONNET_T}
LABEL = {"opus": "Claude Opus 5.5", "sonnet": "Claude Sonnet 5.5"}

mpl.rcParams.update({
    "font.family": "Arial", "font.size": 6.5, "axes.titlesize": 7, "axes.labelsize": 6.5,
    "xtick.labelsize": 6, "ytick.labelsize": 6, "legend.fontsize": 6,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.5, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
    "xtick.major.size": 2, "ytick.major.size": 2, "axes.spines.top": False, "axes.spines.right": False,
    "lines.linewidth": 1.0, "patch.linewidth": 0.5, "legend.frameon": False,
    "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
    "figure.dpi": 150, "savefig.dpi": 600, "mathtext.fontset": "custom",
    "mathtext.rm": "Arial", "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
})

def panel_label(ax, s, x=-0.02, y=1.02, fig=None):
    kw = dict(fontsize=8, fontweight="bold", va="bottom", ha="right", color=INK)
    if fig is not None: fig.text(x, y, s, **kw)
    else: ax.text(x, y, s, transform=ax.transAxes, **kw)

def swatch_row(ax, items, y=1.08, x0=0.0, fs=5.5, sw=0.022, sh=0.075, pad=0.01, gap=0.04, kind="rect"):
    """Lay out a one-row legend of (label, facecolor[, edgecolor]) with measured text widths."""
    from matplotlib.patches import Rectangle
    fig = ax.figure; r = fig.canvas.get_renderer(); bb = ax.get_window_extent(r)
    x = x0
    for it in items:
        lab, fc = it[0], it[1]; ec = it[2] if len(it) > 2 else fc
        if kind == "rect":
            ax.add_patch(Rectangle((x, y - sh / 2), sw, sh, transform=ax.transAxes, fc=fc, ec=ec, lw=0.5, clip_on=False))
        else:
            ax.plot([x + sw / 2], [y], marker=kind, ms=4, mfc=fc, mec=ec, mew=0.6, transform=ax.transAxes, clip_on=False)
        t = ax.text(x + sw + pad, y, lab, transform=ax.transAxes, fontsize=fs, va="center", ha="left", color=INK2)
        w = t.get_window_extent(r).width / bb.width
        x += sw + pad + w + gap
    return x

def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02)
    fig.savefig(FIG / f"{name}.png", dpi=600, bbox_inches="tight", pad_inches=0.02)
    fig.savefig(PREV / f"{name}.png", dpi=220, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("saved", name)

def load_summary():
    return json.loads((WORK / "analysis" / "summary.json").read_text(encoding="utf-8"))

def load_cases():
    import pandas as pd
    return pd.read_csv(WORK / "analysis" / "per_case.csv")
