"""Build the single manuscript file paper_work/manuscript/manuscript.docx from scripts/manuscript_src.md.

Figures and tables are placed where the source marks them (!fig / !table), captions use Word's Caption style with
SEQ fields, headings use Heading 1/2, citations are numbered in order of first appearance.
Usage: python -I build_manuscript.py <paper_root>"""
import io, re, sys
from pathlib import Path
import pandas as pd
from PIL import Image
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(sys.argv[1]); WORK = ROOT / "paper_work"; MS = WORK / "manuscript"; FIG = WORK / "figures"; TAB = WORK / "tables"
sys.path.insert(0, str(Path(__file__).parent))
from iugs_map import GROUPS
SRC = (Path(__file__).parent / "manuscript_src.md").read_text(encoding="utf-8")

AUTHOR = "Matin Mahzad"
AFFIL = "University of Tehran, Tehran, Iran"
CORR = "Correspondence: matinmahzad@yahoo.com; ORCID: 0009-0000-9346-8451"
REPO = "https://github.com/Matin-Mahzad/claude-igneous-petrography"

REFS = {
    "lemaitre": "Le Maitre, R. W. et al. (eds) *Igneous Rocks: A Classification and Glossary of Terms. Recommendations of the International Union of Geological Sciences Subcommission on the Systematics of Igneous Rocks* 2nd edn (Cambridge Univ. Press, 2002).",
    "nesse": "Nesse, W. D. *Introduction to Optical Mineralogy* 4th edn (Oxford Univ. Press, 2012).",
    "tang": "Tang, D. G., Milliken, K. L. & Spikes, K. T. Machine learning for point counting and segmentation of arenite in thin section. *Mar. Pet. Geol.* **120**, 104518 (2020).",
    "azzam": "Azzam, F., Blaise, T. & Brigaud, B. Automated petrographic image analysis by supervised and unsupervised machine learning methods. *Sedimentologika* **2** (2024). https://doi.org/10.57035/journals/sdk.2024.e22.1594",
    "polat2021a": "Polat, Ö., Polat, A. & Ekici, T. Automatic classification of volcanic rocks from thin section images using transfer learning networks. *Neural Comput. Appl.* **33**, 11531–11540 (2021).",
    "polat2021b": "Polat, Ö., Polat, A. & Ekici, T. Classification of plutonic rock types using thin section images with deep transfer learning. *Turk. J. Earth Sci.* **30**, 551–560 (2021).",
    "su2020": "Su, C., Xu, S., Zhu, K. & Zhang, X. Rock classification in petrographic thin section images based on concatenated convolutional neural networks. *Earth Sci. Inform.* **13**, 1477–1484 (2020).",
    "mendes": "Mendes Júnior, P. R. et al. Rock-type classification: a (critical) machine-learning perspective. *Comput. Geosci.* **193**, 105730 (2024).",
    "zheng2024": "Zheng, D. et al. Explainable deep learning for automatic rock classification. *Comput. Geosci.* **184**, 105511 (2024).",
    "lai2020data": "Lai, W., Jiang, J., Qiu, J., Yu, J. & Hu, X. Photomicrograph dataset of rocks for petrology teaching in Nanjing University (version 1). *Science Data Bank* https://doi.org/10.11922/sciencedb.j00001.00097 (2020).",
    "lai2020desc": "Lai, W., Jiang, J., Qiu, J., Yu, J. & Hu, X. A photomicrograph dataset of rocks for petrology teaching at Nanjing University. *China Sci. Data* **5** (2020).",
    "zeng": "Zeng, T. et al. Petrographic identification from small-sample thin-section images using a fine-tuned vision-language contrastive learning model. *Minerals* **16**, 937 (2026).",
    "wei": "Wei, P. et al. A hybrid local-global feature attention network for thin section rock image classification. *Sci. Rep.* https://doi.org/10.1038/s41598-026-36669-x (2026).",
    "yan": "Yan, B. Cross-polarization pairing for label-free few-shot rock thin-section classification. Preprint at https://arxiv.org/abs/2610.24546 (2026).",
    "wang2025a": "Wang, M. et al. Rock thin section image classification in low data scenarios using few-shot learning. *Comput. Geosci.* **203**, 105962 (2025).",
    "radford": "Radford, A. et al. Learning transferable visual models from natural language supervision. In *Proc. 38th International Conference on Machine Learning* 8748–8763 (PMLR, 2021).",
    "luo": "Luo, X. et al. ThinGPT: describing sedimentary rock thin section images with a multimodal large language model. *Pet. Sci.* **22**, 5020–5033 (2025).",
    "atolagbe": "Atolagbe, J. & Koeshidayatullah, A. Vision-language models for automated carbonate petrography and depositional environment interpretation. *Artif. Intell. Geosci.* **7**, 100230 (2026).",
    "dangi": "Dangi, D. B., Dangi, B. B. & Steinbock, O. Evaluation of GPT-4o and GPT-4o-mini's vision capabilities for compositional analysis from dried solution drops. *ACS Omega* **10**, 18955–18959 (2025).",
    "anthropicvision": "Anthropic. Vision. *Claude API documentation* https://platform.claude.com/docs/en/build-with-claude/vision (2026).",
    "anthropicmodels": "Anthropic. Models overview. *Claude API documentation* https://platform.claude.com/docs (2026).",
    "dosovitskiy": "Dosovitskiy, A. et al. An image is worth 16x16 words: transformers for image recognition at scale. In *International Conference on Learning Representations* (2021).",
    "rohrbach": "Rohrbach, A., Hendricks, L. A., Burns, K., Darrell, T. & Saenko, K. Object hallucination in image captioning. In *Proc. 2018 Conference on Empirical Methods in Natural Language Processing* 4035–4045 (2018).",
    "wilson": "Wilson, E. B. Probable inference, the law of succession, and statistical inference. *J. Am. Stat. Assoc.* **22**, 209–212 (1927).",
    "efron": "Efron, B. & Tibshirani, R. J. *An Introduction to the Bootstrap* (Chapman & Hall, 1993).",
    "mcnemar": "McNemar, Q. Note on the sampling error of the difference between correlated proportions or percentages. *Psychometrika* **12**, 153–157 (1947).",
    "wilcoxon": "Wilcoxon, F. Individual comparisons by ranking methods. *Biometrics Bull.* **1**, 80–83 (1945).",
    "numpy": "Harris, C. R. et al. Array programming with NumPy. *Nature* **585**, 357–362 (2020).",
    "pandas": "McKinney, W. Data structures for statistical computing in Python. In *Proc. 9th Python in Science Conference* 56–61 (2010).",
    "scipy": "Virtanen, P. et al. SciPy 1.0: fundamental algorithms for scientific computing in Python. *Nat. Methods* **17**, 261–272 (2020).",
    "matplotlib": "Hunter, J. D. Matplotlib: a 2D graphics environment. *Comput. Sci. Eng.* **9**, 90–95 (2007).",
}

# ------------------------------------------------------------ citation numbering (order of first appearance)
order = []
for grp in re.findall(r"\[(@[^\]]+)\]", SRC):
    for k in re.findall(r"@([\w]+)", grp):
        if k not in order: order.append(k)
missing = [k for k in order if k not in REFS]; unused = [k for k in REFS if k not in order]
assert not missing, missing
NUM = {k: i + 1 for i, k in enumerate(order)}
def compress(ns):
    ns = sorted(set(ns)); out = []; i = 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1: j += 1
        out.append(f"{ns[i]}–{ns[j]}" if j - i >= 2 else ",".join(map(str, ns[i:j + 1])))
        i = j + 1
    return ",".join(out)
TXT = re.sub(r"\s*\[(@[^\]]+)\]", lambda m: "^{" + compress(NUM[k] for k in re.findall(r"@([\w]+)", m.group(1))) + "}", SRC)

# ------------------------------------------------------------ document and styles
SERIF, SANS = "Palatino Linotype", "Arial"
BLACK = RGBColor(0, 0, 0)
d = Document()
sec = d.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.5); sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.3)
TEXT_W = 16.0  # cm

def font(style, name=SERIF, size=10.5, bold=None, italic=None):
    f = style.font; f.name = name; f.size = Pt(size); f.color.rgb = BLACK
    if bold is not None: f.bold = bold
    if italic is not None: f.italic = italic
    rf = style.element.get_or_add_rPr().find(qn("w:rFonts"))
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"): rf.attrib.pop(qn(a), None)
    rf.set(qn("w:eastAsia"), name); rf.set(qn("w:cs"), name)
def para(style, before=0, after=6, line=1.15, align=None, keep=False, left=0, right=0, first=0, hanging=0):
    pf = style.paragraph_format
    pf.space_before = Pt(before); pf.space_after = Pt(after); pf.line_spacing = line
    if align is not None: pf.alignment = align
    pf.keep_with_next = keep; pf.left_indent = Cm(left); pf.right_indent = Cm(right)
    pf.first_line_indent = Cm(-hanging) if hanging else Cm(first)
def style(name, base="Normal"):
    S = d.styles
    if name in [s.name for s in S]: return S[name]
    s = S.add_style(name, WD_STYLE_TYPE.PARAGRAPH); s.base_style = S[base]; s.quick_style = True; return s

J, C, L = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
normal = d.styles["Normal"]; font(normal, size=10.5); para(normal, after=6, line=1.15, align=J)
title = d.styles["Title"]; font(title, size=18, bold=True); para(title, before=0, after=12, line=1.0, align=L)
ppr = title.element.get_or_add_pPr()
for b in ppr.findall(qn("w:pBdr")): ppr.remove(b)
h1 = d.styles["Heading 1"]; font(h1, size=12, bold=True, italic=False); para(h1, before=16, after=6, line=1.0, align=L, keep=True)
h2 = d.styles["Heading 2"]; font(h2, size=10.5, bold=True, italic=True); para(h2, before=10, after=4, line=1.0, align=L, keep=True)
cap = d.styles["Caption"] if "Caption" in [s.name for s in d.styles] else style("Caption")
font(cap, size=9, bold=False, italic=False); para(cap, before=4, after=12, line=1.0, align=J)
s_author = style("Author"); font(s_author, size=11, bold=True); para(s_author, after=6, line=1.0, align=L)
s_affil = style("Affiliation"); font(s_affil, size=9); para(s_affil, after=2, line=1.0, align=L)
s_abs = style("Abstract"); font(s_abs, size=10); para(s_abs, before=6, after=6, line=1.15, align=J, left=0.8, right=0.8)
s_fig = style("Figure"); para(s_fig, before=8, after=2, line=1.0, align=C, keep=True)
s_tt = style("Table Text"); font(s_tt, size=8.5); para(s_tt, after=0, line=1.0, align=L)
s_tn = style("Table Note"); font(s_tn, size=8); para(s_tn, before=2, after=12, line=1.0, align=J)
s_back = style("Back Matter"); font(s_back, size=9.5); para(s_back, after=6, line=1.1, align=J)
s_ref = style("Reference"); font(s_ref, size=9); para(s_ref, after=3, line=1.05, align=L, left=0.7, hanging=0.7)
s_ref.paragraph_format.tab_stops.add_tab_stop(Cm(0.7))

# page number in footer
fp = sec.footer.paragraphs[0]; fp.alignment = C
def field(p, instr, text="1", bold=None, size=None):
    def r(): x = p.add_run(); x.bold = bold; x.font.size = Pt(size) if size else None; return x
    a = r(); fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "begin"); a._r.append(fc)
    b = r(); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; b._r.append(it)
    c = r(); fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "separate"); c._r.append(fc)
    t = r(); t.text = text
    e = r(); fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "end"); e._r.append(fc)
field(fp, "PAGE", size=9)

# ------------------------------------------------------------ inline formatting
TOK = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|\^\{[^}]*\})")
def runs(p, text, bold=False):
    for part in TOK.split(text):
        if not part: continue
        if part.startswith("**"): r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("^{"): r = p.add_run(part[2:-1]); r.font.superscript = True
        elif part.startswith("*"): r = p.add_run(part[1:-1]); r.italic = True
        else: r = p.add_run(part)
        if bold: r.bold = True

def caption(kind, n, text):
    p = d.add_paragraph(style="Caption")
    p.add_run(f"{kind} ").bold = True; field(p, f"SEQ {kind} \\* ARABIC", str(n), bold=True); p.add_run(". ").bold = True
    runs(p, text)
    return p

# ------------------------------------------------------------ figures
FIGS = {}
def figure(stem, text):
    n = FIGS.setdefault(stem, len(FIGS) + 1)
    path = FIG / f"{stem}.png"  # original 600-dpi figure, embedded unchanged
    im = Image.open(path)
    width = TEXT_W; max_h = 20.5
    if width * im.height / im.width > max_h: width = max_h * im.width / im.height
    p = d.add_paragraph(style="Figure"); p.add_run().add_picture(str(path), width=Cm(width))
    caption("Figure", n, text)

# ------------------------------------------------------------ tables
def borders(el, tag, **sides):
    b = OxmlElement(tag)
    for side, sz in sides.items():
        e = OxmlElement(f"w:{side}")
        if sz: e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz)); e.set(qn("w:color"), "000000")
        else: e.set(qn("w:val"), "nil")
        b.append(e)
    el.append(b)
def cell_text(cell, text, bold=False, italic=False, align=L):
    cell.text = ""; p = cell.paragraphs[0]; p.style = d.styles["Table Text"]; p.alignment = align
    runs(p, text, bold=bold)
    if italic:
        for r in p.runs: r.italic = True
def make_table(header, rows, widths, groups=None, aligns=None):
    """rows: list of lists; groups: {row_index: group title} inserted as full-width italic rows before that row."""
    groups = groups or {}; aligns = aligns or [L] * len(header)
    t = d.add_table(rows=1, cols=len(header)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    tblPr = t._tbl.tblPr
    borders(tblPr, "w:tblBorders", top=12, left=0, bottom=12, right=0, insideH=0, insideV=0)
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]; cell_text(c, h, bold=True, align=aligns[i])
        borders(c._tc.get_or_add_tcPr(), "w:tcBorders", bottom=6)
    trPr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    for ri, row in enumerate(rows):
        if ri in groups:
            g = t.add_row(); m = g.cells[0].merge(g.cells[-1]); cell_text(m, groups[ri], italic=True)
            m.paragraphs[0].paragraph_format.space_before = Pt(3); m.paragraphs[0].paragraph_format.keep_with_next = True
        cells = t.add_row().cells
        for i, v in enumerate(row): cell_text(cells[i], str(v), align=aligns[i])
    for tr in t.rows:
        cs = OxmlElement("w:cantSplit"); tr._tr.get_or_add_trPr().append(cs)
    if len(t.rows) <= 25:  # short tables stay on one page
        for tr in t.rows[:-1]:
            for c in tr.cells:
                for p in c.paragraphs: p.paragraph_format.keep_with_next = True
    for i, w in enumerate(widths):
        for c in t.columns[i].cells: c.width = Cm(w)
    for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths): gc.set(qn("w:w"), str(int(w * 567)))
    return t

ABBR = {"quartz": "Qz", "alkali feldspar": "Afs", "plagioclase": "Pl", "feldspathoid": "Foid",
        "mica": "Mca", "amphibole": "Amp", "pyroxene": "Px", "olivine": "Ol"}
LEVEL = {"exact": "E", "root": "R", "group": "G", "group*": "G*", "–": "X"}
SETTING_ORDER = {"plutonic": 0, "hypabyssal": 1, "volcanic": 2}
def table_cases(text):
    df = pd.read_csv(TAB / "Table1_cases.csv", encoding="utf-8-sig").fillna("")
    gorder = {disp: i for i, (_, disp) in enumerate(GROUPS)}
    df["_g"] = df["IUGS group"].map(gorder); assert df["_g"].notna().all(), df.loc[df["_g"].isna(), "IUGS group"].tolist()
    df["_s"] = df["Setting"].map(SETTING_ORDER)
    df = df.sort_values(["_g", "_s", "Rock name (dataset)"]).reset_index(drop=True)
    rows, groups = [], {}
    for i, r in df.iterrows():
        if i == 0 or r["IUGS group"] != df.loc[i - 1, "IUGS group"]: groups[len(rows)] = r["IUGS group"]
        mins = [m.strip() for m in r["Mineral classes (expert list)"].split(",") if m.strip()]
        mins = " ".join(ABBR[m] for m in ABBR if m in mins)
        rows.append([r["Rock name (dataset)"], r["IUGS root name"], r["Setting"], mins,
                     f'{r["Opus 5.5 name"]} ({LEVEL[r["Opus level"]]})', f'{r["Sonnet 5.5 name"]} ({LEVEL[r["Sonnet level"]]})'])
    n = TABS.setdefault("cases", len(TABS) + 1)
    caption("Table", n, text).paragraph_format.keep_with_next = True
    make_table(["Rock name", "IUGS root name", "Setting", "Expert minerals", "Claude Opus 5.5", "Claude Sonnet 5.5"],
               rows, [3.1, 2.4, 1.9, 2.8, 2.9, 2.9], groups)
    p = d.add_paragraph(style="Table Note")
    runs(p, "Agreement with the expert name: E, exact; R, same IUGS root name; G, same compositional group; G*, same group in another grain-size setting; X, another group. Mineral classes: Qz, quartz; Afs, alkali feldspar; Pl, plagioclase; Foid, feldspathoid; Mca, mica; Amp, amphibole; Px, pyroxene; Ol, olivine.")
def table_performance(text):
    df = pd.read_csv(TAB / "Table2_performance.csv", encoding="utf-8-sig").fillna("")
    rows = [[re.sub(r"\bp = ", "*p* = ", str(v)) for v in r] for r in df.values.tolist()]
    first_min = next(i for i, r in enumerate(rows) if r[0].startswith("Most abundant"))
    n = TABS.setdefault("performance", len(TABS) + 1)
    caption("Table", n, text).paragraph_format.keep_with_next = True
    make_table(["Measure", "Chance (%)", "Claude Opus 5.5", "Claude Sonnet 5.5", "Paired comparison"], rows,
               [3.6, 1.4, 3.4, 3.4, 4.2], {0: "Rock name", first_min: "Minerals"}, [L, C, L, L, L])
    d.add_paragraph(style="Table Note")
TABS = {}
TABLE_FN = {"cases": table_cases, "performance": table_performance}

# ------------------------------------------------------------ front matter
blocks = re.split(r"^(# .*)$", TXT, flags=re.M)
head = blocks[0]; secs = [(blocks[i][2:].strip(), blocks[i + 1]) for i in range(1, len(blocks), 2)]
d.add_paragraph(re.search(r"^% (.*)$", head, re.M).group(1), style="Title")
d.add_paragraph(AUTHOR, style="Author")
d.add_paragraph(AFFIL, style="Affiliation")
p = d.add_paragraph(CORR, style="Affiliation"); p.paragraph_format.space_after = Pt(10)

BACK = {"Data availability", "Code availability", "Acknowledgements", "Author contributions", "Competing interests"}
for name, body in secs:
    paras = [b.strip() for b in re.split(r"\n\s*\n", body) if b.strip()]
    if name == "Abstract":
        for b in paras:
            p = d.add_paragraph(style="Abstract")
            if b.startswith("Keywords:"): p.add_run("Keywords: ").bold = True; runs(p, b[len("Keywords:"):].strip())
            else: p.add_run("Abstract: ").bold = True; runs(p, b)
        continue
    if name in BACK:
        p = d.add_paragraph(style="Back Matter"); p.add_run(name + ". ").bold = True; runs(p, " ".join(paras))
        continue
    d.add_paragraph(name, style="Heading 1")
    for b in paras:
        if b.startswith("## "): d.add_paragraph(b[3:], style="Heading 2"); continue
        if b.startswith("!fig "):
            stem, text = [x.strip() for x in b[5:].split("|", 1)]; figure(stem, text); continue
        if b.startswith("!table "):
            key, text = [x.strip() for x in b[7:].split("|", 1)]; TABLE_FN[key](text); continue
        runs(d.add_paragraph(style="Normal"), b)

# the back-matter statements follow the conclusions; put a heading-free spacer before the reference list
d.add_paragraph("References", style="Heading 1")
for k in order:
    p = d.add_paragraph(style="Reference"); p.add_run(f"{NUM[k]}.\t"); runs(p, REFS[k])

MS.mkdir(exist_ok=True)
d.save(MS / "manuscript.docx")

# ------------------------------------------------------------ checks
fig_refs = sorted({int(n) for m in re.findall(r"Fig\. (\d+)", SRC) for n in [m]})
assert fig_refs == list(range(1, len(FIGS) + 1)), (fig_refs, FIGS)
first_ref = [int(m) for m in re.findall(r"Fig\. (\d+)", SRC)]
assert list(dict.fromkeys(first_ref)) == list(range(1, len(FIGS) + 1)), ("figures cited out of order", list(dict.fromkeys(first_ref)))
assert [int(x) for x in dict.fromkeys(re.findall(r"Table (\d+)", SRC))] == list(range(1, len(TABS) + 1)), "tables cited out of order"
words = lambda t: len(re.findall(r"[A-Za-z0-9][\w.%–-]*", re.sub(r"\[@[^\]]+\]|^!.*$", "", t, flags=re.M)))
part = lambda a, b: SRC.split(a, 1)[1].split(b, 1)[0]
print(f"figures {len(FIGS)}, tables {len(TABS)}, refs {len(order)} (unused: {unused})")
print(f"abstract {words(part('# Abstract', 'Keywords:'))} words; main text {words(part('# 1. Introduction', '# Data availability'))} words")
