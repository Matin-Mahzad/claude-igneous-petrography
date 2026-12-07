"""Figure: case gallery - three views, expert record and both answers with mineral-level agreement."""
from figstyle import *
import numpy as np, pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle
from casedata import case_image, species_mode, MATRIX_EN
from iugs_map import VOCAB, GROUPS

D = pd.read_csv(WORK / "analysis" / "per_case.csv")
GL = dict(GROUPS)
CASES = ["case_11", "case_30", "case_35", "case_12", "case_21", "case_04", "case_27"]
TAG = {"correct": "exact name", "same root name": "same IUGS root name", "same group, other root": "same IUGS group",
       "same group, other grain size": "same IUGS group, other grain size", "other compositional group": "other IUGS group"}
NEG = "#9e9e9e"

IW, GAP = 26.0, 0.6; IH = IW / 1.25
TOP, RH = 9.5, IH + 3.6
FWm = 183.0; FHm = TOP + len(CASES) * RH
fig = plt.figure(figsize=(FWm * MM, FHm * MM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, FWm); ax.set_ylim(FHm, 0); ax.axis("off")
RR = fig.canvas.get_renderer()
def T(x, y, s, **k):
    k.setdefault("fontsize", 5.4); k.setdefault("color", INK); k.setdefault("va", "top"); k.setdefault("ha", "left")
    return ax.text(x, y, s, **k)
def wmm(t): return t.get_window_extent(RR).width / fig.dpi * 25.4
def chip(x, y, s, fc, ec, tc, ls="-"):
    t = T(x + 0.9, y + 1.25, s, fontsize=4.9, va="center", color=tc, zorder=4)
    w = wmm(t) + 1.8
    ax.add_patch(FancyBboxPatch((x, y), w, 2.5, boxstyle="round,pad=0,rounding_size=0.6", fc=fc, ec=ec, lw=0.6, ls=ls, zorder=3))
    return x + w + 0.8

# column heads and legend
for k, v in enumerate(["PPL", "XPL 0°", "XPL 45°"]):
    T(k * (IW + GAP) + IW / 2, 6.2, v, fontsize=6.2, fontweight="bold", ha="center", va="center")
lx = 3 * (IW + GAP) + 3.2
T(lx, 2.0, "Minerals named by each model:", fontsize=5.0, color=INK2)
x = lx; y = 4.4
for m in ("opus", "sonnet"):
    x = chip(x, y, "in expert list", COL[m], COL[m], "white")
x = chip(x, y, "in groundmass record", TINT["opus"], TINT["opus"], INK)
x = chip(x, y, "not recorded", "white", COL["opus"], INK)
x = chip(x, y, "in expert list, missed", "white", NEG, INK3, ls=(0, (1.5, 1.0)))

for i, c in enumerate(CASES):
    y0 = TOP + i * RH
    for k in range(3):
        ax.imshow(case_image(c, k + 1, width=520), extent=(k * (IW + GAP), k * (IW + GAP) + IW, y0 + IH, y0),
                  interpolation="lanczos", zorder=1)
    tx = 3 * (IW + GAP) + 3.2
    name = D[(D.case == c)].truth.iloc[0]; g = VOCAB[name][1]; st = VOCAB[name][2]
    T(tx - 2.6, y0 + 0.1, "abcdefg"[i], fontsize=7.5, fontweight="bold")
    T(tx, y0 + 0.2, name[0].upper() + name[1:], fontsize=6.3, fontweight="bold")
    T(FWm - 1.0, y0 + 0.4, f"{GL[g].split(' (')[0]} · {st} · case {c[-2:]}", fontsize=5.0, color=INK2, ha="right")
    mx = MATRIX_EN.get(c)
    T(tx, y0 + 3.5, "Expert: " + species_mode(c) + (f"; {mx}" if mx else ""), fontsize=5.0, color=INK2)
    yy = y0 + 7.0
    for m in ("opus", "sonnet"):
        r = D[(D.case == c) & (D.model == m)].iloc[0]
        truth = [s.strip() for s in str(r.minerals_truth).split(";")]
        extra = [s.strip() for s in str(r.minerals_recorded_extra).split(";") if str(r.minerals_recorded_extra) != "nan"]
        answ = [s.strip() for s in str(r.minerals_answer).split(";")]
        ax.plot(tx + 0.9, yy + 1.25, "o", ms=3.6, mfc=COL[m], mec="white", mew=0.4, zorder=4)
        T(tx + 2.4, yy + 0.15, LABEL[m].replace("Claude ", ""), fontsize=5.1, fontweight="bold", color=INK)
        ok = r.error_type == "correct"
        t = T(tx + 14.0, yy + 0.15, r.answer, fontsize=5.3, fontweight="bold" if ok else "normal", color=INK)
        T(tx + 14.0 + wmm(t) + 1.2, yy + 0.3, f"({TAG[r.error_type]})", fontsize=4.8, color=INK3)
        cx, cy = tx + 14.0, yy + 3.0
        for mn in answ:
            if mn in truth: cx = chip(cx, cy, mn, COL[m], COL[m], "white")
            elif mn in extra: cx = chip(cx, cy, mn, TINT[m], TINT[m], INK)
            else: cx = chip(cx, cy, mn, "white", COL[m], INK)
        for mn in truth:
            if mn not in answ: cx = chip(cx, cy, mn, "white", NEG, INK3, ls=(0, (1.5, 1.0)))
        yy += 6.9
save(fig, "Fig_cases")
