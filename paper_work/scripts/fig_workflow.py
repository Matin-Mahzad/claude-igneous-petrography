"""Figure: study design, from the source collection to scoring."""
from figstyle import *
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Polygon, FancyArrowPatch
from casedata import case_image, source_frame

FWm, FHm = 183.0, 84.0
fig = plt.figure(figsize=(FWm * MM, FHm * MM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, FWm); ax.set_ylim(FHm, 0); ax.axis("off")

def box(x, y, w, h, fc="#f6f6f6", ec="#d6d6d6", r=1.6, lw=0.5, z=0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z))
def img(a, x, y, w, h, ec=None, lw=0.9, z=2):
    ax.imshow(a, extent=(x, x + w, y + h, y), zorder=z, interpolation="lanczos")
    if ec: ax.add_patch(Rectangle((x, y), w, h, fc="none", ec=ec, lw=lw, zorder=z + 1))
def T(x, y, s, **k):
    k.setdefault("fontsize", 5.6); k.setdefault("color", INK); k.setdefault("va", "top"); k.setdefault("ha", "left")
    return ax.text(x, y, s, **k)
def head(x, y, n, title, sub):
    ax.add_patch(Circle((x + 2.6, y + 2.6), 2.3, fc=INK, ec="none", zorder=3))
    T(x + 2.6, y + 2.65, str(n), color="white", fontsize=6.5, fontweight="bold", ha="center", va="center", zorder=4)
    T(x + 6.2, y + 0.6, title, fontsize=6.8, fontweight="bold")
    T(x + 6.2, y + 3.6, sub, fontsize=5.3, color=INK2)
def chevron(x, y):
    ax.add_patch(Polygon([(x, y - 3), (x + 2.4, y), (x, y + 3)], closed=True, fc="#bdbdbd", ec="none", zorder=1))

SW = [0.0, 47.0, 93.5, 139.0]; WW = [44.5, 44.0, 43.0, 44.0]; Y0 = 1.0; HH = FHm - 2.0
for x, w in zip(SW, WW): box(x, Y0, w, HH)
for x in (45.0, 91.4, 136.9): chevron(x, FHm / 2)
RR = fig.canvas.get_renderer()
def width_mm(t): return t.get_window_extent(RR).width / fig.dpi * 25.4
def para(x, y, s, w, fs=5.2, color=INK2, ls=1.25, **k):
    """Wrap s to the measured width w (mm); return the y below the paragraph."""
    lines = []
    for raw in s.split("\n"):
        cur = ""
        for word in raw.split(" "):
            trial = (cur + " " + word).strip()
            probe = ax.text(0, 0, trial, fontsize=fs, **k)
            if width_mm(probe) > w and cur:
                lines.append(cur); cur = word
            else:
                cur = trial
            probe.remove()
        lines.append(cur)
    t = T(x, y, "\n".join(lines), fontsize=fs, color=color, linespacing=ls, **k)
    bb = t.get_window_extent(RR).transformed(ax.transData.inverted())
    return max(bb.y0, bb.y1) + 1.1

# ---------------------------------------------------------------- 1. source collection
x = SW[0] + 1.8; CW = WW[0] - 3.6
head(x, 2.5, 1, "Source collection", "Lai et al. (2020), Science Data Bank")
y = para(x, 10.6, "Nanjing University teaching collection: 108 rock types, 324 thin sections, 2,634 photomicrographs. "
                  "Igneous part: 120 thin sections, 963 photomicrographs; each section has an expert identification "
                  "record (minerals with modal %, groundmass, texture).", CW)
y += 1.6
T(x, y, "One field of view, eight frames (lherzolite)", fontsize=5.3, fontweight="bold")
fw = (CW - 3 * 0.9) / 4; fh = fw / 1.25
labels = ["PPL", "XPL 0°", "XPL 15°", "XPL 30°", "XPL 45°", "XPL 60°", "XPL 75°", "XPL 90°"]
sel = {0, 1, 4}
y0 = y + 3.6
for k in range(8):
    r, c = divmod(k, 4); xx = x + c * (fw + 0.9); yy = y0 + r * (fh + 4.6)
    img(source_frame(f"火1二辉橄榄岩1-{k + 1}.jpg", width=260), xx, yy, fw, fh, ec=INK if k in sel else None, lw=1.1)
    T(xx + fw / 2, yy + fh + 0.6, labels[k], fontsize=4.7, ha="center",
      color=INK if k in sel else INK3, fontweight="bold" if k in sel else "normal")
y = y0 + 2 * (fh + 4.6) + 0.6
y = para(x, y, "Frames 2–8: crossed polars, stage rotated in 15° steps. Outlined: the three views used as "
               "img1–img3 (PPL, XPL 0°, XPL 45°). Burnt-in scale bars retained as supplied.", CW, fs=5.1)

# ---------------------------------------------------------------- 2. curation
x = SW[1] + 1.8; CW = WW[1] - 3.6
head(x, 2.5, 2, "Case curation", "one thin section per rock name")
steps = [(120, "thin sections in 40 type entries (39 distinct rock names)"),
         (102, "eligible: every listed mineral has a modal % and maps to one of eight IUGS mineral classes; "
               "section, photo and rock-name IDs agree"),
         (35, "cases: for each rock name, the eligible section with the lowest catalogue number")]
y = 11.0; maxw = CW
for n, lab in steps:
    w = maxw * n / 120
    ax.add_patch(Rectangle((x, y), w, 3.2, fc="#5a5a5a" if n == 35 else "#a9a9a9", ec="none", zorder=2))
    T(x + w + 0.8 if w < 25 else x + 0.8, y + 1.65, str(n), fontsize=6.2, fontweight="bold", va="center",
      color=INK if w < 25 else "white", zorder=3)
    y = para(x, y + 4.0, lab, CW, fs=5.1) + 2.2
y = para(x, y - 0.4, "No eligible section: spilite, spherulitic rhyolite, pseudoleucite phonolite, calcite carbonatite.",
         CW, fs=5.1)
y += 3.0
T(x, y, "The eight mineral classes", fontsize=5.3, fontweight="bold")
chips = ["Q quartz", "A alkali feldspar", "P plagioclase", "F feldspathoid", "mica", "amphibole", "pyroxene", "olivine"]
cx, cy = x, y + 3.6
for i, ch in enumerate(chips):
    t = T(cx + 1.0, cy + 1.35, ch, fontsize=5.0, va="center", zorder=3)
    wpx = width_mm(t)
    box(cx, cy, wpx + 2.0, 2.7, fc="white" if i < 4 else "#e9e9e9", ec="#c9c9c9", r=0.8, z=2)
    cx += wpx + 2.8
    if i in (2, 3): cx, cy = x, cy + 3.5
y = para(x, cy + 4.2, "Q, A, P, F: the felsic poles of the QAPF diagram. Mica, amphibole, pyroxene, olivine: "
                      "the mafic minerals of the IUGS ultramafic, gabbroic and lamprophyre classifications.", CW, fs=5.0)

# ---------------------------------------------------------------- 3. blind presentation
x = SW[2] + 1.8; CW = WW[2] - 3.6
head(x, 2.5, 3, "Blind presentation", "35 cases × 2 models = 70 answers")
y = para(x, 10.6, "Cases shuffled with a fixed seed and renamed case_01 … case_35, images img1–img3; "
                  "copies verified by SHA-256 checksum.", CW)
tw = (CW - 2 * 1.0) / 3; th = tw / 1.25; y += 1.0
for k in range(3):
    img(case_image("case_25", k + 1, width=300), x + k * (tw + 1.0), y, tw, th, ec="#9a9a9a", lw=0.4)
    T(x + k * (tw + 1.0) + tw / 2, y + th + 0.6, ["img1", "img2", "img3"][k], fontsize=4.8, ha="center", color=INK2)
y += th + 4.4
pr = ("You will receive 3 images of ONE rock thin section, all showing the same field of view, in this fixed order:\n"
      "1. Plane-polarized light (PPL, analyzer out)\n2. Crossed polars (XPL) at stage position 0°\n"
      "3. Crossed polars (XPL) with the stage rotated 45°\nIdentify the minerals and name the rock.\n"
      "Reply in exactly this structure, nothing else:\n"
      "Minerals: <choose from: plagioclase, alkali feldspar, … (8 classes)>, most to least abundant\n"
      "Rock name: <choose one from: anorthosite, biotite granite, … (35 names)>")
T(x + 1.3, y + 1.2, "Prompt (identical for every case)", fontsize=5.0, fontweight="bold")
yb = para(x + 1.3, y + 4.0, pr, CW - 2.8, fs=4.75, ls=1.2, color="#3a3a3a", style="italic")
box(x, y, CW, yb - y + 1.0, fc="white", ec="#c9c9c9", r=1.0, z=1)
y = yb + 2.6
for i, m in enumerate(["opus", "sonnet"]):
    box(x, y, CW, 5.4, fc=COL[m], ec="none", r=1.0, z=1)
    T(x + 1.6, y + 2.7, LABEL[m], color="white", fontsize=6.0, fontweight="bold", va="center", zorder=3)
    T(x + CW - 1.4, y + 2.7, "35 answers", color="white", fontsize=5.2, va="center", ha="right", zorder=3)
    y += 6.6
para(x, y + 0.4, "Claude.ai, recommended settings; a new conversation for every case.", CW, fs=5.1)

# ---------------------------------------------------------------- 4. scoring
x = SW[3] + 1.8; CW = WW[3] - 3.6
head(x, 2.5, 4, "Scoring", "against the expert identification")
y = para(x, 10.6, "Rock name: agreement at three nested levels of the IUGS classification (Le Maitre et al. 2002).", CW)
lv = [("Exact name", "the 35 dataset names"), ("IUGS root name", "qualifiers removed, synonyms merged"),
      ("Compositional group", "IUGS field-classification groups")]
y += 0.8
for i, (a_, b_) in enumerate(lv):
    c_ = ["#2b2b2b", "#5f5f5f", "#8f8f8f"][i]; ind = i * 2.2
    box(x + ind, y, CW - 2 * ind, 6.6, fc=c_, ec="none", r=0.9, z=1)
    T(x + ind + 1.3, y + 1.0, a_, color="white", fontsize=5.6, fontweight="bold", zorder=3)
    T(x + ind + 1.3, y + 3.75, b_, color="white", fontsize=4.8, zorder=3)
    y += 7.6
y = para(x, y + 0.2, "Separately: grain-size setting (plutonic, hypabyssal, volcanic).", CW, fs=5.1)
y += 2.6
y = para(x, y, "Minerals: listed set compared with the expert record.", CW, fs=5.2)
y += 0.6
for a_, b_ in [("Recall", "share of the expert mineral list found"),
               ("Precision", "share of listed minerals present in the list or groundmass record")]:
    T(x + 1.0, y, a_, fontsize=5.1, fontweight="bold")
    y = para(x + 12.0, y, b_, CW - 12.0, fs=5.0, ls=1.18) + 0.8
y = para(x + 1.0, y, "with F1, Jaccard index, most abundant mineral (Top-1) and exact set.", CW - 1.0, fs=5.0)
y += 2.6
T(x, y, "Statistics", fontsize=5.2, fontweight="bold")
para(x, y + 3.0, "Wilson 95% intervals for proportions; percentile bootstrap over cases (10,000 resamples) "
                 "for mean scores; exact McNemar test for paired model comparisons.", CW, fs=5.0)
save(fig, "Fig_workflow")

