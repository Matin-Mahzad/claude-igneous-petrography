"""Figure: published results on the same Nanjing dataset, by protocol, with chance level and chance-corrected score.
Sources (verified against the PDFs): Zeng et al. 2026, Minerals 16:937 (Tables 3-4, Sect. 4.3, group-level analysis);
Wei et al. 2026, Sci. Rep.; Yan 2026, arXiv 2610.24546."""
from figstyle import *
import numpy as np

S = load_summary()
O, Sn = S["models"]["opus"], S["models"]["sonnet"]
CH = S["chance"]
G = "#6b6b6b"
US = "one unseen section per type"
ROWS = [
    ("Rock identity", None),
    ("Zeng et al. 2026", "4 CNNs", "supervised", "image-level 8:1:1", "108 lithologies", 1 / 108, (87.12, 96.21), G),
    ("Zeng et al. 2026", "4 CNNs", "supervised", "thin-section-wise, 3-fold", "100 lithologies", 1 / 100, (50.37, 58.20), G),
    ("Zeng et al. 2026", "InceptionV3", "supervised", "thin-section-wise, 3-fold", "3 rock families (pooled)", 1 / 3, (85.57, 85.57), G),
    ("Zeng et al. 2026", "CN-CLIP (best)", "contrastive fine-tuning", "image-level 8:1:1", "10 candidate names", 1 / 10, (77.74, 77.74), G),
    ("Zeng et al. 2026", "CN-CLIP (best)", "contrastive fine-tuning", "image-level 8:1:1", "4 candidate names", 1 / 4, (90.57, 90.57), G),
    ("Wei et al. 2026", "HFANet", "supervised", "image-level 70:15:15", "6 igneous groups", 1 / 6, (91.49, 91.49), G),
    ("Yan 2026", "XPP", "self-supervised + 1 shot", "cross-slide", "5-way episodes", 1 / 5, (89.32, 89.32), G),
    ("This study", "Claude Opus 5.5", "none", US, "35 names", CH["L1_exact"], (100 * O["L1_exact"]["p"],) * 2, OPUS),
    ("This study", "Claude Sonnet 5.5", "none", US, "35 names", CH["L1_exact"], (100 * Sn["L1_exact"]["p"],) * 2, SONNET),
    ("This study", "Claude Opus 5.5", "none", US, "IUGS group (from 35 names)", CH["L3_group"], (100 * O["L3_group"]["p"],) * 2, OPUS),
    ("This study", "Claude Sonnet 5.5", "none", US, "IUGS group (from 35 names)", CH["L3_group"], (100 * Sn["L3_group"]["p"],) * 2, SONNET),
    ("Major mineral (most abundant)", None),
    ("Zeng et al. 2026", "CN-CLIP (best)", "contrastive fine-tuning", "image-level 8:1:1", "10 candidate minerals", 1 / 10, (40.09, 40.09), G),
    ("Zeng et al. 2026", "CN-CLIP (best)", "contrastive fine-tuning", "image-level 8:1:1", "4 candidate minerals", 1 / 4, (66.51, 66.51), G),
    ("This study", "Claude Opus 5.5", "none", US, "8 mineral classes", 1 / 8, (100 * O["top1"]["p"],) * 2, OPUS),
    ("This study", "Claude Sonnet 5.5", "none", US, "8 mineral classes", 1 / 8, (100 * Sn["top1"]["p"],) * 2, SONNET),
]

FWm = 183.0; RHm = 4.3; HEAD = 9.0
FHm = HEAD + len(ROWS) * RHm + 8.5
fig = plt.figure(figsize=(FWm * MM, FHm * MM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, FWm); ax.set_ylim(FHm, 0); ax.axis("off")
COLS = [(0.5, "Study"), (19.5, "Method"), (40.5, "Training on these data"), (66.0, "Evaluation split"),
        (93.5, "Task (candidates)")]
PX0, PX1 = 124.0, 160.0
def px(v): return PX0 + (PX1 - PX0) * v / 100
AX_ = 170.5; CX = 178.0
def T(x, y, s, **k):
    k.setdefault("fontsize", 5.2); k.setdefault("color", INK); k.setdefault("va", "center"); k.setdefault("ha", "left")
    return ax.text(x, y, s, **k)
for x, h in COLS: T(x, 4.4, h, fontsize=5.4, fontweight="bold")
T((PX0 + PX1) / 2, 4.4, "Chance → accuracy", fontsize=5.4, fontweight="bold", ha="center")
T(AX_, 2.9, "Accuracy", fontsize=5.4, fontweight="bold", ha="right")
T(AX_, 5.6, "(%)", fontsize=5.4, fontweight="bold", ha="right")
T(CX, 2.9, "Chance-", fontsize=5.4, fontweight="bold", ha="center")
T(CX, 5.6, "corrected", fontsize=5.4, fontweight="bold", ha="center")
ax.plot([0.5, FWm - 0.5], [7.6, 7.6], color=INK, lw=0.6)
y = HEAD; gridtop = y
for r in ROWS:
    if r[1] is None:
        T(0.5, y + RHm / 2, r[0], fontsize=5.6, fontweight="bold")
        y += RHm; continue
    st, meth, trn, split, task, ch, (lo, hi), c = r
    yc = y + RHm / 2; ours = st == "This study"
    if ours:
        ax.add_patch(plt.Rectangle((0, y + 0.25), FWm, RHm - 0.5, fc="#f3f3f3", ec="none", zorder=0))
    for (x, _), s in zip(COLS, (st, meth, trn, split, task)):
        T(x, yc, s, color=INK if ours else INK2, fontweight="bold" if (ours and x == 19.5) else "normal")
    ax.plot([px(100 * ch), px(lo)], [yc, yc], color=c, lw=0.7, alpha=0.55, zorder=2)
    ax.plot(px(100 * ch), yc, marker="|", ms=4.0, mew=0.8, color="#8a8a8a", zorder=3)
    if hi > lo:
        ax.plot([px(lo), px(hi)], [yc, yc], color=c, lw=2.8, solid_capstyle="round", zorder=3)
        T(AX_, yc, f"{lo:.1f}–{hi:.1f}", ha="right", color=INK2)
    else:
        ax.plot(px(lo), yc, "o", ms=3.8, mfc=c, mec="white", mew=0.5, zorder=4)
        T(AX_, yc, f"{lo:.1f}", ha="right", color=INK if ours else INK2, fontweight="bold" if ours else "normal")
    cc = lambda a: (a / 100 - ch) / (1 - ch)
    cs = f"{cc(lo):.2f}" if hi == lo else f"{cc(lo):.2f}–{cc(hi):.2f}"
    T(CX, yc, cs, ha="center", color=INK if ours else INK2, fontweight="bold" if ours else "normal")
    y += RHm
for v in (0, 25, 50, 75, 100):
    ax.plot([px(v)] * 2, [gridtop, y], color=GRID, lw=0.5, zorder=0)
    T(px(v), y + 1.7, str(v), fontsize=5.0, ha="center", color=INK2)
ax.plot([0.5, FWm - 0.5], [y + 0.1, y + 0.1], color=AXIS, lw=0.4)
ly = y + 5.6
ax.plot(0.9, ly, marker="|", ms=4.0, mew=0.8, color="#8a8a8a")
T(2.2, ly, "chance level under uniform guessing;  chance-corrected score = (accuracy − chance) / (1 − chance).  "
           "Image-level splits can place views of one thin section in both training and test sets.", fontsize=5.0, color=INK2)
save(fig, "Fig_baselines")
