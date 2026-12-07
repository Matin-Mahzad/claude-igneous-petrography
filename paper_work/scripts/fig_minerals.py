"""Figure: mineral identification against the expert record."""
from figstyle import *
import numpy as np, pandas as pd
from matplotlib.patches import Rectangle

S = load_summary(); D = load_cases()
PM = pd.read_excel(WORK / "analysis" / "analysis.xlsx", sheet_name="PerMineral")
ORDER = ["quartz", "alkali feldspar", "plagioclase", "feldspathoid", "mica", "amphibole", "pyroxene", "olivine"]
LBL = {"quartz": "Quartz (Q)", "alkali feldspar": "Alkali feldspar (A)", "plagioclase": "Plagioclase (P)",
       "feldspathoid": "Feldspathoid (F)", "mica": "Mica", "amphibole": "Amphibole", "pyroxene": "Pyroxene",
       "olivine": "Olivine"}

fig = plt.figure(figsize=(W2, 84 * MM))
gsl = fig.add_gridspec(1, 2, left=0.115, right=0.6, top=0.83, bottom=0.12, wspace=0.08)
NEG = "#9e9e9e"
for k, m in enumerate(["opus", "sonnet"]):
    ax = fig.add_subplot(gsl[0, k])
    d = PM[PM.model == m].set_index("mineral").loc[ORDER]
    y = np.arange(len(ORDER))
    for i, (mn, r) in enumerate(d.iterrows()):
        h = 0.62
        ax.barh(i, -r.FN, height=h, color=NEG, ec="white", lw=0.8)
        ax.barh(i, r.TP, height=h, color=COL[m], ec="white", lw=0.8)
        ax.barh(i, r.groundmass, left=r.TP, height=h, color=TINT[m], ec="white", lw=0.8)
        if r.unrecorded:
            ax.barh(i, r.unrecorded - 0.25, left=r.TP + r.groundmass + 0.125, height=h - 0.14, color="white", ec=COL[m], lw=0.8)
        tot = r.TP + r.groundmass + r.unrecorded
        rec = r.TP / (r.TP + r.FN)
        ax.text(tot + 0.6, i, f"{r.TP:.0f}/{r.TP + r.FN:.0f}", fontsize=5.2, va="center", color=INK2)
    ax.axvline(0, color=INK, lw=0.6)
    ax.set_xlim(-6, 37); ax.set_ylim(len(ORDER) - 0.5, -0.5)
    ax.set_xticks([-5, 0, 10, 20, 30]); ax.set_xticklabels(["5", "0", "10", "20", "30"])
    ax.set_yticks(y); ax.set_yticklabels([LBL[o] for o in ORDER] if k == 0 else [])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.xaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.set_title(LABEL[m], fontsize=6.5, color=COL[m], fontweight="bold", pad=3)
    ax.axhline(3.5, color=AXIS, lw=0.4, ls="-")
fig.text(0.357, 0.045, "← missed      Number of cases      listed by the model →", ha="center", fontsize=6, color=INK)
# legend for a
lga = fig.add_axes([0.115, 0.905, 0.485, 0.05]); lga.axis("off"); lga.set_xlim(0, 1); lga.set_ylim(0, 1)
rr = fig.canvas.get_renderer(); WL = lga.get_window_extent(rr).width; x = 0
for kw, t in ((dict(fc="#555555", ec="none"), "in expert mineral list"),
              (dict(fc="#c8c8c8", ec="none"), "in expert groundmass record"),
              (dict(fc="white", ec="#555555", lw=0.8), "not recorded"),
              (dict(fc=NEG, ec="none"), "missed")):
    lga.add_patch(Rectangle((x, 0.28), 0.022, 0.44, **kw))
    t = lga.text(x + 0.03, 0.5, t, fontsize=5.6, va="center", color=INK2)
    x += 0.03 + t.get_window_extent(rr).width / WL + 0.035
fig.text(0.02, 0.93, "a", fontsize=8, fontweight="bold")

# ---------------- b: set metrics
axb = fig.add_axes([0.69, 0.56, 0.3, 0.33])
MET = [("recall", "Recall"), ("precision", "Precision"), ("F1", "F1"), ("jaccard", "Jaccard")]
for j, m in enumerate(["opus", "sonnet"]):
    for i, (k, lab) in enumerate(MET):
        v = S["models"][m][k]; yi = i + (-0.16 if j == 0 else 0.16)
        axb.plot([v["lo"], v["hi"]], [yi, yi], color=COL[m], lw=1.1, solid_capstyle="round")
        axb.plot(v["mean"], yi, "o", ms=4.6, mfc=COL[m], mec="white", mew=0.7)
        axb.text(v["hi"] + 0.015, yi, f"{v['mean']:.2f}", fontsize=5.0, va="center", color=INK2)
for j, m in enumerate(["opus", "sonnet"]):
    for i, (k, lab) in enumerate([("top1", "Top-1 mineral"), ("exact_set", "Exact set")]):
        v = S["models"][m][k]; yi = len(MET) + i + (-0.16 if j == 0 else 0.16)
        axb.plot([v["lo"], v["hi"]], [yi, yi], color=COL[m], lw=1.1, solid_capstyle="round")
        axb.plot(v["p"], yi, "o", ms=4.6, mfc=COL[m], mec="white", mew=0.7)
        axb.text(v["hi"] + 0.015, yi, f"{v['p']:.2f}", fontsize=5.0, va="center", color=INK2)
labs = [l for _, l in MET] + ["Top-1 mineral", "Exact set"]
axb.set_yticks(range(len(labs))); axb.set_yticklabels(labs, fontsize=5.8)
axb.set_ylim(len(labs) - 0.5, -0.6); axb.set_xlim(0, 1.08); axb.set_xticks([0, 0.25, 0.5, 0.75, 1])
axb.axhline(3.5, color=AXIS, lw=0.4)
axb.xaxis.grid(True, color=GRID, lw=0.5); axb.set_axisbelow(True); axb.tick_params(axis="y", length=0)
axb.spines["left"].set_visible(False)
axb.set_xlabel("Score (mean over 35 cases, 95% CI)", fontsize=6, labelpad=1.5)
fig.text(0.6, 0.93, "b", fontsize=8, fontweight="bold")
for j, m in enumerate(["opus", "sonnet"]):
    axb.plot([], [], "o", ms=4, mfc=COL[m], mec="white", label=LABEL[m])
axb.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2, fontsize=5.4, handletextpad=0.2, columnspacing=0.8)

# ---------------- c: list length minus truth size
axc = fig.add_axes([0.69, 0.12, 0.3, 0.3])
bins = np.arange(-2, 4)
for j, m in enumerate(["opus", "sonnet"]):
    d = D[D.model == m]; diff = (d.n_listed - d.n_truth).values
    cnt = [(diff == b).sum() for b in bins]
    axc.bar(bins + (-0.19 if j == 0 else 0.19), cnt, width=0.36, color=COL[m], ec="white", lw=0.6)
    for b, c in zip(bins, cnt):
        if c: axc.text(b + (-0.19 if j == 0 else 0.19), c + 0.3, str(c), ha="center", va="bottom", fontsize=4.9, color=INK2)
axc.set_xticks(bins); axc.set_xticklabels([f"{b:+d}" if b else "0" for b in bins])
axc.set_xlabel("Minerals listed − minerals in expert list", fontsize=6, labelpad=1.5)
axc.set_ylabel("Cases", fontsize=6); axc.set_ylim(0, 22)
axc.yaxis.grid(True, color=GRID, lw=0.5); axc.set_axisbelow(True)
mo, ms_, mt = S["models"]["opus"]["mean_listed"], S["models"]["sonnet"]["mean_listed"], S["models"]["opus"]["mean_truth"]
axc.text(0.98, 0.95, f"mean listed: Opus {mo:.2f}, Sonnet {ms_:.2f}\nmean in expert list: {mt:.2f}",
         transform=axc.transAxes, ha="right", va="top", fontsize=5.2, color=INK2, linespacing=1.2)
fig.text(0.6, 0.45, "c", fontsize=8, fontweight="bold")
save(fig, "Fig_minerals")
