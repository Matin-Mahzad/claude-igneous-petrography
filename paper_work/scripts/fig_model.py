"""Figure: how a thin-section triplet reaches the model (documented image tokenization) and patch footprints."""
from figstyle import *
import numpy as np
from PIL import Image
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon, ConnectionPatch
from casedata import STUDY

FWm, FHm = 183.0, 81.0
fig = plt.figure(figsize=(FWm * MM, FHm * MM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, FWm); ax.set_ylim(FHm, 0); ax.axis("off")
RR = fig.canvas.get_renderer()

def box(x, y, w, h, fc="#f6f6f6", ec="#d6d6d6", r=1.4, lw=0.5, z=0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z))
def T(x, y, s, **k):
    k.setdefault("fontsize", 5.4); k.setdefault("color", INK); k.setdefault("va", "top"); k.setdefault("ha", "left")
    return ax.text(x, y, s, **k)
def arrow(x0, y0, x1, y1, c="#9a9a9a", lw=0.9):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color=c, lw=lw,
                                                       shrinkA=0, shrinkB=0), zorder=5)
def plab(x, y, s): T(x, y, s, fontsize=8, fontweight="bold")

P = 28
CASE = "case_25"
def load(k): return np.asarray(Image.open(STUDY / "blind_study" / "cases" / CASE / f"{CASE}_img{k}.jpg").convert("RGB"))
I = [load(k) for k in (1, 2, 3)]
H, W = I[1].shape[:2]; NX, NY = -(-W // P), -(-H // P)          # 46 x 37
UM = 500 / 138.5                                                  # µm per pixel from the burnt-in 500-µm bar

# ------------------------------------------------------------------ a: patch grid on one image
plab(0.5, 1.0, "a")
T(5.0, 1.6, "One photomicrograph → visual tokens", fontsize=6.4, fontweight="bold")
iw = 56.0; ih = iw * H / W; ix, iy = 2.0, 7.5
ax.imshow(I[1], extent=(ix, ix + iw, iy + ih, iy), interpolation="lanczos", zorder=1)
s = iw / W
for gx in range(1, NX):
    ax.plot([ix + gx * P * s] * 2, [iy, iy + ih], color="white", lw=0.18, alpha=0.75, zorder=2)
for gy in range(1, NY):
    ax.plot([ix, ix + iw], [iy + gy * P * s] * 2, color="white", lw=0.18, alpha=0.75, zorder=2)
# highlighted window (5 x 4 patches) and zoom
c0, r0, nc, nr = 20, 12, 5, 4
hx, hy = ix + c0 * P * s, iy + r0 * P * s
ax.add_patch(Rectangle((hx, hy), nc * P * s, nr * P * s, fc="none", ec="#ffd21f", lw=0.9, zorder=3))
zx, zy, zw = 2.0, iy + ih + 3.0, 25.0; zh = zw * nr / nc
crop = I[1][r0 * P:(r0 + nr) * P, c0 * P:(c0 + nc) * P]
ax.imshow(crop, extent=(zx, zx + zw, zy + zh, zy), interpolation="nearest", zorder=1)
for gx in range(nc + 1):
    ax.plot([zx + gx * zw / nc] * 2, [zy, zy + zh], color="white", lw=0.5, zorder=2)
for gy in range(nr + 1):
    ax.plot([zx, zx + zw], [zy + gy * zh / nr] * 2, color="white", lw=0.5, zorder=2)
ax.add_patch(Rectangle((zx, zy), zw, zh, fc="none", ec="#ffd21f", lw=0.9, zorder=3))
for (ax0, ay0), (bx0, by0) in (((hx, hy + nr * P * s), (zx, zy)), ((hx + nc * P * s, hy + nr * P * s), (zx + zw, zy))):
    ax.plot([ax0, bx0], [ay0, by0], color="#ffd21f", lw=0.5, zorder=3)
tx = zx + zw + 2.0
T(tx, zy + 0.2, "1 patch = 28 × 28 pixels", fontsize=5.4, fontweight="bold")
T(tx, zy + 2.9, f"≈ {P * UM:.0f} × {P * UM:.0f} µm of thin section\n(500-µm scale bar = 139 px)", fontsize=5.1, color=INK2, linespacing=1.2)
T(tx, zy + 8.6, f"{W} × {H} px → {NX} × {NY} patches", fontsize=5.1, color=INK2)
T(tx, zy + 11.3, f"= {NX * NY:,} visual tokens per image", fontsize=5.4, fontweight="bold")
T(tx, zy + 14.4, "XPL 0°, biotite granite (case 25)", fontsize=4.9, color=INK3)

# ------------------------------------------------------------------ b: one context window
plab(62.0, 1.0, "b")
T(66.5, 1.6, "One conversation per case", fontsize=6.4, fontweight="bold")
bx, by, bw = 63.0, 7.5, 60.0
box(bx, by, bw, 49.0, fc="#f6f6f6", ec="#d6d6d6", r=1.6)
T(bx + 1.8, by + 1.4, "Input context (user turn)", fontsize=5.4, fontweight="bold", color=INK2)
views = ["PPL", "XPL 0°", "XPL 45°"]
ry = by + 5.6
for k in range(3):
    small = np.asarray(Image.fromarray(I[k]).resize((NX, NY), Image.BOX))
    mw = 10.0; mh = mw * NY / NX
    ax.imshow(small, extent=(bx + 1.8, bx + 1.8 + mw, ry + mh, ry), interpolation="nearest", zorder=2)
    T(bx + 1.8 + mw + 1.6, ry + 0.1, f"img{k + 1} · {views[k]}", fontsize=5.3, fontweight="bold")
    T(bx + 1.8 + mw + 1.6, ry + 2.7, f"{NX * NY:,} visual tokens", fontsize=5.0, color=INK2)
    # flattened token strip (raster order of the first patches)
    flat = small.reshape(-1, 3)
    sx, sy, sq = bx + 1.8 + mw + 1.6, ry + 5.2, 1.25
    for j in range(26):
        ax.add_patch(Rectangle((sx + j * (sq + 0.25), sy), sq, sq, fc=flat[j + NX * 18] / 255, ec="none", zorder=2))
    T(sx + 26 * (sq + 0.25) + 0.3, sy + sq / 2, "…", fontsize=6, va="center", color=INK2)
    ry += mh + 3.4
# prompt block
pbw = bw - 3.6
for j in range(26):
    ax.add_patch(Rectangle((bx + 1.8 + 11.6 + j * 1.5, ry + 1.0), 1.25, 1.25, fc="#c9c9c9", ec="none", zorder=2))
T(bx + 1.8, ry + 0.2, "Prompt", fontsize=5.3, fontweight="bold")
T(bx + 1.8, ry + 2.8, "fixed instructions, 8 mineral classes,\n35 candidate names", fontsize=5.0, color=INK2, linespacing=1.15)
arrow(bx + bw + 0.4, by + 24.5, bx + bw + 5.0, by + 24.5)

# ------------------------------------------------------------------ c: model and answer
plab(127.5, 1.0, "c")
T(132.0, 1.6, "Model and structured answer", fontsize=6.4, fontweight="bold")
mx, mw_ = 129.0, 52.0
box(mx, 7.5, mw_, 25.5, fc="white", ec="#bdbdbd", r=1.6)
for i, m in enumerate(["opus", "sonnet"]):
    box(mx + 1.6 + i * 25.0, 9.2, 23.4, 4.6, fc=COL[m], ec="none", r=0.9, z=1)
    T(mx + 1.6 + i * 25.0 + 11.7, 11.5, LABEL[m].replace("Claude ", ""), color="white", fontsize=5.8, fontweight="bold",
      ha="center", va="center", zorder=3)
facts = [("Input", "text and images in one context"), ("Context window", "1,000,000 tokens"),
         ("Maximum output", "128,000 tokens"), ("Image input", "≤ 2,576 px edge, ≤ 4,784 tokens"),
         ("Architecture", "not publicly disclosed")]
fy = 15.6
for a_, b_ in facts:
    T(mx + 1.8, fy, a_, fontsize=5.0, color=INK3)
    T(mx + 19.0, fy, b_, fontsize=5.0, color=INK)
    fy += 3.25
arrow(mx + mw_ / 2, 33.4, mx + mw_ / 2, 37.2)
ans = {"opus": "alkali feldspar, quartz, plagioclase, mica", "sonnet": "quartz, alkali feldspar, plagioclase, mica"}
ay = 37.8
for m in ("opus", "sonnet"):
    box(mx, ay, mw_, 7.4, fc="white", ec=COL[m], r=1.2, lw=0.8)
    T(mx + 1.6, ay + 1.1, LABEL[m], fontsize=4.9, color=INK2, fontweight="bold")
    T(mx + 1.6, ay + 3.5, f"Minerals: {ans[m]}\nRock name: biotite granite", fontsize=5.0, color=INK, linespacing=1.15)
    ay += 8.6
from casedata import species_mode
T(mx, ay + 0.1, "Expert record: " + species_mode(CASE).replace(", plag", ",\nplag") + "; biotite granite", fontsize=4.8, color=INK2, linespacing=1.18)

# ------------------------------------------------------------------ d: patch footprint across the 35 cases
dy = 62.0
ax.plot([63.0, 181.0], [dy - 2.6, dy - 2.6], color="#e2e2e2", lw=0.5)
plab(62.0, dy - 1.0, "d")
T(66.5, dy - 0.4, "Thin-section area covered by one visual token", fontsize=6.4, fontweight="bold")
groups = [(P * 500 / 138.5, "1280 × 1024 px, 500-µm bar", "not resized", 26, "field 4.6 × 3.7 mm"),
          (P * 200 / 112.5, "1280 × 1024 px, 200-µm bar", "not resized", 5, "field 2.3 × 1.8 mm"),
          (P * 200 / 356 / (2358 / 4908), "4908 × 3264 px, 200-µm bar", "resized to 2358 × 1568 px", 4,
           "field 2.8 × 1.8 mm")]
K = 0.105
base = dy + 16.0
for j, (um, lab, rs, n, fld) in enumerate(groups):
    gx = 63.0 + j * 40.0; side = um * K
    ax.add_patch(Rectangle((gx + (10.6 - side) / 2, base - side), side, side, fc="#d9d9d9", ec=INK2, lw=0.6, zorder=2))
    tx = gx + 12.2
    T(tx, dy + 4.0, f"≈ {um:.0f} × {um:.0f} µm", fontsize=5.6, fontweight="bold")
    T(tx, dy + 6.9, f"{n} cases; {fld}", fontsize=4.8, color=INK)
    T(tx, dy + 9.5, lab + "\n" + rs, fontsize=4.8, color=INK2, linespacing=1.18)
save(fig, "Fig_model_input")
