"""Figure: the 35 cases in IUGS classification space (Le Maitre et al. 2002, Figs 2.4 and 2.9)
with each model's outcome as a split marker."""
from figstyle import *
import numpy as np
from matplotlib.patches import Wedge, Circle, Polygon
from iugs_map import VOCAB

S = load_summary(); D = load_cases(); T = S["truth"]
H = np.sqrt(3) / 2
STATE = {}
for _, r in D.iterrows():
    STATE[(r.model, r.case)] = "exact" if r.L1_exact else ("group" if r.L3_group else "wrong")

def fillc(m, st): return {"exact": COL[m], "group": TINT[m], "wrong": "white"}[st]

def split(ax, x, y, case, r=0.022, z=5):
    for m, (t1, t2) in [("opus", (90, 270)), ("sonnet", (270, 90))]:
        ax.add_patch(Wedge((x, y), r, t1, t2, fc=fillc(m, STATE[(m, case)]), ec="none", zorder=z))
    ax.add_patch(Circle((x, y), r, fc="none", ec=INK, lw=0.45, zorder=z + 1))
    ax.plot([x, x], [y - r, y + r], color=INK, lw=0.35, zorder=z + 1)

# ------------------------------------------------------------------ QAPF geometry
def up(q, a, p):
    s = q + a + p; q, a, p = q / s, a / s, p / s
    return p + q / 2, q * H
def dn(f, a, p):
    s = f + a + p; f, a, p = f / s, a / s, p / s
    return p + f / 2, -f * H
def ratio_pt(level, r, lower=False):
    q = level / 100; r = r / 100
    x = (1 - q) * r + q / 2; y = (-q if lower else q) * H
    return x, y

fig = plt.figure(figsize=(W2, 112 * MM))
axq = fig.add_axes([0.0, 0.02, 0.56, 0.96]); axq.set_aspect("equal"); axq.axis("off")
LW_B, LW_F, CF = 0.8, 0.45, "#9a9a9a"
axq.add_patch(Polygon([(0, 0), (1, 0), (0.5, H)], closed=True, fc="#fbfbfb", ec=INK, lw=LW_B, zorder=1))
axq.add_patch(Polygon([(0, 0), (1, 0), (0.5, -H)], closed=True, fc="#f4f4f4", ec=INK, lw=LW_B, zorder=1))
for q in (90, 60, 20, 5):
    qq = q / 100; axq.plot([qq / 2, 1 - qq / 2], [qq * H] * 2, color=CF, lw=LW_F, zorder=2)
for f in (10, 60):
    ff = f / 100; axq.plot([ff / 2, 1 - ff / 2], [-ff * H] * 2, color=CF, lw=LW_F, zorder=2)
for r in (10, 65, 90):
    axq.plot(*zip(ratio_pt(0, r), ratio_pt(60, r)), color=CF, lw=LW_F, zorder=2)
axq.plot(*zip(ratio_pt(0, 35), ratio_pt(20, 35)), color=CF, lw=LW_F, zorder=2)
axq.plot(*zip(ratio_pt(20, 35), ratio_pt(60, 35)), color=CF, lw=LW_F, ls=(0, (3, 2)), zorder=2)
for r in (10, 35, 65, 90):
    axq.plot(*zip(ratio_pt(0, r, True), ratio_pt(10, r, True)), color=CF, lw=LW_F, zorder=2)
for r in (10, 50, 90):
    axq.plot(*zip(ratio_pt(10, r, True), ratio_pt(60, r, True)), color=CF, lw=LW_F, zorder=2)
for s, (x, y), ha, va in [("Q", (0.5, H + 0.025), "center", "bottom"), ("A", (-0.045, 0), "right", "center"),
                          ("P", (1.0, -0.03), "center", "top"), ("F", (0.5, -H - 0.025), "center", "top")]:
    axq.text(x, y, s, fontsize=9, fontweight="bold", ha=ha, va=va)

FL = dict(fontsize=5.2, color="#9a9a9a", ha="center", va="center", zorder=3, style="italic")
for txt, (x, y), rot in [
        ("quartz-rich\ngranitoid", up(75, 12.5, 12.5), 0), ("granite", up(53, 30, 17), 0),
        ("granodiorite", up(42, 9, 49), 0),
        ("quartz syenite", up(12.5, 70, 17.5), 0), ("syenite · monzonite · diorite", up(2.6, 62, 35.4), 0),
        ("foid syenite", dn(35, 58, 7), 0), ("foid\nmonzosyenite", dn(35, 36, 29), 0),
        ("foid\nmonzodiorite", dn(35, 7, 58), 0), ("foidolite", dn(78, 11, 11), 0)]:
    axq.text(x, y, txt, rotation=rot, linespacing=0.9, **FL)
for lab, (x, y) in [("90", up(90, 10, 0)), ("60", up(60, 40, 0)), ("20", up(20, 80, 0)),
                     ("10", dn(10, 90, 0)), ("60", dn(60, 40, 0))]:
    axq.text(x - 0.014, y, lab, fontsize=5, color=INK3, ha="right", va="center")

# ------------------------------------------------------------------ plot cases
QAPF_CASES = ["case_01", "case_03", "case_04", "case_05", "case_08", "case_10", "case_11", "case_12", "case_15",
              "case_17", "case_19", "case_25", "case_28", "case_30", "case_31", "case_32"]
def qapf_xy(c):
    p = T[c]["pct"]; q = p.get("quartz", 0); a = p.get("alkali feldspar", 0); pl = p.get("plagioclase", 0)
    f = p.get("feldspathoid", 0)
    return dn(f, a, pl) if f > 0 else up(q, a, pl)

LAB = {  # label offsets (dx, dy, ha)
    "case_01": (0.0, -0.03, "center"), "case_04": (0.035, 0.0, "left"), "case_05": (0.012, 0.05, "center"),
    "case_08": (0.032, 0.008, "left"), "case_10": (-0.03, 0.0, "right"), "case_11": (0.03, 0.0, "left"),
    "case_12": (0.035, -0.012, "left"), "case_15": (-0.032, 0.0, "right"), "case_17": (0.03, -0.012, "left"),
    "case_19": (-0.032, 0.0, "right"), "case_25": (-0.032, -0.014, "right"), "case_31": (-0.032, 0.006, "right"),
    "case_32": (0.03, -0.004, "left"),
}
for c in QAPF_CASES:
    if c in ("case_03", "case_28", "case_30"): continue
    x, y = qapf_xy(c); split(axq, x, y, c)
    dx, dy, ha = LAB[c]
    axq.text(x + dx, y + dy, T[c]["name"], fontsize=5.6, ha=ha, va="center", color=INK, zorder=7)
# three rocks at the P apex (Q = A = F = 0): fan them out with leaders
apex = (1, 0)
for k, c in enumerate(["case_03", "case_28", "case_30"]):
    x, y = 1.07 + 0.0, 0.1 - k * 0.062
    axq.plot([apex[0], x - 0.02], [apex[1], y], color=INK3, lw=0.4, zorder=4)
    split(axq, x, y, c)
    axq.text(x + 0.032, y, T[c]["name"], fontsize=5.6, ha="left", va="center")
axq.set_xlim(-0.08, 1.30); axq.set_ylim(-H - 0.06, H + 0.07)
axq.text(-0.06, H + 0.04, "a", fontsize=8, fontweight="bold")
axq.text(-0.02, H - 0.02, "Plutonic rocks, M < 90\n(QAPF; Le Maitre\net al. 2002, Fig. 2.4)",
         fontsize=5.8, color=INK2, va="top", linespacing=1.15)

# ------------------------------------------------------------------ ultramafic Ol-Px-Hbl
axu = fig.add_axes([0.585, 0.47, 0.40, 0.50]); axu.set_aspect("equal"); axu.axis("off")
def um(ol, px, hb):
    s = ol + px + hb; ol, px, hb = ol / s, px / s, hb / s
    return hb + ol / 2, ol * H
axu.add_patch(Polygon([um(0, 1, 0), um(0, 0, 1), um(1, 0, 0)], closed=True, fc="#fbfbfb", ec=INK, lw=LW_B))
def seg(p1, p2, **k): axu.plot(*zip(um(*p1), um(*p2)), color=CF, lw=LW_F, **k)
seg((90, 10, 0), (90, 0, 10)); seg((40, 60, 0), (40, 0, 60)); seg((5, 95, 0), (5, 0, 95))
seg((90, 5, 5), (5, 90, 5)); seg((90, 5, 5), (5, 5, 90)); seg((40, 30, 30), (0, 50, 50))
seg((5, 85.5, 9.5), (0, 90, 10)); seg((5, 9.5, 85.5), (0, 10, 90))
for s, xy, ha, va in [("Ol", um(1, 0, 0), "center", "bottom"), ("Px", um(0, 1, 0), "right", "top"),
                      ("Hbl", um(0, 0, 1), "left", "top")]:
    axu.text(xy[0], xy[1] + (0.02 if va == "bottom" else -0.02), s, fontsize=8, fontweight="bold", ha=ha, va=va)
FU = dict(fontsize=5.0, color="#9a9a9a", ha="center", va="center", style="italic", linespacing=0.9)
axu.text(*um(47, 26.5, 26.5), "pyroxene\nhornblende\nperidotite", **FU)
axu.text(*um(20, 52, 28), "olivine\nhornblende\npyroxenite", **FU)
axu.text(*um(20, 28, 52), "olivine\npyroxene\nhornblendite", **FU)
for lab, (o, p, h) in [("90", (90, 10, 0)), ("40", (40, 60, 0))]:
    x, y = um(o, p, h); axu.text(x - 0.015, y, lab, fontsize=5, color=INK3, ha="right", va="center")
UMC = {"case_09": (98, 0, 0), "case_20": tuple(T["case_20"]["pct"].get(k, 0) for k in ("olivine", "pyroxene", "amphibole")),
       "case_14": tuple(T["case_14"]["pct"].get(k, 0) for k in ("olivine", "pyroxene", "amphibole")),
       "case_26": (0, 95, 0)}
ULAB = {"case_09": (0.04, -0.01, "left"), "case_20": (0.035, 0.022, "left"), "case_14": (0.035, -0.022, "left"),
        "case_26": (0.035, 0.03, "left")}
for c, comp in UMC.items():
    x, y = um(*comp)
    if c == "case_09": y -= 0.035
    if c == "case_14": x, y = x + 0.0, y - 0.025
    if c == "case_20": x, y = x + 0.0, y + 0.025
    if c == "case_26": x, y = x + 0.03, y + 0.03
    split(axu, x, y, c, r=0.024)
    dx, dy, ha = ULAB[c]
    axu.text(x + dx, y + dy * 0, T[c]["name"], fontsize=5.6, ha=ha, va="center")
axu.set_xlim(-0.08, 1.08); axu.set_ylim(-0.08, H + 0.07)
axu.text(-0.06, H + 0.03, "b", fontsize=8, fontweight="bold")
axu.text(0.62, H - 0.08, "Ultramafic rocks, M ≥ 90\n(Ol–Px–Hbl, Le Maitre et al.\n2002, Fig. 2.9)",
         fontsize=5.8, color=INK2, va="top", linespacing=1.15)

# ------------------------------------------------------------------ c: cases outside modal diagrams
CW, CH = 0.40 * 183, 0.43 * 112
axc = fig.add_axes([0.585, 0.02, 0.40, 0.43]); axc.axis("off"); axc.set_xlim(0, CW); axc.set_ylim(0, CH)
axc.set_aspect("equal")
R0 = 1.45
axc.text(-1.0, CH, "c", fontsize=8, fontweight="bold", va="top")
axc.text(2.5, CH - 0.2, "Volcanic, glassy and special rocks (outside the plutonic modal diagrams)",
         fontsize=5.8, color=INK2, va="top")
GROUPS_C = [("Volcanic and hypabyssal rocks described from phenocrysts",
             ["case_33", "case_23", "case_16", "case_22", "case_02", "case_27",
              "case_06", "case_13", "case_07", "case_35", "case_18", "case_34"]),
            ("Lamprophyres and kimberlite", ["case_21", "case_29", "case_24"])]
yy = CH - 5.2; colx = [2.0, 37.0]
for title, cs in GROUPS_C:
    axc.text(0.5, yy, title, fontsize=5.7, fontweight="bold", color=INK, va="center"); yy -= 3.6
    rows = int(np.ceil(len(cs) / 2))
    for i, c in enumerate(cs):
        col, row = i // rows, i % rows
        x, y = colx[col] + R0, yy - row * 3.3
        split(axc, x, y, c, r=R0)
        axc.text(x + R0 + 1.2, y, T[c]["name"], fontsize=5.7, va="center")
    yy -= rows * 3.3 + 1.6
# legend
r = fig.canvas.get_renderer(); bb = axc.get_window_extent(r); mm_per_px = CW / bb.width
ly = 2.2; lx = 1.6
axc.text(0.5, ly + 3.0, "Marker: left half Opus 5.5, right half Sonnet 5.5", fontsize=5.4, color=INK2, va="center")
for lab, st in [("exact rock name", "exact"), ("correct IUGS group only", "group"), ("different group", "wrong")]:
    axc.add_patch(Wedge((lx, ly), R0, 90, 270, fc=fillc("opus", st), ec="none"))
    axc.add_patch(Wedge((lx, ly), R0, 270, 90, fc=fillc("sonnet", st), ec="none"))
    axc.add_patch(Circle((lx, ly), R0, fc="none", ec=INK, lw=0.45)); axc.plot([lx, lx], [ly - R0, ly + R0], color=INK, lw=0.35)
    t = axc.text(lx + R0 + 1.0, ly, lab, fontsize=5.5, va="center", color=INK2)
    lx += R0 * 2 + 1.0 + t.get_window_extent(r).width * mm_per_px + 3.0
save(fig, "Fig_IUGS_space")
