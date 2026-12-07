"""Figure: name-level confusion as a dot matrix ordered by IUGS compositional group."""
from figstyle import *
import numpy as np
from matplotlib.patches import Rectangle
from iugs_map import VOCAB, GROUPS

D = load_cases()
SET_ORD = {"plutonic": 0, "hypabyssal": 1, "volcanic": 2}
G_ORD = {g: i for i, (g, _) in enumerate(GROUPS)}
names = sorted(VOCAB, key=lambda n: (G_ORD[VOCAB[n][1]], SET_ORD[VOCAB[n][2]], n))
idx = {n: i for i, n in enumerate(names)}
N = len(names)

fig = plt.figure(figsize=(W2, 168 * MM))
ax = fig.add_axes([0.27, 0.2, 0.62, 0.62 * 183 / 168])
ax.set_xlim(-0.5, N - 0.5); ax.set_ylim(N - 0.5, -0.5); ax.set_aspect("equal")

# group blocks
blocks = []
for g, lab in GROUPS:
    mem = [i for i, n in enumerate(names) if VOCAB[n][1] == g]
    blocks.append((g, lab, min(mem), max(mem)))
for k, (g, lab, a, b) in enumerate(blocks):
    ax.add_patch(Rectangle((a - 0.5, a - 0.5), b - a + 1, b - a + 1, fc="#efefef",
                           ec="none", zorder=0))
# root-equivalent cells
for i, n in enumerate(names):
    for j, m in enumerate(names):
        if i != j and VOCAB[n][0] == VOCAB[m][0]:
            ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fc="none", ec="#7d7d7d", lw=0.5, ls=(0, (1.2, 1.2)), zorder=1))
for i in range(N):
    ax.add_patch(Rectangle((i - 0.5, i - 0.5), 1, 1, fc="white", ec=AXIS, lw=0.4, zorder=1))
# light grid
for k in range(N + 1):
    ax.axhline(k - 0.5, color="#ececec", lw=0.25, zorder=0.5); ax.axvline(k - 0.5, color="#ececec", lw=0.25, zorder=0.5)
for g, lab, a, b in blocks:
    for v in (a - 0.5, b + 0.5):
        ax.axhline(v, color="#c9c9c9", lw=0.4, zorder=0.6); ax.axvline(v, color="#c9c9c9", lw=0.4, zorder=0.6)

for m, dx in (("opus", -0.2), ("sonnet", 0.2)):
    d = D[D.model == m]
    for _, r in d.iterrows():
        ax.plot(idx[r.answer] + dx, idx[r.truth], "o", ms=3.6, mfc=COL[m], mec="white", mew=0.4, zorder=3)

ax.set_xticks(range(N)); ax.set_yticks(range(N))
ax.set_xticklabels(names, rotation=90, fontsize=5.4); ax.set_yticklabels(names, fontsize=5.4)
ax.xaxis.tick_bottom(); ax.tick_params(length=0, pad=1.5)
for s in ax.spines.values(): s.set_visible(False)
ax.set_xlabel("Rock name given by the model", fontsize=6.5, labelpad=4)
ax.set_ylabel("Rock name in the dataset (expert identification)", fontsize=6.5, labelpad=4)

# group brackets on the left (outside tick labels) and top
inv = ax.transData
for g, lab, a, b in blocks:
    ax.plot([N - 0.1, N - 0.1], [a - 0.4, b + 0.4], color=INK2, lw=0.6, clip_on=False)
    ax.text(N + 0.4, (a + b) / 2, lab, fontsize=5.4, va="center", ha="left", color=INK2, clip_on=False)
ax.text(N + 0.4, -0.9, "IUGS compositional group", fontsize=5.6, color=INK, fontweight="bold", ha="left")

# legend (measured spacing)
lg = fig.add_axes([0.27, 0.905, 0.62, 0.05]); lg.axis("off"); lg.set_xlim(0, 1); lg.set_ylim(0, 1)
rr = fig.canvas.get_renderer(); W = lg.get_window_extent(rr).width
def adv(t): return t.get_window_extent(rr).width / W + 0.035
x, yr = 0.0, 0.78
for c, t in ((OPUS, "Claude Opus 5.5 (left in cell)"), (SONNET, "Claude Sonnet 5.5 (right in cell)")):
    lg.plot(x + 0.008, yr, "o", ms=4.2, mfc=c, mec="white", mew=0.4)
    x += 0.022 + adv(lg.text(x + 0.02, yr, t, fontsize=5.8, va="center", color=INK2))
x, yr = 0.0, 0.22
for kw, t in ((dict(fc="white", ec=AXIS, lw=0.5), "exact name (diagonal)"),
              (dict(fc="none", ec="#7d7d7d", lw=0.6, ls=(0, (1.2, 1.2))), "IUGS-equivalent name"),
              (dict(fc="#efefef", ec="none"), "same IUGS group")):
    lg.add_patch(Rectangle((x, yr - 0.17), 0.018, 0.34, **kw))
    x += 0.026 + adv(lg.text(x + 0.026, yr, t, fontsize=5.8, va="center", color=INK2))
save(fig, "Fig_confusion")
