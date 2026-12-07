"""Figure: identification accuracy across the IUGS hierarchy, error anatomy, paired outcomes."""
from figstyle import *
import numpy as np
from matplotlib.patches import Rectangle

S = load_summary(); D = load_cases()
LV = [("L1_exact", "Exact\nrock name"), ("L2_root", "IUGS\nroot name"),
      ("L3_group", "IUGS\ncompositional group"), ("setting_ok", "Grain-size\nsetting")]

fig = plt.figure(figsize=(W2, 72 * MM))
gs = fig.add_gridspec(2, 2, width_ratios=[0.92, 1.18], height_ratios=[1, 1], wspace=0.36, hspace=0.95,
                      left=0.06, right=0.985, top=0.93, bottom=0.12)
ax = fig.add_subplot(gs[:, 0])

# ---------------- a: accuracy with Wilson CI and chance
x = np.arange(len(LV)); off = 0.15
for i, (k, _) in enumerate(LV):
    c = S["chance"][k]
    ax.plot([i - 0.36, i + 0.36], [c * 100] * 2, color=INK3, lw=0.9, solid_capstyle="butt", zorder=1)
    ax.text(i, c * 100 + 1.6, f"{c*100:.0f}%", fontsize=5.2, color=INK3, ha="center", va="bottom")
for j, m in enumerate(["opus", "sonnet"]):
    for i, (k, _) in enumerate(LV):
        v = S["models"][m][k]; xi = i + (-off if j == 0 else off)
        ax.plot([xi, xi], [v["lo"] * 100, v["hi"] * 100], color=COL[m], lw=1.1, solid_capstyle="round", zorder=2)
        ax.plot(xi, v["p"] * 100, "o", ms=5.2, mfc=COL[m], mec="white", mew=0.8, zorder=3)
        ax.text(xi + (-0.06 if j == 0 else 0.06), v["p"] * 100, f"{v['k']}", fontsize=5.3, color=INK2,
                ha="right" if j == 0 else "left", va="center")
ax.set_xticks(x); ax.set_xticklabels([l for _, l in LV], fontsize=6)
ax.set_xlim(-0.55, len(LV) - 0.45); ax.set_ylim(0, 100)
ax.set_ylabel("Cases identified correctly (%)")
ax.yaxis.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
ax.tick_params(axis="x", length=0)
for j, m in enumerate(["opus", "sonnet"]):
    ax.plot([], [], "o", ms=5, mfc=COL[m], mec="white", label=LABEL[m])
ax.plot([], [], color=INK3, lw=0.9, label="Chance level (uniform over 35 names)")
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 1.02), fontsize=5.8, handlelength=1.2, labelspacing=0.4)
panel_label(ax, "a", x=-0.13, y=1.0)

# ---------------- b: error anatomy
axb = fig.add_subplot(gs[0, 1])
CATS = ["correct", "same root name", "same group, other grain size", "same group, other root", "other compositional group"]
CLAB = ["Exact name", "IUGS-equivalent\nname", "Same group,\nother grain size", "Same group,\nadjacent root", "Different\ngroup"]
GREYS = ["#2b2b2b", "#5f5f5f", "#8f8f8f", "#bdbdbd", "#e6e6e6"]
for r, m in enumerate(["opus", "sonnet"]):
    cnt = D[D.model == m].error_type.value_counts()
    left = 0
    for c, g in zip(CATS, GREYS):
        n = int(cnt.get(c, 0))
        if n == 0: continue
        axb.barh(r, n, left=left, height=0.5, color=g, edgecolor="white", lw=1.0)
        axb.text(left + n / 2, r, str(n), ha="center", va="center", fontsize=5.8,
                 color="white" if g in GREYS[:3] else INK)
        left += n
axb.set_yticks([])
for r, m in enumerate(["opus", "sonnet"]):
    axb.text(0, r - 0.33, LABEL[m], color=COL[m], fontsize=6, fontweight="bold", ha="left", va="bottom")
axb.set_ylim(1.45, -0.75); axb.set_xlim(0, 35); axb.set_xticks([0, 5, 10, 15, 20, 25, 30, 35])
axb.set_xlabel("Number of cases", labelpad=1.5)
axb.spines["left"].set_visible(False); axb.tick_params(axis="y", length=0)
swatch_row(axb, [("Exact name", GREYS[0]), ("IUGS-equivalent name", GREYS[1]), ("Same group, other grain size", GREYS[2])], y=1.2, fs=5.4)
swatch_row(axb, [("Same group, adjacent root", GREYS[3]), ("Different compositional group", GREYS[4], AXIS)], y=1.08, fs=5.4)
panel_label(axb, "b", x=-0.03, y=1.15)

# ---------------- c: paired outcomes per level
axc = fig.add_subplot(gs[1, 1])
P = S["paired"]
PC = [("both", "Both correct", "#4a4a4a"), ("opus_only", "Opus only", OPUS),
      ("sonnet_only", "Sonnet only", SONNET), ("neither", "Neither", "#dcdcdc")]
for r, (k, lab) in enumerate(LV):
    left = 0
    for key, _, col in PC:
        n = P[k][key]
        if n: axc.barh(r, n, left=left, height=0.56, color=col, edgecolor="white", lw=1.0)
        if n >= 2: axc.text(left + n / 2, r, str(n), ha="center", va="center", fontsize=5.5,
                            color=INK if key == "neither" else "white")
        left += n
    p = P[k]["p_exact"]
    axc.text(35.6, r, f"p = {p:.3f}" if p < 0.999 else "p = 1.00", va="center", ha="left", fontsize=5.5, color=INK2)
axc.set_yticks(range(len(LV))); axc.set_yticklabels([l.replace("\n", " ") for _, l in LV], fontsize=5.8)
axc.invert_yaxis(); axc.set_xlim(0, 35); axc.set_xticks([0, 5, 10, 15, 20, 25, 30, 35])
axc.set_xlabel("Number of cases (paired)", labelpad=1.5)
axc.spines["left"].set_visible(False); axc.tick_params(axis="y", length=0)
axc.text(1.005, 1.04, "exact\nMcNemar", transform=axc.transAxes, fontsize=5, color=INK3, ha="left", va="bottom", linespacing=0.9)
swatch_row(axc, [(lab, col) for _, lab, col in PC], y=1.1, fs=5.4)
panel_label(axc, "c", x=-0.03, y=1.05)
save(fig, "Fig_accuracy_hierarchy")
