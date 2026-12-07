#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_manifest.py - build master_manifest.xlsx from the igneous thin-section workbook.

    python3 -I build_manifest.py SOURCE.xlsx [--out master_manifest.xlsx]

Output sheets: Manifest, RockTypes, MineralMap, Excluded, Checks.  The script only reads SOURCE.xlsx and
writes the one output workbook; it never touches, copies or renames an image.

Ground rules implemented here
  * Every Chinese string, thin-section ID and photo name that ends up in the output flows from the source file
    through code.  The only hand-typed Chinese strings are the expected header row and the KEYS of
    MINERAL_MAP / ROCK_EN; the script raises AssertionError unless every source label has an entry AND every
    dict key exists in the source (typo guard, both directions).
  * All cells are read as text (pandas dtype=str, keep_default_na=False).  Only leading/trailing whitespace is
    stripped; nothing is normalised, fixed, filled down or dropped.  Unicode normalisation (NFKC) is used ONLY
    to read the numeric value of a percentage (full-width digits / percent sign).
  * Photo names are found with a regex built from the IDs of column B ("<known ID>-<digits>") - never by
    splitting at line breaks - and the cell must be fully consumed by such tokens (anything left over is flagged).
  * Nothing is hard-coded about the data: counts, row numbers and lists are computed.
"""
import argparse
import os
import platform
import random
import re
import sys
import unicodedata
from collections import Counter, OrderedDict, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# ======================================================================================================
# SETTINGS (from the task brief)
# ======================================================================================================
PPL_SUFFIX = "-1"
XPL0_SUFFIX = "-2"
XPL45_SUFFIX = "-5"
VIEWS = OrderedDict([("PPL", PPL_SUFFIX), ("XPL_0", XPL0_SUFFIX), ("XPL_45", XPL45_SUFFIX)])  # img1, img2, img3
SEED = 42
SHEET_NAME = "Sheet1"
HEADER_ROWS = 3          # rows 1-3 are the (merged) header rows; data is expected from row 4 (verified below)
N_COLS = 8               # columns A-H; only A-F are used for decisions (G and H are never used)

CLASSES8 = ["plagioclase", "alkali feldspar", "quartz", "mica", "pyroxene", "amphibole", "olivine", "feldspathoid"]
OUT_OF_SCOPE = "OUT_OF_SCOPE"
AMBIGUOUS = "AMBIGUOUS"

# Column order of the source sheet (A-H) and the header text expected in row 2 (typo guard: asserted).
FIELDS = ["xuhao", "id", "klass", "rock", "photos", "minerals", "accessory", "matrix"]
EXPECTED_HEADERS = ["序号", "薄片原始编号", "所属岩类", "岩石定名", "照片编号",
                    "造岩显晶或斑晶矿物及含量估计", "副矿物", "基质类型及含量估计"]

# ======================================================================================================
# MINERAL MAP: Chinese label (column F, name part) -> (standard English name, class, note)
# class = one of the 8 classes, OUT_OF_SCOPE, or AMBIGUOUS.  If unsure: AMBIGUOUS.
# ======================================================================================================
MINERAL_MAP = {
    "斜长石": ("plagioclase", "plagioclase", "plagioclase feldspar"),
    "碱性长石": ("alkali feldspar", "alkali feldspar", "alkali feldspar"),
    "石英": ("quartz", "quartz", ""),
    "黑云母": ("biotite", "mica", "mica group"),
    "角闪石": ("amphibole", "amphibole", "group-level label; the group name fixes the class"),
    "辉石": ("pyroxene", "pyroxene", "group-level label; the group name fixes the class"),
    "橄榄石": ("olivine", "olivine", ""),
    "单斜辉石": ("clinopyroxene", "pyroxene", "pyroxene group"),
    "紫苏辉石": ("hypersthene", "pyroxene", "orthopyroxene series"),
    "正长石": ("orthoclase", "alkali feldspar", "K-feldspar"),
    "霞石": ("nepheline", "feldspathoid", ""),
    "霓辉石": ("aegirine-augite", "pyroxene", "sodic clinopyroxene"),
    "透长石": ("sanidine", "alkali feldspar", "K-feldspar"),
    "斜方辉石": ("orthopyroxene", "pyroxene", "pyroxene group"),
    "金云母": ("phlogopite", "mica", "mica group"),
    "绿泥石化辉石": ("chlorite-altered pyroxene", AMBIGUOUS, "altered mineral (pyroxene replaced by chlorite)"),
    "方钠石": ("sodalite", "feldspathoid", ""),
    "钠铁闪石": ("arfvedsonite", "amphibole", "sodic amphibole"),
    "黝方石": ("nosean", "feldspathoid", "sodalite-group feldspathoid"),
    "霓石": ("aegirine", "pyroxene", "sodic pyroxene"),
    "白云母": ("muscovite", "mica", "mica group"),
    "钛辉石": ("titanaugite", "pyroxene", "Ti-rich clinopyroxene"),
    "钛铁矿": ("ilmenite", OUT_OF_SCOPE, "opaque mineral (answer-format option 'opaque')"),
    "云母": ("mica", "mica", "group-level label; the group name fixes the class"),
    "长石": ("feldspar", AMBIGUOUS, "generic feldspar: plagioclase vs alkali feldspar not fixed"),
    "碱性长石充填的假白榴石": ("pseudoleucite (alkali-feldspar-filled)", AMBIGUOUS, "pseudomorph after leucite"),
    "方解石": ("calcite", OUT_OF_SCOPE, "carbonate"),
    "磷灰石": ("apatite", OUT_OF_SCOPE, "apatite"),
}

# ======================================================================================================
# ROCK NAME TRANSLATION: Chinese rock name (column D) -> (English name, "high" | "needs_review")
# ======================================================================================================
ROCK_EN = {
    "二辉橄榄岩": ("lherzolite", "high"),
    "玻基橄辉岩": ("glassy olivine pyroxenite", "needs_review"),
    "金伯利岩": ("kimberlite", "high"),
    "苏长辉长岩": ("gabbronorite", "needs_review"),
    "辉绿岩": ("diabase", "high"),
    "斜长岩": ("anorthosite", "high"),
    "橄榄粒玄岩": ("olivine dolerite", "needs_review"),
    "拉斑玄武岩": ("tholeiitic basalt", "high"),
    "细碧岩": ("spilite", "high"),
    "石英闪长岩": ("quartz diorite", "high"),
    "辉石二长斑岩": ("pyroxene monzonite porphyry", "needs_review"),
    "方钠霓辉正长岩": ("sodalite aegirine-augite syenite", "needs_review"),
    "角闪安山岩": ("hornblende andesite", "high"),
    "粗安岩": ("trachyandesite", "high"),
    "粗面岩": ("trachyte", "high"),
    "花岗闪长岩": ("granodiorite", "high"),
    "花岗岩": ("granite", "high"),
    "黑云母花岗岩": ("biotite granite", "high"),
    "花岗斑岩": ("granite porphyry", "high"),
    "流纹岩": ("rhyolite", "high"),
    "珍珠岩": ("perlite", "high"),
    "英安岩": ("dacite", "high"),
    "霞石正长岩": ("nepheline syenite", "high"),
    "黝方石响岩": ("nosean phonolite", "needs_review"),
    "霞石岩": ("nephelinite", "high"),
    "闪斜煌岩": ("spessartite", "high"),
    "白云母花岗岩": ("muscovite granite", "high"),
    "伟晶岩": ("pegmatite", "high"),
    "纯橄岩": ("dunite", "high"),
    "辉石橄榄岩": ("pyroxene peridotite", "needs_review"),
    "钛辉石岩": ("titanaugite pyroxenite", "needs_review"),
    "橄榄玄武岩": ("olivine basalt", "high"),
    "石英二长岩": ("quartz monzonite", "high"),
    "正长岩": ("syenite", "high"),
    "球粒流纹岩": ("spherulitic rhyolite", "high"),
    "假白榴石响岩": ("pseudoleucite phonolite", "needs_review"),
    "云煌岩": ("minette", "high"),
    "紫苏花岗岩": ("charnockite", "needs_review"),
    "方解石碳酸岩": ("calcite carbonatite", "high"),
}

# ======================================================================================================
# Output layout
# ======================================================================================================
MANIFEST_COLS = ["case_id", "image_alias", "view", "original_photo_id", "file_extension", "thin_section_id",
                 "rock_name_cn", "rock_name_en", "rock_name_en_check", "minerals_cn_raw", "minerals_en_ordered",
                 "minerals_en_with_pct", "minerals_order_known", "source_excel_row", "source_xuhao"]
ROCKTYPES_COLS = ["rock_name_cn", "rock_name_en", "fill_status", "case_id", "chosen_thin_section_id",
                  "n_thin_sections_available", "n_thin_sections_clean", "minerals_en_ordered",
                  "image_alias_1", "image_alias_2", "image_alias_3"]
MINERALMAP_COLS = ["mineral_cn", "mineral_en", "class", "class_note", "n_items", "n_thin_sections"]
EXCLUDED_COLS = ["source_xuhao", "source_excel_row", "thin_section_id", "rock_name_cn", "status", "reason_code",
                 "detail"]
CHECKS_COLS = ["check_id", "kind", "check", "status", "detail"]

# ======================================================================================================
# Data classes
# ======================================================================================================
@dataclass
class Item:
    raw: str
    status: str                       # ok | no_pct | no_label | empty | unparsed
    label: Optional[str] = None
    pct_raw: Optional[str] = None
    bound: str = ""
    value: Optional[Decimal] = None


@dataclass
class Section:
    excel_row: int
    xuhao: int
    id: str
    klass: str
    rock: str
    photos_raw: str
    photos: str
    minerals: str
    items: List[Item] = field(default_factory=list)
    tokens: List[Tuple[str, str, str]] = field(default_factory=list)      # (id, number, text)
    foreign: List[Tuple[str, str, str]] = field(default_factory=list)     # tokens whose ID is not the own ID
    residue: str = ""
    glued_lines: int = 0
    view_photo: Dict[str, str] = field(default_factory=dict)
    missing_views: List[Tuple[str, str, str]] = field(default_factory=list)
    reasons: List[Tuple[str, str]] = field(default_factory=list)
    clean: bool = False
    gt: Optional[list] = None
    gt_known: str = ""


@dataclass
class RockType:
    name: str
    sections: List[Section]
    clean: List[Section] = field(default_factory=list)
    chosen: Optional[Section] = None
    case_id: str = ""


def log(*a):
    print(*a, flush=True)


def sec_label(s: Section) -> str:
    return f"{s.xuhao}:{s.id}"


def fmt_num(d: Decimal) -> str:
    return format(d.normalize(), "f")


# ======================================================================================================
# Reading the source
# ======================================================================================================
def read_source(path):
    wb = openpyxl.load_workbook(path)                      # full mode: merged cells and hidden flags are needed
    if SHEET_NAME not in wb.sheetnames:
        raise SystemExit(f"sheet {SHEET_NAME!r} not found; sheets are {wb.sheetnames}")
    ws = wb[SHEET_NAME]
    meta = OrderedDict()
    meta["sheets"] = [(w.title, w.sheet_state, w.dimensions) for w in wb.worksheets]
    meta["hidden_sheets"] = [w.title for w in wb.worksheets if w.sheet_state != "visible"]
    meta["merged_total"] = len(ws.merged_cells.ranges)
    meta["merged_in_data"] = [str(r) for r in ws.merged_cells.ranges if r.max_row > HEADER_ROWS]
    meta["merged_header_only"] = meta["merged_total"] - len(meta["merged_in_data"])
    meta["hidden_rows"] = sorted(r for r, d in ws.row_dimensions.items() if d.hidden)
    meta["hidden_cols"] = sorted(c for c, d in ws.column_dimensions.items() if d.hidden)
    meta["max_row"], meta["max_col"] = ws.max_row, ws.max_column
    types = Counter()
    for row in ws.iter_rows(min_row=HEADER_ROWS + 1, max_col=N_COLS):
        for c in row:
            types[(c.column_letter, type(c.value).__name__)] += 1
    meta["cell_types"] = types
    meta["header_rows_text"] = [[ws.cell(row=r, column=c).value for c in range(1, ws.max_column + 1)]
                                for r in range(1, HEADER_ROWS + 1)]

    raw = pd.read_excel(path, sheet_name=SHEET_NAME, header=None, dtype=str, keep_default_na=False, na_values=[])
    if raw.shape[1] < N_COLS:
        raise SystemExit(f"expected at least {N_COLS} columns, found {raw.shape[1]}")
    meta["raw_shape"] = raw.shape

    header = [raw.iat[1, c].strip() for c in range(N_COLS)]
    if header != EXPECTED_HEADERS:
        raise AssertionError(f"row-2 headers differ from expectation:\n  found    {header}\n  expected {EXPECTED_HEADERS}")
    for r in range(HEADER_ROWS):
        if raw.iat[r, 0].strip().isdigit():
            raise AssertionError(f"Excel row {r + 1} looks like data, but {HEADER_ROWS} header rows were expected")
    if not raw.iat[HEADER_ROWS, 0].strip().isdigit():
        raise AssertionError(f"Excel row {HEADER_ROWS + 1} (first expected data row) has no numeric running number")

    sections, strip_changed, blank_counts, skipped_blank_rows, raw_by_row = [], Counter(), Counter(), [], {}
    for idx in range(HEADER_ROWS, len(raw)):
        cells = [raw.iat[idx, c] for c in range(N_COLS)]
        if all(v.strip() == "" for v in cells):
            skipped_blank_rows.append(idx + 1)
            continue
        for c, v in enumerate(cells):
            if v != v.strip():
                strip_changed[get_column_letter(c + 1)] += 1
            if v.strip() == "":
                blank_counts[get_column_letter(c + 1)] += 1
        v = [x.strip() for x in cells]
        if not v[0].isdigit():
            raise AssertionError(f"Excel row {idx + 1}: running number {v[0]!r} is not numeric")
        sections.append(Section(excel_row=idx + 1, xuhao=int(v[0]), id=v[1], klass=v[2], rock=v[3],
                                photos_raw=cells[4], photos=v[4], minerals=v[5]))
        raw_by_row[idx + 1] = cells
    meta["strip_changed"] = strip_changed
    meta["blank_counts"] = blank_counts
    meta["skipped_blank_rows"] = skipped_blank_rows
    meta["raw_by_row"] = raw_by_row
    return meta, sections


# ======================================================================================================
# Mineral parsing
# ======================================================================================================
SEPARATORS = "，、,;；\n"
OPENERS, CLOSERS = "（([［【", "）)]］】"
BOUNDS = "＞>＜<≥≤"
ITEM_RE = re.compile(r"^(?P<label>[^\d%％" + BOUNDS + r"]+?)\s*(?P<pct>(?P<bound>[" + BOUNDS + r"]?)\s*"
                     r"(?P<num>\d+(?:[.．]\d+)?)\s*[%％])$")
NAME_ONLY_RE = re.compile(r"^[^\d%％" + BOUNDS + r"]+$")
PCT_ONLY_RE = re.compile(r"^[" + BOUNDS + r"]?\s*\d+(?:[.．]\d+)?\s*[%％]$")


def split_items(text: str) -> List[str]:
    """Split a mineral list at top-level separators (， 、 , ; ； newline); brackets protect their content."""
    items, buf, depth = [], [], 0
    for ch in text:
        if ch in OPENERS:
            depth += 1
        elif ch in CLOSERS:
            depth = max(0, depth - 1)
        if ch in SEPARATORS and depth == 0:
            items.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    items.append("".join(buf))
    return [i.strip() for i in items]


def parse_item(txt: str) -> Item:
    if txt == "":
        return Item(raw=txt, status="empty")
    m = ITEM_RE.match(txt)
    if m:
        num = Decimal(unicodedata.normalize("NFKC", m.group("num")))
        return Item(raw=txt, status="ok", label=m.group("label").strip(), pct_raw=m.group("pct"),
                    bound=m.group("bound"), value=num)
    if NAME_ONLY_RE.match(txt):
        return Item(raw=txt, status="no_pct", label=txt)            # a name without any percentage
    if PCT_ONLY_RE.match(txt):
        return Item(raw=txt, status="no_label")                     # a percentage without any mineral name
    return Item(raw=txt, status="unparsed")


def parse_minerals(sections):
    for s in sections:
        s.items = [parse_item(t) for t in split_items(s.minerals)] if s.minerals else []


def assert_two_way(name, mapping, source_keys):
    src, keys = set(source_keys), set(mapping)
    missing, extra = sorted(src - keys), sorted(keys - src)
    if missing or extra:
        raise AssertionError(f"{name}: source values without an entry: {missing}; "
                             f"dict keys not found in the source: {extra}")


def describe_bad_items(items):
    by = defaultdict(list)
    for it in items:
        by[it.status].append(it.raw)
    parts = []
    if by["no_pct"]:
        parts.append("no percentage: " + " | ".join(by["no_pct"]))
    if by["no_label"]:
        parts.append("no mineral name: " + " | ".join(by["no_label"]))
    if by["empty"]:
        parts.append(f"empty item x{len(by['empty'])}")
    if by["unparsed"]:
        parts.append("unparsed: " + " | ".join(by["unparsed"]))
    return "; ".join(parts)


def ground_truth(items, mineral_map):
    """Merge items of the same class (sum), order by summed % descending, ties keep source order."""
    groups = OrderedDict()
    for idx, it in enumerate(items):
        cls = mineral_map[it.label][1]
        g = groups.setdefault(cls, {"total": Decimal(0), "first": idx, "raws": [], "bound": False})
        g["total"] += it.value
        g["raws"].append(it.pct_raw)
        g["bound"] = g["bound"] or bool(it.bound)
    ordered = sorted(groups.items(), key=lambda kv: (-kv[1]["total"], kv[1]["first"]))
    out = []
    for cls, g in ordered:
        shown = "+".join(g["raws"]) if g["bound"] else fmt_num(g["total"]) + "%"   # a bound stays a raw string
        out.append((cls, g["total"], shown))
    known = "no" if (len(items) > 1 and any(it.status != "ok" for it in items)) else "yes"
    return out, known


# ======================================================================================================
# Photo parsing
# ======================================================================================================
def analyse_photos(sections):
    ids = sorted({s.id for s in sections if s.id}, key=len, reverse=True)
    token_re = re.compile("(?P<id>" + "|".join(re.escape(i) for i in ids) + r")-(?P<num>[0-9]+)")
    for s in sections:
        s.tokens = [(m.group("id"), m.group("num"), m.group(0)) for m in token_re.finditer(s.photos)]
        s.foreign = [t for t in s.tokens if t[0] != s.id]
        s.residue = re.sub(r"[\s，、,;；]+", "", token_re.sub("", s.photos))
        s.glued_lines = sum(1 for ln in s.photos.split("\n") if len(token_re.findall(ln)) > 1)
        own = {t[2] for t in s.tokens if t[0] == s.id}
        s.view_photo, s.missing_views = {}, []
        for view, suf in VIEWS.items():
            want = s.id + suf
            if s.id and want in own:
                s.view_photo[view] = want
            else:
                s.missing_views.append((view, suf, want))
    owners = OrderedDict()                                  # photo name -> xuhao list (deterministic order)
    for s in sections:
        for t in OrderedDict.fromkeys(t[2] for t in s.tokens):
            owners.setdefault(t, []).append(s.xuhao)
    shared = OrderedDict((t, sorted(v)) for t, v in owners.items() if len(v) > 1)
    return shared


# ======================================================================================================
# Decision: clean / not clean
# ======================================================================================================
def decide(s: Section, mineral_map):
    r = []
    if not s.id:
        r.append(("blank_thin_section_id", ""))
    if not s.rock:
        r.append(("blank_rock_name", ""))
    if s.rock and s.id and s.rock not in s.id:      # column D must be contained in column B (exact substring)
        r.append(("name_id_mismatch", f"rock name (column D) '{s.rock}' is not contained in the thin-section ID "
                                      f"(column B) '{s.id}'"))
    if not s.minerals:
        r.append(("blank_minerals", ""))
    else:
        bad = [it for it in s.items if it.status != "ok"]
        if bad:
            r.append(("minerals_parse_incomplete", describe_bad_items(bad)))
        labels = list(OrderedDict.fromkeys(it.label for it in s.items if it.label))
        amb = [l for l in labels if mineral_map[l][1] == AMBIGUOUS]
        oos = [l for l in labels if mineral_map[l][1] == OUT_OF_SCOPE]
        if amb:
            r.append(("mineral_ambiguous", " | ".join(amb)))
        if oos:
            r.append(("mineral_out_of_scope", " | ".join(oos)))
    if s.foreign:
        by = OrderedDict()
        for i, n, t in s.foreign:
            by.setdefault(i, []).append(t)
        r.append(("photo_id_mismatch", "; ".join(f"not starting with own ID '{s.id}-': " + " | ".join(ts)
                                                 for i, ts in by.items())))
    if s.residue:
        r.append(("photo_cell_unparsed_text", f"text left after removing <ID>-<number> tokens: {s.residue}"))
    if s.missing_views:
        r.append(("missing_photo_suffix", " | ".join(f"{v} ({suf}): {want}" for v, suf, want in s.missing_views)))
    s.reasons = r
    s.clean = not r
    if s.clean:
        s.gt, s.gt_known = ground_truth(s.items, mineral_map)
        for cls, _, _ in s.gt:
            if cls not in CLASSES8:
                raise AssertionError(f"internal error: class {cls!r} outside the 8 classes in a clean section")


# ======================================================================================================
# Output workbook helpers
# ======================================================================================================
def expected_grid(cols, rows):
    grid = [list(cols)]
    for r in rows:
        grid.append([("" if r.get(c) is None else r.get(c)) for c in cols])
    return grid


def write_workbook(path, tables):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    base = Font(name="Arial", size=10)
    head = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    fill = PatternFill("solid", start_color="305496", end_color="305496")
    for name, (cols, rows) in tables.items():
        ws = wb.create_sheet(name)
        grid = expected_grid(cols, rows)
        widths = [len(str(c)) for c in cols]
        for i, row in enumerate(grid, start=1):
            for j, v in enumerate(row, start=1):
                if v == "":
                    cell = ws.cell(row=i, column=j)
                else:
                    cell = ws.cell(row=i, column=j, value=v)
                    if isinstance(v, str):
                        cell.data_type = "s"                    # never let text starting with '=' become a formula
                cell.font = head if i == 1 else base
                if i == 1:
                    cell.fill = fill
                    cell.alignment = Alignment(vertical="center")
                if v != "":
                    w = sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in str(v))
                    widths[j - 1] = max(widths[j - 1], w)
        for j, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(j)].width = min(max(w + 2, 10), 70)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{max(len(grid), 1)}"
    wb.save(path)


def read_back(path):
    wb = openpyxl.load_workbook(path)
    out = OrderedDict()
    for ws in wb.worksheets:
        grid = [[("" if v is None else v) for v in row] for row in ws.iter_rows(values_only=True)]
        while grid and all(v == "" for v in grid[-1]):
            grid.pop()
        out[ws.title] = grid
    return out


def compare_saved(tables, path):
    """Re-open the saved workbook and compare every cell (value and type) with the in-memory tables."""
    got = read_back(path)
    problems = []
    if list(got) != list(tables):
        problems.append(f"sheet names/order {list(got)} != {list(tables)}")
    n_cells = 0
    for name, (cols, rows) in tables.items():
        exp, act = expected_grid(cols, rows), got.get(name, [])
        if len(exp) != len(act):
            problems.append(f"{name}: {len(act)} rows read back, {len(exp)} expected")
            continue
        for i, (e, a) in enumerate(zip(exp, act), start=1):
            if len(e) != len(a):
                problems.append(f"{name} row {i}: {len(a)} columns read back, {len(e)} expected")
                continue
            for j, (x, y) in enumerate(zip(e, a), start=1):
                n_cells += 1
                if x != y or type(x) is not type(y):
                    problems.append(f"{name}!{get_column_letter(j)}{i}: wrote {x!r}, read back {y!r}")
    return problems, n_cells


# ======================================================================================================
# Main
# ======================================================================================================
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="source workbook (igneous thin-section table)")
    ap.add_argument("--out", default="master_manifest.xlsx", help="output workbook")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    # -------------------------------------------------------------------------------- read + parse
    meta, sections = read_source(args.source)
    parse_minerals(sections)
    n_sections = len(sections)

    label_items, label_sections = Counter(), defaultdict(set)
    for s in sections:
        for it in s.items:
            if it.label:
                label_items[it.label] += 1
                label_sections[it.label].add(s.xuhao)
    rock_names = list(OrderedDict.fromkeys(s.rock for s in sections if s.rock))

    # -------------------------------------------------------------------------------- inspection printout
    log("=" * 100)
    log("STEP 1 - INSPECTION")
    log("=" * 100)
    log("sheets:", meta["sheets"])
    log(f"used sheet {SHEET_NAME!r}: raw grid {meta['raw_shape']}, header rows 1-{HEADER_ROWS}, "
        f"data rows {n_sections} (Excel rows {sections[0].excel_row}-{sections[-1].excel_row})")
    log("header text A-H (row 2):", EXPECTED_HEADERS, "-> verified against the source")
    hdr = [(get_column_letter(c + 1), (meta["header_rows_text"][1][c] or ""), (meta["header_rows_text"][2][c] or ""))
           for c in range(meta["max_col"])]
    log("all columns (letter, row-2 text, row-3 text):", hdr)
    log("10 sample rows (E truncated):")
    for s0 in sections[:10]:
        ca, cb, cc_, cd, ce, cf, cg, ch_ = meta["raw_by_row"][s0.excel_row]
        log(f"  row {s0.excel_row}: A={ca!r} B={cb!r} C={cc_!r} D={cd!r} E={ce[:40]!r}...({len(ce)} chars) "
            f"F={cf!r} G={cg!r} H={ch_!r}")
    log(f"distinct rock names in column D ({len(rock_names)}):")
    cnt = Counter(s.rock for s in sections)
    for n in rock_names:
        log(f"  {n!r}: {cnt[n]} thin sections")
    log(f"distinct mineral labels in column F, name part only ({len(label_items)}):")
    for l, n in label_items.items():
        log(f"  {l!r}: {n} items in {len(label_sections[l])} thin sections")

    # -------------------------------------------------------------------------------- typo guards
    assert_two_way("MINERAL_MAP", MINERAL_MAP, label_items.keys())
    assert_two_way("ROCK_EN", ROCK_EN, rock_names)
    for k, (en, cls, note) in MINERAL_MAP.items():
        if cls not in CLASSES8 + [OUT_OF_SCOPE, AMBIGUOUS]:
            raise AssertionError(f"MINERAL_MAP[{k!r}] has invalid class {cls!r}")
    for k, (en, chk) in ROCK_EN.items():
        if chk not in ("high", "needs_review"):
            raise AssertionError(f"ROCK_EN[{k!r}] has invalid check value {chk!r}")

    # -------------------------------------------------------------------------------- photos + decisions
    shared = analyse_photos(sections)
    for s in sections:
        decide(s, MINERAL_MAP)

    # -------------------------------------------------------------------------------- rock types, selection
    rock_types = OrderedDict()
    for s in sections:
        if s.rock:
            rock_types.setdefault(s.rock, RockType(s.rock, [])).sections.append(s)
    for rt in rock_types.values():
        rt.clean = [s for s in rt.sections if s.clean]
        rt.chosen = min(rt.clean, key=lambda s: s.xuhao) if rt.clean else None   # lowest numeric xuhao
    filled = [rt for rt in rock_types.values() if rt.chosen]
    base_order = sorted(filled, key=lambda rt: rt.chosen.xuhao)                   # deterministic order, then shuffled
    shuffled = list(base_order)
    random.Random(SEED).shuffle(shuffled)
    for i, rt in enumerate(shuffled, start=1):
        rt.case_id = f"case_{i:02d}"
    case_rank = {rt.case_id: rt for rt in filled}

    # -------------------------------------------------------------------------------- Manifest, RockTypes
    manifest = []
    for case_id in sorted(case_rank):
        rt = case_rank[case_id]
        s = rt.chosen
        en, chk = ROCK_EN[rt.name]
        for k, (view, suf) in enumerate(VIEWS.items(), start=1):
            manifest.append(OrderedDict(
                case_id=case_id, image_alias=f"{case_id}_img{k}", view=view, original_photo_id=s.view_photo[view],
                file_extension=None, thin_section_id=s.id, rock_name_cn=rt.name, rock_name_en=en,
                rock_name_en_check=chk, minerals_cn_raw=s.minerals,
                minerals_en_ordered="; ".join(c for c, _, _ in s.gt),
                minerals_en_with_pct="; ".join(f"{c} {p}" for c, _, p in s.gt),
                minerals_order_known=s.gt_known, source_excel_row=s.excel_row, source_xuhao=s.xuhao))

    rocktype_rows = []
    for rt in rock_types.values():
        en, chk = ROCK_EN[rt.name]
        row = OrderedDict(rock_name_cn=rt.name, rock_name_en=en,
                          fill_status="filled" if rt.chosen else "no_clean_section",
                          case_id=rt.case_id or None, chosen_thin_section_id=rt.chosen.id if rt.chosen else None,
                          n_thin_sections_available=len(rt.sections), n_thin_sections_clean=len(rt.clean),
                          minerals_en_ordered="; ".join(c for c, _, _ in rt.chosen.gt) if rt.chosen else None,
                          image_alias_1=None, image_alias_2=None, image_alias_3=None)
        if rt.chosen:
            for k in (1, 2, 3):
                row[f"image_alias_{k}"] = f"{rt.case_id}_img{k}"
        rocktype_rows.append(row)

    # -------------------------------------------------------------------------------- MineralMap
    order_key = {c: i for i, c in enumerate(CLASSES8 + [OUT_OF_SCOPE, AMBIGUOUS])}
    first_seen = {l: i for i, l in enumerate(label_items)}
    mineralmap_rows = []
    for l in sorted(label_items, key=lambda l: (order_key[MINERAL_MAP[l][1]], first_seen[l])):
        en, cls, note = MINERAL_MAP[l]
        mineralmap_rows.append(OrderedDict(mineral_cn=l, mineral_en=en, **{"class": cls}, class_note=note or None,
                                           n_items=label_items[l], n_thin_sections=len(label_sections[l])))

    # -------------------------------------------------------------------------------- Excluded
    excluded = []
    chosen_ids = {rt.chosen.xuhao for rt in filled}
    for s in sections:
        base = OrderedDict(source_xuhao=s.xuhao, source_excel_row=s.excel_row, thin_section_id=s.id,
                           rock_name_cn=s.rock or None)
        if not s.clean:
            for code, detail in s.reasons:
                excluded.append(OrderedDict(base, status="not_clean", reason_code=code, detail=detail or None))
        elif s.xuhao not in chosen_ids:
            ch = rock_types[s.rock].chosen
            excluded.append(OrderedDict(base, status="clean_not_chosen", reason_code="clean_not_chosen",
                                        detail=f"rock type already filled by thin section {ch.id} (xuhao {ch.xuhao}, "
                                               f"lowest xuhao among clean sections)"))

    # -------------------------------------------------------------------------------- anomaly scan (records)
    anomalies = OrderedDict()                       # tag -> (title, text); shown as records A01, A02, ... in Checks

    def add_anom(tag, title, text):
        anomalies[tag] = (title, text)

    a = [s for s in sections if s.rock and s.id and s.rock not in s.id]
    add_anom("rock_vs_id", "rock name (col D) is not contained in the ID text (col B)",
             "; ".join(f"{sec_label(s)} (D={s.rock})" for s in a) or "none")
    multi = []
    for rt in rock_types.values():
        stems = list(OrderedDict.fromkeys(re.sub(r"[0-9]+$", "", s.id) for s in rt.sections))
        if len(stems) > 1:
            multi.append(f"{rt.name}: ID groups {' | '.join(stems)} (xuhao {','.join(str(s.xuhao) for s in rt.sections)})")
    add_anom("multi_group", "one rock name (col D) found under more than one ID group", "; ".join(multi) or "none")
    ws_cells = [s for s in sections if s.photos_raw != s.photos]
    add_anom("photo_ws", "photo cells with leading/trailing whitespace or blank lines (stripped)",
             "; ".join(f"{sec_label(s)} (leading {s.photos_raw[:len(s.photos_raw) - len(s.photos_raw.lstrip())]!r}, "
                       f"trailing {s.photos_raw[len(s.photos_raw.rstrip()):]!r})" for s in ws_cells) or "none")
    gl = [s for s in sections if s.glued_lines]
    add_anom("glued", "photo cells with several photo names on one line (glued, no line break)",
             "; ".join(f"{sec_label(s)} ({s.glued_lines} line(s))" for s in gl) or "none")
    num_pat = {s.xuhao: tuple(sorted(int(n) for _, n, _ in s.tokens)) for s in sections}
    modal = Counter(num_pat.values()).most_common(1)[0][0] if num_pat else ()
    dev = [s for s in sections if num_pat[s.xuhao] != modal]
    add_anom("numbering", f"photo numbering differs from the most common pattern {list(modal)}",
             "; ".join(f"{sec_label(s)} -> {list(num_pat[s.xuhao])}" for s in dev) or "none")
    fo = [s for s in sections if s.foreign]
    add_anom("foreign", "photo cell lists photo names of another thin section (photo_id_mismatch)",
             "; ".join(f"{sec_label(s)} lists {len(s.foreign)} name(s) of "
                       f"{' | '.join(OrderedDict.fromkeys(t[0] for t in s.foreign))}" for s in fo) or "none")
    sh_secs = sorted({x for v in shared.values() for x in v})
    add_anom("shared", "photo names appearing under more than one thin section",
             (f"{len(shared)} photo name(s) under xuhao {sh_secs}: "
              + " | ".join(list(shared)[:12]) + (f" | ... (+{len(shared) - 12} more)" if len(shared) > 12 else ""))
             if shared else "none")
    res = [s for s in sections if s.residue]
    add_anom("residue", "photo cells with text that is not a <known ID>-<number> token",
             "; ".join(f"{sec_label(s)}: {s.residue}" for s in res) or "none")
    bl = [s for s in sections if not s.minerals]
    add_anom("blank_f", "blank column F", "; ".join(sec_label(s) for s in bl) or "none")
    inc = [s for s in sections if s.minerals and any(it.status != "ok" for it in s.items)]
    add_anom("incomplete_f", "column F with items lacking a mineral name or a percentage",
             "; ".join(f"{sec_label(s)}: raw={s.minerals!r} -> {describe_bad_items([i for i in s.items if i.status != 'ok'])}"
                       for s in inc) or "none")
    sep_cells = defaultdict(list)
    for s in sections:
        for ch in SEPARATORS.replace("\n", ""):
            if ch in s.minerals:
                sep_cells[ch].append(s.xuhao)
    add_anom("separators", "separators used in column F (number of cells; xuhao listed for all but the commonest)",
             "; ".join(f"{ch!r}: {len(v)} cell(s)" + ("" if len(v) == max(len(x) for x in sep_cells.values())
                                                        else f" (xuhao {v})") for ch, v in sep_cells.items()) or "none")
    bnd = [s for s in sections if any(it.bound for it in s.items)]
    add_anom("bounds", "bound symbols inside a percentage (value kept raw, number used for ordering only)",
             "; ".join(f"{sec_label(s)}: {s.minerals}" for s in bnd) or "none")
    nd = []
    for s in sections:
        if s.minerals and s.items and all(it.status == "ok" for it in s.items):
            vals = [it.value for it in s.items]
            if vals != sorted(vals, reverse=True):
                nd.append(s)
    add_anom("src_order", "source order of column F is not descending (classes are re-ordered by summed percentage here)",
             "; ".join(f"{sec_label(s)}: {s.minerals}" for s in nd) or "none")

    def nfkc_key(x):
        return re.sub(r"\s+", "", unicodedata.normalize("NFKC", x))
    near = []
    for what, vals in (("rock names", rock_names), ("mineral labels", list(label_items))):
        g = defaultdict(list)
        for v in vals:
            g[nfkc_key(v)].append(v)
        near += [f"{what}: {' | '.join(v)}" for v in g.values() if len(v) > 1]
    add_anom("near_dup", "rock names / mineral labels that differ only by width or whitespace", "; ".join(near) or "none")
    cc = Counter(s.klass for s in sections)
    add_anom("col_c", "column C (not used) distinct values", "; ".join(f"{k!r}: {v}" for k, v in cc.items()))
    aid = {tag: f"A{i:02d}" for i, tag in enumerate(anomalies, start=1)}

    # -------------------------------------------------------------------------------- Checks
    checks = {}

    def chk(cid, kind, text, status, detail=""):
        checks[cid] = OrderedDict(check_id=cid, kind=kind, check=text, status=status, detail=detail or None)

    n_rt, n_f = len(rock_types), len(filled)
    n_clean = sum(s.clean for s in sections)

    # independent re-read of the source with openpyxl (the main pipeline used pandas)
    src_ws = openpyxl.load_workbook(args.source)[SHEET_NAME]

    def cs(r, c):
        v = src_ws.cell(row=r, column=c).value
        return "" if v is None else str(v).strip()
    data_rows = [r for r in range(HEADER_ROWS + 1, src_ws.max_row + 1) if any(cs(r, c) for c in range(1, N_COLS + 1))]
    src_ids = {cs(r, 2) for r in data_rows}
    src_rocks = {cs(r, 4) for r in data_rows if cs(r, 4)}

    # V01 counts
    ok = (len(rocktype_rows) == n_rt and len(src_rocks) == n_rt
          and sum(1 for r in rocktype_rows if r["fill_status"] == "filled") == n_f
          and len({m["case_id"] for m in manifest}) == n_f)
    chk("V01", "validation", "number of rock types and number filled (computed)", "PASS" if ok else "FAIL",
        f"sections in source={n_sections}; rock types={n_rt}; filled={n_f}; no_clean_section={n_rt - n_f}; "
        f"clean thin sections={n_clean}; not clean={n_sections - n_clean}; distinct rock names re-counted from the "
        f"source with a second reader={len(src_rocks)}")

    # V02 three images per filled type
    bad = []
    for cid, rt in case_rank.items():
        rows = [m for m in manifest if m["case_id"] == cid]
        if len(rows) != 3:
            bad.append(f"{cid}: {len(rows)} rows")
            continue
        if len({m["thin_section_id"] for m in rows}) != 1 or [m["view"] for m in rows] != list(VIEWS):
            bad.append(f"{cid}: thin sections/views wrong")
        for m, (view, suf) in zip(rows, VIEWS.items()):
            if m["original_photo_id"] != m["thin_section_id"] + suf:
                bad.append(f"{cid} {view}: {m['original_photo_id']} != ID+{suf}")
    if len(manifest) != 3 * n_f:
        bad.append(f"manifest has {len(manifest)} rows, expected {3 * n_f}")
    chk("V02", "validation", "exactly 3 images per filled rock type, same thin section, one per required suffix "
        f"({', '.join(f'{v}={s}' for v, s in VIEWS.items())})", "PASS" if not bad else "FAIL",
        f"{len(manifest)} manifest rows = 3 x {n_f} filled rock types" if not bad else "; ".join(bad))

    # V03 duplicate photo ids
    dup = [k for k, v in Counter(m["original_photo_id"] for m in manifest).items() if v > 1]
    chk("V03", "validation", "no original_photo_id appears twice in the Manifest", "PASS" if not dup else "FAIL",
        f"{len(manifest)} photo ids, {len(set(m['original_photo_id'] for m in manifest))} distinct"
        if not dup else " | ".join(dup))

    # V04 aliases
    forbidden = set(CLASSES8) | {v[0].lower() for v in MINERAL_MAP.values()} | {v[0].lower() for v in ROCK_EN.values()} \
        | set(MINERAL_MAP) | set(ROCK_EN)
    alias_bad = []
    aliases = [m["image_alias"] for m in manifest]
    if len(set(aliases)) != len(aliases):
        alias_bad.append("duplicate aliases")
    if sorted(case_rank) != [f"case_{i:02d}" for i in range(1, n_f + 1)]:
        alias_bad.append("case ids are not case_01..case_NN without gaps")
    for m in manifest:
        al = m["image_alias"]
        k = list(VIEWS).index(m["view"]) + 1
        if not re.fullmatch(r"case_[0-9]{2,}_img[123]", al) or al != f"{m['case_id']}_img{k}":
            alias_bad.append(f"{al} has an unexpected pattern")
        if any(w and w in al.lower() for w in forbidden):
            alias_bad.append(f"{al} contains rock/mineral wording")
    chk("V04", "validation", "all aliases unique, pattern case_XX_img1/2/3, no rock or mineral information",
        "PASS" if not alias_bad else "FAIL", f"{len(aliases)} aliases" if not alias_bad else "; ".join(alias_bad))

    # V05 exists in source (second reader)
    ex_bad = []
    for m in manifest:
        r = m["source_excel_row"]
        if cs(r, 1) != str(m["source_xuhao"]):
            ex_bad.append(f"{m['image_alias']}: xuhao")
        if cs(r, 2) != m["thin_section_id"] or m["thin_section_id"] not in src_ids:
            ex_bad.append(f"{m['image_alias']}: thin_section_id")
        if cs(r, 4) != m["rock_name_cn"] or m["rock_name_cn"] not in src_rocks:
            ex_bad.append(f"{m['image_alias']}: rock_name_cn")
        if cs(r, 6) != m["minerals_cn_raw"]:
            ex_bad.append(f"{m['image_alias']}: minerals_cn_raw")
        if m["original_photo_id"] not in str(src_ws.cell(row=r, column=5).value or ""):
            ex_bad.append(f"{m['image_alias']}: original_photo_id")
    for r in rocktype_rows:
        if r["rock_name_cn"] not in src_rocks:
            ex_bad.append(f"RockTypes {r['rock_name_cn']}")
    chk("V05", "validation", "every original_photo_id, thin_section_id, rock name and raw mineral text exists in the "
        "source at the stated row (checked with a second reader, openpyxl)", "PASS" if not ex_bad else "FAIL",
        f"{len(manifest)} manifest rows and {len(rocktype_rows)} rock types checked" if not ex_bad else "; ".join(ex_bad))

    # V06 minerals
    mb = []
    for m in manifest:
        parts = [p.strip() for p in m["minerals_en_ordered"].split(";")]
        if any(p not in CLASSES8 for p in parts) or len(parts) != len(set(parts)) or not parts:
            mb.append(f"{m['image_alias']}: {m['minerals_en_ordered']}")
    for r in rocktype_rows:
        if r["minerals_en_ordered"]:
            parts = [p.strip() for p in r["minerals_en_ordered"].split(";")]
            if any(p not in CLASSES8 for p in parts) or len(parts) != len(set(parts)):
                mb.append(f"RockTypes {r['rock_name_cn']}: {r['minerals_en_ordered']}")
    chk("V06", "validation", "every mineral in minerals_en_ordered is one of the 8 classes, no repeats",
        "PASS" if not mb else "FAIL", "; ".join(mb) if mb else "Manifest and RockTypes")

    # V07 order recomputed by summed percentage
    ob = []
    for rt in filled:
        tot = [t for _, t, _ in rt.chosen.gt]
        if tot != sorted(tot, reverse=True):
            ob.append(rt.name)
    chk("V07", "validation", "classes in minerals_en_ordered run from highest to lowest summed percentage "
        "(ties keep source order)", "PASS" if not ob else "FAIL", " | ".join(ob) if ob else f"{n_f} filled rock types")
    n_scan = sum(1 for s in sections if s.minerals and s.items and all(i.status == "ok" for i in s.items))
    chk("V08", "validation", "source-order scan of column F ran on every thin section whose items all carry a "
        f"percentage; the non-descending ones are listed in record {aid['src_order']}", "PASS",
        f"{n_scan} scanned; {len(nd)} non-descending: "
        + ("; ".join(sec_label(s) for s in nd) if nd else "none")
        + f"; {n_sections - n_scan} not scannable (blank or incomplete column F)")

    # V10 file existence
    chk("V10", "validation", "image files exist for every original_photo_id", "file existence not verified",
        "no image folder or filename list was attached; file_extension is left blank")

    # V11/V12 typo guards (these raised AssertionError before reaching here if violated)
    chk("V11", "validation", "MINERAL_MAP: every source label has an entry and every dict key exists in the source",
        "PASS", f"{len(MINERAL_MAP)} keys == {len(label_items)} distinct source labels")
    chk("V12", "validation", "ROCK_EN: every source rock name has an entry and every dict key exists in the source",
        "PASS", f"{len(ROCK_EN)} keys == {len(rock_names)} distinct source rock names")

    # V13 every section accounted for
    in_manifest = {m["source_xuhao"] for m in manifest}
    exc_by = defaultdict(list)
    for e in excluded:
        exc_by[e["source_xuhao"]].append(e)
    acc_bad = []
    for s in sections:
        if s.xuhao in in_manifest:
            if s.xuhao in exc_by:
                acc_bad.append(f"{s.xuhao} both chosen and excluded")
        elif s.xuhao not in exc_by:
            acc_bad.append(f"{s.xuhao} neither chosen nor excluded")
        elif s.clean and len(exc_by[s.xuhao]) != 1:
            acc_bad.append(f"{s.xuhao} clean but {len(exc_by[s.xuhao])} Excluded rows")
    chk("V13", "validation", "every thin section is either chosen (Manifest) or listed in Excluded",
        "PASS" if not acc_bad else "FAIL",
        f"chosen={len(in_manifest)}; not_clean={sum(not s.clean for s in sections)}; "
        f"clean_not_chosen={sum(1 for s in sections if s.clean and s.xuhao not in in_manifest)}; "
        f"Excluded rows={len(excluded)}" if not acc_bad else "; ".join(acc_bad))

    # V14 source key uniqueness
    xs = [s.xuhao for s in sections]
    dup_ids = [k for k, v in Counter(s.id for s in sections).items() if v > 1]
    ub = []
    if len(set(xs)) != len(xs):
        ub.append("duplicate xuhao")
    if dup_ids:
        ub.append("duplicate thin-section IDs: " + " | ".join(dup_ids))
    chk("V14", "validation", "xuhao (column A) numeric and unique; thin-section IDs (column B) unique",
        "PASS" if not ub else "FAIL", f"{n_sections} rows" if not ub else "; ".join(ub))

    # V15 shuffle reproducible
    again = list(base_order)
    random.Random(SEED).shuffle(again)
    chk("V15", "validation", "alias assignment is reproducible (seed re-applied gives the same case order)",
        "PASS" if [r.name for r in again] == [r.name for r in shuffled] else "FAIL",
        f"seed={SEED}; {n_f} cases")

    # V16 chosen photos not listed elsewhere
    sb = []
    for rt in filled:
        for v, p in rt.chosen.view_photo.items():
            if p in shared:
                sb.append(f"{p} (xuhao {shared[p]})")
    chk("V16", "validation", "no chosen photo name is also listed under another thin section",
        "PASS" if not sb else "FAIL", f"{3 * n_f} chosen photos checked" if not sb else " | ".join(sb))

    # V17 name/ID rule, re-derived from the source with the second reader (openpyxl)
    src_mismatch = {int(cs(r, 1)) for r in data_rows if cs(r, 4) and cs(r, 2) and cs(r, 4) not in cs(r, 2)}
    flagged = {e["source_xuhao"] for e in excluded if e["reason_code"] == "name_id_mismatch"}
    nm_bad = []
    if flagged != src_mismatch:
        nm_bad.append(f"source gives xuhao {sorted(src_mismatch)}, Excluded lists {sorted(flagged)}")
    if src_mismatch & in_manifest:
        nm_bad.append(f"mismatching thin sections in Manifest: xuhao {sorted(src_mismatch & in_manifest)}")
    chk("V17", "validation", "name/ID rule: every thin section whose rock name (column D) is not contained in its own "
        "ID text (column B) is listed in Excluded as name_id_mismatch and none of them is in the Manifest",
        "PASS" if not nm_bad else "FAIL",
        f"{len(flagged)} thin section(s) excluded as name_id_mismatch: "
        + ("; ".join(f"{sec_label(s)} (D={s.rock})" for s in sections if s.xuhao in flagged) or "none")
        if not nm_bad else "; ".join(nm_bad))

    # records
    py = f"Python {platform.python_version()}, pandas {pd.__version__}, openpyxl {openpyxl.__version__}"
    chk("R01", "record", "settings", "RECORD",
        "photo name = <thin_section_id><suffix>; PPL suffix=" + PPL_SUFFIX + "; XPL 0deg suffix=" + XPL0_SUFFIX +
        "; XPL 45deg suffix=" + XPL45_SUFFIX + f"; alias seed={SEED}; source file={os.path.basename(args.source)}; {py}")
    chk("R02", "record", "selection rule", "RECORD",
        "rock type = value of column D (stripped), not the ID text. Among the clean thin sections of a rock type take "
        "the one with the lowest numeric xuhao (column A) and use its three photos "
        "(<ID>" + PPL_SUFFIX + " = PPL, <ID>" + XPL0_SUFFIX + " = XPL_0, <ID>" + XPL45_SUFFIX + " = XPL_45). "
        "A rock type with no clean thin section is NOT filled and nothing is substituted from another rock type. "
        "Not 'first three by sorted filename'.")
    chk("R03", "record", "clean thin section", "RECORD",
        "ALL must hold: column F non-blank and fully parsed (every item has a mineral name and a percentage); every "
        "mineral label maps to one of the 8 classes (no OUT_OF_SCOPE, no AMBIGUOUS); column D non-blank; the rock name "
        "(column D) is contained in the section's own ID text (column B), exact substring of the stripped text, "
        "otherwise name_id_mismatch; photo names "
        "for the three required suffixes exist and start with the section's own ID followed by '-'. Any photo name in "
        "the cell that does not start with the own ID makes the section photo_id_mismatch and never selectable. "
        f"A photo name listed under several thin sections is flagged ({aid['shared']}) but does not by itself "
        "exclude the thin section whose ID it carries.")
    chk("R04", "record", "alias rule", "RECORD",
        f"filled rock types are sorted by the xuhao of their chosen thin section, then shuffled with "
        f"random.Random({SEED}).shuffle; the i-th element becomes case_{{i:02d}}. Aliases: case_XX_img1 = PPL, "
        "case_XX_img2 = XPL_0, case_XX_img3 = XPL_45 (no extension). file_extension stays blank because no image "
        "folder or filename list was attached.")
    chk("R05", "record", "ground-truth minerals", "RECORD",
        "from column F only (G and H ignored). Each item is mapped to its class (MineralMap); items of the same class "
        "are merged by summing their percentages; classes are ordered from highest to lowest sum, ties keep source "
        "order; a bound such as '＞95%' is shown as the raw string and its number is used only for ordering; "
        "minerals_order_known = no when a multi-mineral list has an item without a percentage (cannot occur for a "
        "clean thin section). Format: 'class; class' and 'class pct; class pct'.")
    ty = meta["cell_types"]
    non_text = sorted({(c, t) for (c, t) in ty if t not in ("str", "NoneType") and not (c == "A" and t == "int")})
    chk("R06", "record", "text handling", "RECORD",
        "all cells read as text (pandas dtype=str, keep_default_na=False); only leading/trailing whitespace stripped "
        f"(cells changed by the strip, by column: {dict(meta['strip_changed']) or 'none'}); no other normalisation; "
        "NFKC used only to read the number of a percentage; raw cell types in A-H: "
        + (f"unexpected {non_text}" if non_text else "text only, except column A (integers)"))
    chk("R07", "record", "source structure handling", "RECORD",
        f"sheets: {[(n, st) for n, st, _ in meta['sheets']]}; merged ranges: {meta['merged_total']} "
        f"({len(meta['merged_in_data'])} inside data rows, {meta['merged_header_only']} in header rows only); "
        f"hidden sheets: {meta['hidden_sheets'] or 'none'}; hidden rows: {meta['hidden_rows'] or 'none'}; hidden "
        f"columns: {meta['hidden_cols'] or 'none'}; blank cells per column in data rows (A-F): "
        f"{ {c: meta['blank_counts'].get(c, 0) for c in 'ABCDEF'} } - blank cells are never filled down, a blank "
        f"column D or F makes the section not clean; all-blank rows skipped: {meta['skipped_blank_rows'] or 'none'}; "
        f"duplicate IDs: {dup_ids or 'none'}; duplicate rows (A-H identical apart from xuhao): "
        f"{n_sections - len({tuple(x[1:]) for x in meta['raw_by_row'].values()})}; "
        "mineral lists are split at top-level '，' '、' ',' ';' '；' and line breaks; photo names are found by regex, "
        "not by line breaks.")
    nr = [f"{k} -> {en} ({c})" for k, (en, c) in ROCK_EN.items() if c == "needs_review"]
    chk("R08", "record", "rock_name_en needs_review (all rock types, filled or not)", "RECORD", "; ".join(nr) or "none")
    for tag, (title, text) in anomalies.items():
        chk(aid[tag], "record", "anomaly: " + title, "RECORD", text)

    def make_tables():
        return OrderedDict([
            ("Manifest", (MANIFEST_COLS, manifest)),
            ("RockTypes", (ROCKTYPES_COLS, rocktype_rows)),
            ("MineralMap", (MINERALMAP_COLS, mineralmap_rows)),
            ("Excluded", (EXCLUDED_COLS, excluded)),
            ("Checks", (CHECKS_COLS, [checks[k] for k in sorted(checks)])),
        ])

    # -------------------------------------------------------------------------------- save, re-open, compare
    out = args.out
    tables = make_tables()
    write_workbook(out, tables)
    problems, n_cells = compare_saved(tables, out)                       # V09, first pass (before V09 itself exists)
    chk("V09", "validation", "saved workbook re-opened and compared with the in-memory data (every cell, value and "
        "type; blank = empty cell)", "PASS" if not problems else "FAIL",
        f"{len(tables)} sheets, {n_cells} cells compared before this row was added; final file compared again "
        "after it was added (script stops if that second comparison fails)" if not problems else "; ".join(problems[:10]))
    tables = make_tables()
    write_workbook(out, tables)
    problems2, n_cells2 = compare_saved(tables, out)
    if problems2:
        log("FINAL RE-OPEN COMPARISON FAILED:", problems2[:10])
        sys.exit(2)

    # -------------------------------------------------------------------------------- console summary
    log()
    log("=" * 100)
    log("RESULT SUMMARY")
    log("=" * 100)
    log(f"source rows: {n_sections}; clean: {n_clean}; rock types: {n_rt}; filled: {n_f}; "
        f"no_clean_section: {n_rt - n_f}; manifest rows: {len(manifest)}; Excluded rows: {len(excluded)}")
    log(f"final file re-opened and compared: {len(tables)} sheets, {n_cells2} cells identical")
    log()
    log("ROCK TYPES")
    for r in rocktype_rows:
        log(f"  {r['fill_status']:16s} {str(r['case_id'] or ''):8s} {r['rock_name_cn']} ({r['rock_name_en']}) "
            f"chosen={r['chosen_thin_section_id']} avail={r['n_thin_sections_available']} "
            f"clean={r['n_thin_sections_clean']} minerals={r['minerals_en_ordered']}")
    log()
    log("EXCLUDED BY REASON")
    for code, n in Counter(e["reason_code"] for e in excluded).items():
        log(f"  {code}: {n}")
    log()
    log("NOT CLEAN (not_clean rows)")
    for e in excluded:
        if e["status"] == "not_clean":
            log(f"  xuhao {e['source_xuhao']} {e['thin_section_id']} [{e['rock_name_cn']}] {e['reason_code']}: {e['detail']}")
    log()
    log("CHECKS")
    for k in sorted(checks):
        c = checks[k]
        log(f"  {c['check_id']} [{c['kind']}] {c['status']}: {c['check']}")
        log(f"      {c['detail']}")
    fails = [c["check_id"] for c in checks.values() if c["status"] == "FAIL"]
    log()
    log("FAILED CHECKS:", fails or "none")
    log("wrote", os.path.abspath(out))
    if fails:
        sys.exit(1)


if __name__ == "__main__":
    main()
