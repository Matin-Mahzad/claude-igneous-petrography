"""Case-level display helpers: images, species-level modes, groundmass translations."""
import re
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image
from figstyle import STUDY

MAN = pd.read_excel(STUDY / "master_manifest.xlsx", sheet_name="Manifest").drop_duplicates("case_id").set_index("case_id")
MMAP = pd.read_excel(STUDY / "master_manifest.xlsx", sheet_name="MineralMap").set_index("mineral_cn")["mineral_en"].to_dict()

MATRIX_EN = {
    "case_01": "fine-grained feldspar–pyroxene groundmass 15%",
    "case_02": "cryptocrystalline groundmass 75%",
    "case_06": "nepheline-bearing cryptocrystalline groundmass 80%",
    "case_07": "plagioclase–pyroxene cryptocrystalline to glassy groundmass 70%",
    "case_13": "cryptocrystalline to glassy groundmass 80%",
    "case_16": "feldspar–quartz cryptocrystalline groundmass 90%",
    "case_18": "mafic–plagioclase cryptocrystalline groundmass 20%",
    "case_21": "alkali-feldspar groundmass 70%",
    "case_22": "cryptocrystalline groundmass 90%",
    "case_23": "glass 80%",
    "case_24": "cryptocrystalline groundmass 40%",
    "case_27": "cryptocrystalline groundmass 80%",
    "case_33": "feldspar–quartz cryptocrystalline groundmass 90%",
    "case_34": "glass 85%",
    "case_35": "pyroxene–plagioclase cryptocrystalline groundmass 50%",
}

def species_mode(case):
    raw = str(MAN.loc[case, "minerals_cn_raw"])
    out = []
    for item in re.split(r"[，,]", raw):
        m = re.match(r"\s*(.+?)\s*([＞>]?)\s*([\d.]+)%", item)
        if not m: continue
        nm = MMAP.get(m.group(1), m.group(1))
        out.append(f"{nm} {'>' if m.group(2) else ''}{m.group(3)}%")
    return ", ".join(out)

def case_image(case, k, width=1000, aspect=1.25):
    """k = 1 (PPL), 2 (XPL 0°), 3 (XPL 45°). Crops wider frames to `aspect` keeping the right edge
    (where the burnt-in scale bar sits) and resizes."""
    p = STUDY / "blind_study" / "cases" / case / f"{case}_img{k}.jpg"
    im = Image.open(p).convert("RGB")
    w, h = im.size
    if w / h > aspect + 1e-3:
        nw = int(round(h * aspect)); im = im.crop((w - nw, 0, w, h))
    im = im.resize((width, int(round(width / aspect))), Image.LANCZOS)
    return np.asarray(im)

def source_frame(name, width=600, aspect=1.25):
    im = Image.open(STUDY / "igneous_images" / name).convert("RGB")
    w, h = im.size
    if w / h > aspect + 1e-3:
        nw = int(round(h * aspect)); im = im.crop((w - nw, 0, w, h))
    return np.asarray(im.resize((width, int(round(width / aspect))), Image.LANCZOS))
