#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
build_case_folders.py -- builds the blind-study image folders from the master manifest.

ONE command

  Windows:  python build_case_folders.py --manifest "C:\study\master_manifest.xlsx" --images "C:\study\photos" --out "C:\study\blind_study"
  Mac:      python3 build_case_folders.py --manifest ~/study/master_manifest.xlsx --images ~/study/photos --out ~/study/blind_study

What it does, in this order (and nothing else)

  1. Validates the manifest (sheet "Manifest") before touching any file.
  2. Finds every original image (sub-folders included) and checks that each opens as an image.
     If anything is missing, ambiguous or unreadable it builds NOTHING, prints and saves a problem
     report (next to --out, never inside it) and exits with a non-zero code.
  3. Copies the images byte-for-byte to  <out>/cases/case_NN/case_NN_imgK.<ext>,
     creates the text file  <out>/cases/case_NN/case_NN.txt  next to the 3 images of every case
     (empty, unless you fill CASE_TXT_CONTENT in the Constants section),
     makes <out>/zips/case_NN.zip (the 3 images only) and writes <out>/_log/build_log.xlsx
     (the log holds the REAL names: never share the _log folder).
  4. Runs leak and integrity checks on the finished output.

It never changes the manifest, never edits or renames an image (beyond the alias rule), and never
overwrites or deletes anything.  Needs: Python 3.8+, pandas, openpyxl, Pillow.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import re
import shutil
import sys
import traceback
import unicodedata
import warnings
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

# --------------------------------------------------------------------------------------
# Console safety: Chinese text must never crash the script (Windows consoles).
# --------------------------------------------------------------------------------------
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def say(text=""):
    print(text, flush=True)


# --------------------------------------------------------------------------------------
# Dependencies: pandas, openpyxl, Pillow only.
# --------------------------------------------------------------------------------------
def _require_packages():
    missing = []
    for module, pip_name in (("pandas", "pandas"), ("openpyxl", "openpyxl"), ("PIL", "Pillow")):
        try:
            __import__(module)
        except ImportError:
            missing.append(pip_name)
    if missing:
        exe = sys.executable or "python"
        if " " in exe:
            exe = '"%s"' % exe
        say("MISSING PYTHON PACKAGE(S): " + ", ".join(missing))
        say("Install them with this command, then run the script again:")
        say("    %s -m pip install %s" % (exe, " ".join(missing)))
        sys.exit(2)


_require_packages()

import pandas as pd  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402
from PIL import ExifTags, Image  # noqa: E402

Image.MAX_IMAGE_PIXELS = None  # these are the user's own photos: never refuse a large one

# --------------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------------
IMAGE_EXTS = ("jpg", "jpeg", "png", "tif", "tiff", "bmp", "webp")
VIEW_OF_IMG = {"1": "PPL", "2": "XPL_0", "3": "XPL_45"}
REQUIRED_COLUMNS = ("case_id", "image_alias", "view", "original_photo_id", "thin_section_id")

# The text file that is created next to the 3 images of every case:  cases/case_NN/case_NN.txt
# It is created EMPTY.  To pre-fill it, write the text between the quotes ("{case_id}" is replaced by the
# case id, e.g. case_01; "\n" starts a new line).  The blind study sees this file: never put real names in it.
CASE_TXT_CONTENT = ""

RE_SAFE = re.compile(r"[A-Za-z0-9_]+")
RE_CASE = re.compile(r"case_[0-9]{2,}")
RE_ALIAS = re.compile(r"(case_[0-9]{2,})_img([123])")
RE_OUT_IMAGE = re.compile(r"(case_[0-9]{2,})_img[123]\.(?:%s)" % "|".join(IMAGE_EXTS))
RE_OUT_TXT = re.compile(r"(case_[0-9]{2,})\.txt")
RE_OUT_ZIP = re.compile(r"case_[0-9]{2,}\.zip")

LOG_COLUMNS = ["case_id", "image_alias", "final_filename", "original_photo_id", "source_path",
               "extension", "sha256_source", "sha256_copy", "size_bytes", "width", "height"]


class StopRun(Exception):
    """A clear, expected reason to stop (message is shown to the user)."""

    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


@dataclass
class Row:
    excel_row: int
    case_id: str
    alias: str
    view: str
    photo_id: str
    thin_id: str
    img_no: int = 0
    source: Path = None
    ext: str = ""
    width: int = 0
    height: int = 0
    final_name: str = ""
    dest: Path = None
    sha_source: str = ""
    sha_copy: str = ""
    size: int = 0


@dataclass
class Problem:
    kind: str
    case_id: str
    photo_id: str
    found: str


# --------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------
def nfc(text):
    return unicodedata.normalize("NFC", text)


def loose_key(text):
    """Only used to HINT at near-miss file names in the problem report. Never used to match."""
    return "".join(unicodedata.normalize("NFKC", text).casefold().split())


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def absolute(path_text):
    return Path(os.path.abspath(os.path.expanduser(path_text)))


def display_width(text):
    return sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in text)


def case_txt_text(case_id):
    """The exact text of cases/<case_id>/<case_id>.txt (empty unless CASE_TXT_CONTENT is filled in)."""
    return CASE_TXT_CONTENT.replace("{case_id}", case_id)


# --------------------------------------------------------------------------------------
# 1. Manifest
# --------------------------------------------------------------------------------------
def read_manifest(path):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with pd.ExcelFile(path, engine="openpyxl") as xl:
                sheets = list(xl.sheet_names)
                if "Manifest" not in sheets:
                    raise StopRun('The manifest has no sheet named "Manifest". Sheets found: '
                                  + ", ".join(repr(s) for s in sheets))
                df = xl.parse("Manifest", dtype=str, keep_default_na=False)
    except StopRun:
        raise
    except PermissionError:
        raise StopRun("Cannot open the manifest (permission denied). If it is open in Excel, "
                      "close it and run the command again.")
    except Exception as exc:
        raise StopRun("Cannot read the manifest as an .xlsx file: %s: %s" % (type(exc).__name__, exc))
    df.columns = [str(c) for c in df.columns]
    return df


def validate_manifest(df):
    """Return (rows, by_case, problems, n_empty_rows_ignored). Rows are only usable if problems == []."""
    problems = []

    def add(kind, case_id, photo_id, found):
        problems.append(Problem(kind, case_id or "-", photo_id or "-", found))

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        add("MANIFEST: COLUMN MISSING", "-", "-", "missing column(s): %s. Columns found: %s"
            % (", ".join(missing), ", ".join(repr(c) for c in df.columns)))
        return [], {}, problems, 0

    rows, n_empty = [], 0
    for idx, rec in df.iterrows():
        if all(str(v).strip() == "" for v in rec.values):
            n_empty += 1  # a completely empty row is not data
            continue
        excel_row = int(idx) + 2  # header is Excel row 1
        cid, alias, view, pid, thin = (str(rec[c]) for c in REQUIRED_COLUMNS)
        row = Row(excel_row, cid, alias, view, pid, thin)
        rows.append(row)
        where = "Excel row %d" % excel_row

        # case_id
        if not cid.strip():
            add("MANIFEST: BLANK VALUE", cid, pid, "%s: case_id is blank" % where)
        elif not RE_SAFE.fullmatch(cid):
            add("MANIFEST: BAD case_id", cid, pid, "%s: case_id %r contains characters other than "
                "ASCII letters, digits and underscore" % (where, cid))
        elif not RE_CASE.fullmatch(cid):
            add("MANIFEST: BAD case_id", cid, pid, "%s: case_id %r is not of the form case_NN" % (where, cid))

        # image_alias (+ view)
        expected_view = None
        if not alias.strip():
            add("MANIFEST: BLANK VALUE", cid, pid, "%s: image_alias is blank" % where)
        elif not RE_SAFE.fullmatch(alias):
            add("MANIFEST: BAD image_alias", cid, pid, "%s: image_alias %r contains characters other than "
                "ASCII letters, digits and underscore" % (where, alias))
        else:
            m = RE_ALIAS.fullmatch(alias)
            if not m:
                add("MANIFEST: BAD image_alias", cid, pid,
                    "%s: image_alias %r is not of the form case_NN_img1 / img2 / img3" % (where, alias))
            elif m.group(1) != cid:
                add("MANIFEST: BAD image_alias", cid, pid,
                    "%s: image_alias %r does not belong to case_id %r" % (where, alias, cid))
            else:
                row.img_no = int(m.group(2))
                expected_view = VIEW_OF_IMG[m.group(2)]
        if not view.strip():
            add("MANIFEST: BLANK VALUE", cid, pid, "%s: view is blank" % where)
        elif expected_view is not None and view != expected_view:
            add("MANIFEST: BAD view", cid, pid,
                "%s: view is %r but %s must be %r" % (where, view, alias, expected_view))
        elif expected_view is None and view not in VIEW_OF_IMG.values():
            add("MANIFEST: BAD view", cid, pid, "%s: view %r must be PPL, XPL_0 or XPL_45" % (where, view))

        # original_photo_id
        if not pid.strip():
            add("MANIFEST: BLANK VALUE", cid, pid, "%s: original_photo_id is blank" % where)
        else:
            if pid != pid.strip():
                add("MANIFEST: BAD original_photo_id", cid, pid,
                    "%s: original_photo_id has leading/trailing space(s): %r" % (where, pid))
            odd = [c for c in pid if unicodedata.category(c) in ("Cc", "Cf") or c in "/\\"]
            if odd:
                add("MANIFEST: BAD original_photo_id", cid, pid,
                    "%s: original_photo_id has invisible/control characters or a slash: %r" % (where, pid))

        # thin_section_id
        if not thin.strip():
            add("MANIFEST: BLANK VALUE", cid, pid, "%s: thin_section_id is blank" % where)
        elif thin != thin.strip():
            add("MANIFEST: BAD thin_section_id", cid, pid,
                "%s: thin_section_id has leading/trailing space(s): %r" % (where, thin))

    if not rows:
        add("MANIFEST: EMPTY", "-", "-", 'the sheet "Manifest" has no data rows')

    # group by case
    by_case = {}
    for r in rows:
        if r.case_id.strip():
            by_case.setdefault(r.case_id, []).append(r)
    for cid, rs in by_case.items():
        listing = ", ".join("%s (Excel row %d)" % (r.alias, r.excel_row) for r in rs)
        if len(rs) != 3:
            add("MANIFEST: CASE DOES NOT HAVE EXACTLY 3 ROWS", cid, "-", "%d row(s): %s" % (len(rs), listing))
        elif all(r.img_no for r in rs) and sorted(r.img_no for r in rs) != [1, 2, 3]:
            add("MANIFEST: IMAGE ALIASES", cid, "-", "img1, img2 and img3 must each appear once; found: " + listing)
        if len({nfc(r.thin_id) for r in rs}) > 1:
            add("MANIFEST: SEVERAL THIN SECTIONS IN ONE CASE", cid, "-",
                "the 3 images of a case must come from one thin section; found: "
                + ", ".join("%r (Excel row %d)" % (r.thin_id, r.excel_row) for r in rs))

    # uniqueness (original_photo_id is compared after Unicode NFC normalisation)
    for label, keyfn, kind in (("image_alias", lambda r: r.alias, "MANIFEST: DUPLICATE image_alias"),
                               ("original_photo_id", lambda r: nfc(r.photo_id), "MANIFEST: DUPLICATE original_photo_id")):
        groups = defaultdict(list)
        for r in rows:
            key = keyfn(r)
            if key.strip():
                groups[key].append(r)
        for key, rs in groups.items():
            if len(rs) > 1:
                add(kind, rs[0].case_id, rs[0].photo_id, "%s %r is used %d times: %s" % (
                    label, key, len(rs), ", ".join("%s (Excel row %d)" % (r.case_id, r.excel_row) for r in rs)))

    return rows, by_case, problems, n_empty


# --------------------------------------------------------------------------------------
# 2. Finding and checking the source images
# --------------------------------------------------------------------------------------
@dataclass
class ImageIndex:
    by_stem: dict   # NFC file stem -> [paths] (accepted image extensions only)
    other: dict     # NFC file stem -> [paths] (same name, other extension)
    loose: dict     # loose key -> [paths] (hints only)
    n_images: int
    n_folders: int
    unreadable: list


def index_images(root):
    by_stem, other, loose = defaultdict(list), defaultdict(list), defaultdict(list)
    unreadable = []
    n_images = n_folders = 0
    for dirpath, dirnames, filenames in os.walk(str(root), onerror=lambda e: unreadable.append(str(getattr(e, "filename", e)))):
        dirnames.sort()
        n_folders += 1
        for fn in sorted(filenames):
            if fn.startswith("._"):  # Mac metadata stubs, not photos
                continue
            stem, ext = os.path.splitext(fn)
            path = Path(dirpath) / fn
            loose[loose_key(stem)].append(path)
            if ext[1:].lower() in IMAGE_EXTS:
                by_stem[nfc(stem)].append(path)
                n_images += 1
            else:
                other[nfc(stem)].append(path)
    return ImageIndex(by_stem, other, loose, n_images, n_folders, unreadable)


def resolve_sources(rows, idx, images_root):
    problems = []
    for r in rows:
        found = idx.by_stem.get(nfc(r.photo_id), [])
        if len(found) == 1:
            r.source = found[0]
            r.ext = os.path.splitext(r.source.name)[1][1:].lower()
        elif not found:
            hints = []
            same = idx.other.get(nfc(r.photo_id), [])
            if same:
                hints.append("A file with exactly this name exists but its type is not accepted: "
                             + "; ".join(str(p) for p in same) + ".")
            near = [p for p in idx.loose.get(loose_key(r.photo_id), []) if p not in same]
            if near:
                hints.append("Similar but NOT identical name(s), not used: " + "; ".join(str(p) for p in near) + ".")
            problems.append(Problem(
                "IMAGE MISSING", r.case_id, r.photo_id,
                "no image file with this exact name (accepted types: %s, any upper/lower case) was found under %s. %s"
                % (" ".join("." + e for e in IMAGE_EXTS), images_root, " ".join(hints) or "Nothing similar found.")))
        else:
            problems.append(Problem(
                "MORE THAN ONE FILE HAS THIS NAME", r.case_id, r.photo_id,
                "%d files match: %s" % (len(found), "; ".join(str(p) for p in found))))
    return problems


def probe_image(path):
    """Fully decode the file with Pillow. Returns (True, (width, height)) or (False, reason)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with Image.open(path) as im:
                width, height = im.size
                im.verify()
            with Image.open(path) as im:
                im.load()
        if width < 1 or height < 1:
            return False, "image has zero size"
        return True, (width, height)
    except Exception as exc:
        return False, "%s: %s" % (type(exc).__name__, exc)


def probe_images(rows):
    problems = []
    for r in rows:
        if r.source is None:
            continue
        ok, info = probe_image(r.source)
        if ok:
            r.width, r.height = info
        else:
            problems.append(Problem("FILE DOES NOT OPEN AS AN IMAGE", r.case_id, r.photo_id,
                                    "%s -> %s" % (r.source, info)))
    return problems


# --------------------------------------------------------------------------------------
# Problem report (console + text file next to --out, never inside it)
# --------------------------------------------------------------------------------------
def problem_lines(problems):
    lines = []
    for i, p in enumerate(problems, 1):
        lines.append("%3d. %s" % (i, p.kind))
        lines.append("       case_id           : %s" % p.case_id)
        lines.append("       original_photo_id : %s" % p.photo_id)
        lines.append("       what was found    : %s" % " ".join(str(p.found).split()))
    return lines


def save_report(out, lines):
    folder = out.parent if out.parent.is_dir() else Path.cwd()
    base = "%s_PROBLEMS_%s" % (out.name or "output", dt.datetime.now().strftime("%Y%m%d_%H%M%S"))
    for n in range(100):
        path = folder / ("%s.txt" % base if n == 0 else "%s_%d.txt" % (base, n))
        try:
            with open(path, "x", encoding="utf-8-sig") as f:  # "x": never overwrite
                f.write("\n".join(lines) + "\n")
            return path
        except FileExistsError:
            continue
        except OSError:
            return None
    return None


def stop_with_problems(problems, out, title, context):
    lines = ["%s -- NOTHING WAS BUILT" % title, "%d problem(s) found:" % len(problems), ""] + problem_lines(problems)
    say("")
    for line in lines:
        say(line)
    say("")
    say("NOTHING WAS BUILT. Nothing was written to the output folder.")
    say("Fix the problem(s) above, then run the same command again.")
    saved = save_report(out, [lines[0]] + context + [""] + lines[1:] + ["", "Fix the problem(s) above, then run the same command again."])
    if saved:
        say("The same report (Chinese names in full) was saved to: %s" % saved)
    else:
        say("(The report could not be saved to a file; the list above is complete.)")
    sys.exit(1)


# --------------------------------------------------------------------------------------
# 4. Build
# --------------------------------------------------------------------------------------
def build_output(out, cases_order, by_case):
    cases_dir, zips_dir = out / "cases", out / "zips"
    out.mkdir(parents=True, exist_ok=True)
    cases_dir.mkdir()
    zips_dir.mkdir()
    for cid in cases_order:
        rs = by_case[cid]
        case_dir = cases_dir / cid
        case_dir.mkdir()
        for r in rs:
            r.final_name = "%s.%s" % (r.alias, r.ext)
            r.dest = case_dir / r.final_name
            if r.dest.exists():  # cannot happen in an empty --out; never overwrite anyway
                raise StopRun("internal error: %s already exists" % r.dest, 1)
            r.sha_source = sha256_file(r.source)
            shutil.copyfile(str(r.source), str(r.dest))  # byte-exact, no re-encoding
            r.sha_copy = sha256_file(r.dest)
            r.size = r.dest.stat().st_size
        with open(str(case_dir / ("%s.txt" % cid)), "xb") as f:  # "x": never overwrite
            f.write(case_txt_text(cid).encode("utf-8"))  # the case's text file, next to its 3 images
        with zipfile.ZipFile(str(zips_dir / ("%s.zip" % cid)), "x", compression=zipfile.ZIP_DEFLATED) as zf:
            for r in rs:
                zf.write(str(r.dest), arcname=r.final_name)  # root of the zip: no folder, images only
        say("  %s  3 images copied + text file + zip" % cid)


# --------------------------------------------------------------------------------------
# 5. Embedded text metadata (reported only, never modified)
# --------------------------------------------------------------------------------------
_XP_TAGS = {0x9C9B, 0x9C9C, 0x9C9D, 0x9C9E, 0x9C9F}      # Windows XP* tags: UTF-16LE bytes
_EXIF_TEXT_BYTES = _XP_TAGS | {0x9286, 0x001B, 0x001C}   # + UserComment, GPS method/area (charset-prefixed)


def _tag_label(tag):
    return ExifTags.TAGS.get(tag) or ExifTags.GPSTAGS.get(tag) or ("0x%04X" % tag)


def _bytes_non_ascii(data):
    return any(b > 127 for b in data)


def _exif_bytes_non_ascii(tag, data, endian):
    if tag in _XP_TAGS:
        return not data.decode("utf-16-le", "replace").isascii()
    code, payload = data[:8], data[8:]
    if code.startswith(b"UNICODE"):
        if payload[:2] in (b"\xff\xfe", b"\xfe\xff"):
            text = payload.decode("utf-16", "replace")
        else:
            text = payload.decode("utf-16-le" if endian == "<" else "utf-16-be", "replace")
        return not text.isascii()
    return _bytes_non_ascii(payload) or b"\x1b" in payload


def _exif_value_non_ascii(tag, value, endian):
    if isinstance(value, str):
        return not value.isascii()
    if isinstance(value, (bytes, bytearray)):
        return tag in _EXIF_TEXT_BYTES and _exif_bytes_non_ascii(tag, bytes(value), endian)
    if isinstance(value, (tuple, list)):
        if tag in _EXIF_TEXT_BYTES and value and all(isinstance(x, int) and 0 <= x < 256 for x in value):
            return _exif_bytes_non_ascii(tag, bytes(value), endian)
        return any(isinstance(x, str) and not x.isascii() for x in value)
    return False


def _xmp_non_ascii(value):
    try:
        if isinstance(value, (tuple, list)):
            value = bytes(value)
        if isinstance(value, (bytes, bytearray)):
            value = bytes(value).decode("utf-8", "replace")
        if not isinstance(value, str):
            return False
        return not value.replace("\ufeff", "").isascii()  # the xpacket header usually carries a BOM
    except Exception:
        return False


def find_non_ascii_text_metadata(path):
    """Return (labels, error). Labels say WHERE non-ASCII text sits (e.g. 'EXIF XPTitle'), never the text."""
    labels = []
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with Image.open(str(path)) as im:
                is_png = im.format == "PNG"
                if is_png:
                    im.load()  # text chunks may sit after the pixel data
                info = dict(im.info)
                applist = list(getattr(im, "applist", []) or [])

                exif = im.getexif()
                endian = getattr(exif, "endian", "<")
                ifds = [exif]
                for sub in (0x8769, 0x8825, 0xA005):  # Exif, GPS, Interop IFDs
                    try:
                        ifds.append(exif.get_ifd(sub))
                    except Exception:
                        pass
                for ifd in ifds:
                    for tag, value in ifd.items():
                        if _exif_value_non_ascii(tag, value, endian):
                            labels.append("EXIF " + _tag_label(tag))

                xmp_sources = [info.get("xmp"), info.get("XML:com.adobe.xmp")]
                for marker, data in applist:
                    if marker == "APP1" and data.startswith(b"http://ns.adobe.com/xap/1.0/\x00"):
                        xmp_sources.append(data.split(b"\x00", 1)[1])
                tag_v2 = getattr(im, "tag_v2", None)
                if tag_v2 is not None:
                    try:
                        xmp_sources.append(tag_v2.get(700))
                    except Exception:
                        pass
                if any(s is not None and _xmp_non_ascii(s) for s in xmp_sources):
                    labels.append("XMP")

                if is_png:
                    for key, value in (getattr(im, "text", None) or {}).items():
                        if key == "XML:com.adobe.xmp":
                            continue
                        if not str(key).isascii() or not str(value).isascii():
                            labels.append("PNG text " + (repr(key) if str(key).isascii() else "(non-ASCII key)"))

                comments = [d for m, d in applist if m == "COM"]
                if info.get("comment") is not None:
                    comments.append(info["comment"])
                for c in comments:
                    if (isinstance(c, (bytes, bytearray)) and _bytes_non_ascii(c)) or (isinstance(c, str) and not c.isascii()):
                        labels.append("JPEG comment")
                        break
    except Exception as exc:
        return list(dict.fromkeys(labels)), "%s: %s" % (type(exc).__name__, exc)
    return list(dict.fromkeys(labels)), None


# --------------------------------------------------------------------------------------
# 5. Leak and integrity checks on the finished output
# --------------------------------------------------------------------------------------
class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, status, summary, items=None, show=6):
        detail = summary + ((" | " + "; ".join(items)) if items else "")
        self.items.append({"id": "C%02d" % (len(self.items) + 1), "check": name, "status": status, "detail": detail})
        say("  [%s] %s" % (status, name))
        say("         %s" % summary)
        for it in (items or [])[:show]:
            say("           - %s" % it)
        if items and len(items) > show:
            say("           ... and %d more (full list in the log)" % (len(items) - show))

    def count(self, status):
        return sum(1 for c in self.items if c["status"] == status)


def _list_output_entries(out):
    entries = []
    for top in ("cases", "zips"):
        for dirpath, dirnames, filenames in os.walk(str(out / top)):
            for name in dirnames:
                entries.append((Path(dirpath, name).relative_to(out).as_posix(), True))
            for name in filenames:
                entries.append((Path(dirpath, name).relative_to(out).as_posix(), False))
    return entries


def _entry_allowed(rel, is_dir):
    parts = rel.split("/")
    if not rel.isascii():
        return False
    if parts[0] == "cases":
        if is_dir:
            return len(parts) == 2 and bool(RE_CASE.fullmatch(parts[1]))
        if len(parts) == 3 and RE_CASE.fullmatch(parts[1]):
            m = RE_OUT_IMAGE.fullmatch(parts[2]) or RE_OUT_TXT.fullmatch(parts[2])
            return bool(m) and m.group(1) == parts[1]
        return False
    if parts[0] == "zips":
        return (not is_dir) and len(parts) == 2 and bool(RE_OUT_ZIP.fullmatch(parts[1]))
    return False


def run_checks(out, rows, cases_order, by_case, manifest, manifest_sha_before, log_path):
    checks = Checks()
    n_img, n_cases = len(rows), len(cases_order)

    # C01 / C02: ASCII + whitelist, and exactly the expected content
    entries = _list_output_entries(out)
    bad = [rel for rel, is_dir in entries if not _entry_allowed(rel, is_dir)]
    checks.add("Every path under cases/ and zips/ is pure ASCII and on the whitelist "
               "(case_NN, case_NN_imgK.<ext>, case_NN.txt, case_NN.zip)",
               "FAIL" if bad else "PASS",
               "%d item(s) checked, %d not allowed" % (len(entries), len(bad)), bad)
    exp_dirs = {"cases/%s" % c for c in cases_order}
    exp_files = ({"cases/%s/%s" % (r.case_id, r.final_name) for r in rows}
                 | {"cases/%s/%s.txt" % (c, c) for c in cases_order}
                 | {"zips/%s.zip" % c for c in cases_order})
    got_dirs = {rel for rel, d in entries if d}
    got_files = {rel for rel, d in entries if not d}
    problems = ["missing: " + x for x in sorted((exp_dirs - got_dirs) | (exp_files - got_files))]
    problems += ["unexpected: " + x for x in sorted((got_dirs - exp_dirs) | (got_files - exp_files))]
    checks.add("cases/ and zips/ contain exactly the expected folders and files (none missing, none extra)",
               "FAIL" if problems else "PASS",
               "%d case folders, %d images, %d text files, %d zips expected" % (n_cases, n_img, n_cases, n_cases),
               problems)

    # C03 / C04: zips
    struct_bad, bytes_bad, n_zip_ok = [], [], 0
    for cid in cases_order:
        zpath = out / "zips" / ("%s.zip" % cid)
        want = sorted(r.final_name for r in by_case[cid])
        try:
            with zipfile.ZipFile(str(zpath)) as zf:
                infos = zf.infolist()
                names = [i.filename for i in infos]
                if sorted(names) != want or any(i.is_dir() for i in infos) or zf.comment:
                    struct_bad.append("%s.zip holds %s" % (cid, names))
                if zf.testzip() is not None:
                    bytes_bad.append("%s.zip: CRC error" % cid)
                for r in by_case[cid]:
                    if r.final_name not in names:
                        continue
                    h = hashlib.sha256()
                    with zf.open(r.final_name) as member:
                        for block in iter(lambda: member.read(1 << 20), b""):
                            h.update(block)
                    if h.hexdigest() != r.sha_source:
                        bytes_bad.append("%s.zip: %s differs from the source file" % (cid, r.final_name))
                    else:
                        n_zip_ok += 1
        except Exception as exc:
            struct_bad.append("%s.zip cannot be read (%s)" % (cid, exc))
    checks.add("Each zip holds exactly the 3 expected files at its root (no folders, no extra files)",
               "FAIL" if struct_bad else "PASS", "%d zip(s) checked" % n_cases, struct_bad)
    checks.add("Bytes inside every zip equal the source files",
               "FAIL" if bytes_bad or n_zip_ok != n_img else "PASS",
               "%d of %d zipped files identical to their source" % (n_zip_ok, n_img), bytes_bad)

    # C05: copies
    copy_bad = [r.alias for r in rows if not r.sha_source or r.sha_source != r.sha_copy]
    checks.add("SHA-256 of every copy equals its source file", "FAIL" if copy_bad else "PASS",
               "%d of %d copies identical to their source" % (n_img - len(copy_bad), n_img), copy_bad)

    # C06: embedded non-ASCII text metadata (reported, never modified)
    flagged, unreadable = [], []
    for r in rows:
        labels, err = find_non_ascii_text_metadata(r.dest)
        if labels:
            flagged.append("%s: %s" % (r.alias, ", ".join(labels)))
        if err:
            unreadable.append("%s: metadata could not be fully read (%s)" % (r.alias, err))
    checks.add("Embedded text metadata (EXIF, XMP, PNG text, JPEG comment) with non-ASCII text -- reported only, "
               "images are NOT modified",
               "WARN" if flagged or unreadable else "PASS",
               "%d of %d images carry non-ASCII text metadata" % (len(flagged), n_img), flagged + unreadable)

    # C07 / C08: identical bytes
    inside = []
    for cid in cases_order:
        rs = by_case[cid]
        pairs = ["%s = %s" % (a.alias, b.alias) for i, a in enumerate(rs) for b in rs[i + 1:] if a.sha_copy == b.sha_copy]
        if pairs:
            inside.append("%s: %s" % (cid, ", ".join(pairs)))
    checks.add("The 3 images of one case are never byte-identical to each other",
               "FAIL" if inside else "PASS", "%d case(s) checked" % n_cases, inside)
    owners = defaultdict(list)
    for r in rows:
        owners[r.sha_copy].append(r)
    across = [", ".join(r.alias for r in g) for g in owners.values() if len({r.case_id for r in g}) > 1]
    checks.add("Identical image bytes in two different cases",
               "WARN" if across else "PASS", "%d group(s) of identical images across cases" % len(across), across)

    # C09: log location
    inside_blind = any(p in (out / "cases", out / "zips") for p in log_path.parents)
    checks.add("build_log.xlsx (real names) is outside cases/ and zips/",
               "FAIL" if inside_blind else "PASS", str(log_path))

    # C10: manifest untouched
    after = sha256_file(manifest)
    checks.add("Manifest SHA-256 identical before and after the run",
               "PASS" if after == manifest_sha_before else "FAIL",
               "before %s | after %s" % (manifest_sha_before, after))

    # C11: the case_NN.txt files hold exactly the text the script wrote
    txt_bad = []
    for cid in cases_order:
        txt_path = out / "cases" / cid / ("%s.txt" % cid)
        try:
            if txt_path.read_bytes() != case_txt_text(cid).encode("utf-8"):
                txt_bad.append("%s.txt does not hold the expected text" % cid)
        except OSError as exc:
            txt_bad.append("%s.txt cannot be read (%s)" % (cid, exc))
    checks.add("Each case_NN.txt exists and holds exactly the expected text "
               "(empty unless CASE_TXT_CONTENT is filled in)",
               "FAIL" if txt_bad else "PASS", "%d text file(s) checked" % n_cases, txt_bad)
    return checks


# --------------------------------------------------------------------------------------
# Build log (contains REAL names: lives in _log/, never in cases/ or zips/)
# --------------------------------------------------------------------------------------
_ILLEGAL_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")
_FILL = {"PASS": "C6EFCE", "FAIL": "FFC7CE", "WARN": "FFEB9C"}


def _append(ws, values):
    ws.append([_ILLEGAL_XML.sub("?", v) if isinstance(v, str) else v for v in values])
    for cell in ws[ws.max_row]:
        if isinstance(cell.value, str) and cell.value.startswith("="):
            cell.data_type = "s"  # never let text turn into a formula


def _style(ws, widths_cap=90):
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DDEBF7")
    ws.freeze_panes = "A2"
    for col in ws.columns:
        width = max(display_width(str(c.value)) if c.value is not None else 0 for c in list(col)[:300])
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(width + 2, widths_cap)


def write_log(log_path, rows, checks_items, info_items):
    wb = Workbook()
    ws = wb.active
    ws.title = "Images"
    _append(ws, LOG_COLUMNS)
    for r in rows:
        _append(ws, [r.case_id, r.alias, r.final_name, r.photo_id, str(r.source), r.ext,
                     r.sha_source, r.sha_copy, r.size, r.width, r.height])
    _style(ws)
    ws.auto_filter.ref = ws.dimensions

    cs = wb.create_sheet("Checks")
    _append(cs, ["check_id", "check", "status", "detail"])
    for c in checks_items:
        _append(cs, [c["id"], c["check"], c["status"], c["detail"]])
    for label, value in info_items:
        _append(cs, ["", label, "INFO", value])
    _style(cs, widths_cap=110)
    for row in cs.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
        row[3].alignment = Alignment(wrap_text=True, vertical="top")
        fill = _FILL.get(row[2].value)
        if fill:
            row[2].fill = PatternFill("solid", fgColor=fill)
    if log_path.exists():
        raise StopRun("internal error: %s already exists" % log_path, 1)
    wb.save(str(log_path))


# --------------------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------------------
class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write("\nERROR: %s\n" % message)
        sys.stderr.write('Windows tip: a quoted path must not end with a backslash ("C:\\folder\\" breaks the '
                         'command; write "C:\\folder").\n')
        self.exit(2)


def parse_args(argv=None):
    parser = _Parser(
        prog="build_case_folders.py",
        description="Build the blind-study image folders from the master manifest and the original images.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=('Examples:\n'
                '  Windows:  python build_case_folders.py --manifest "C:\\study\\master_manifest.xlsx" '
                '--images "C:\\study\\photos" --out "C:\\study\\blind_study"\n'
                '  Mac:      python3 build_case_folders.py --manifest ~/study/master_manifest.xlsx '
                '--images ~/study/photos --out ~/study/blind_study'))
    parser.add_argument("--manifest", required=True, help="path to master_manifest.xlsx (sheet 'Manifest')")
    parser.add_argument("--images", required=True, help="folder with the original images (sub-folders are searched)")
    parser.add_argument("--out", required=True, help="NEW or EMPTY folder to build into")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    for label, value in (("--manifest", args.manifest), ("--images", args.images), ("--out", args.out)):
        if '"' in value:
            raise StopRun('The path given for %s contains a quote character: %s\nOn Windows a quoted path must not '
                          'end with a backslash: write "C:\\folder" instead of "C:\\folder\\".' % (label, value))
    manifest, images_root, out = absolute(args.manifest), absolute(args.images), absolute(args.out)

    say("=" * 78)
    say(" BLIND-STUDY CASE BUILDER")
    say("=" * 78)
    say(" Manifest : %s" % manifest)
    say(" Images   : %s" % images_root)
    say(" Output   : %s" % out)
    say("-" * 78)

    # Output folder rule: never overwrite, never delete.
    if out.exists():
        if not out.is_dir():
            raise StopRun("--out exists and is a file, not a folder:\n  %s\nNothing was changed." % out)
        existing = sorted(p.name for p in out.iterdir())
        if existing:
            shown = ", ".join(existing[:5]) + (" ..." if len(existing) > 5 else "")
            raise StopRun("the output folder already exists and is NOT empty:\n  %s\nIt contains %d item(s): %s\n"
                          "This script never overwrites or deletes anything. Use a new folder name for --out "
                          "(or empty that folder yourself) and run again.\nNothing was changed."
                          % (out, len(existing), shown))
    if not manifest.is_file():
        raise StopRun("manifest file not found:\n  %s" % manifest)
    if not images_root.is_dir():
        raise StopRun("images folder not found (or not a folder):\n  %s" % images_root)
    manifest_sha_before = sha256_file(manifest)
    started = dt.datetime.now()
    context = ["Date      : %s" % started.isoformat(timespec="seconds"), "Manifest  : %s" % manifest,
               "Images    : %s" % images_root, "Output    : %s" % out]

    # STEP 1 ------------------------------------------------------------------
    say("STEP 1/5  Reading and checking the manifest")
    rows, by_case, problems, n_empty = validate_manifest(read_manifest(manifest))
    if problems:
        stop_with_problems(problems, out, "MANIFEST PROBLEMS", context)
    cases_order = list(by_case)
    for cid in cases_order:
        by_case[cid].sort(key=lambda r: r.img_no)
    n_cases, n_rows = len(cases_order), len(rows)
    say("  OK  %d cases, %d image rows (3 per case)%s" % (
        n_cases, n_rows, "; %d completely empty row(s) ignored" % n_empty if n_empty else ""))

    # STEP 2 ------------------------------------------------------------------
    say("STEP 2/5  Finding the original images (sub-folders included)")
    idx = index_images(images_root)
    say("  Found %d image file(s) in %d folder(s)." % (idx.n_images, idx.n_folders))
    for folder in idx.unreadable:
        say("  WARNING: could not read folder %s" % folder)
    problems = resolve_sources(rows, idx, images_root)
    n_resolved = sum(1 for r in rows if r.source is not None)
    say("  %d of %d images located exactly once; %d problem(s)." % (n_resolved, n_rows, len(problems)))

    # STEP 3 ------------------------------------------------------------------
    say("STEP 3/5  Checking that every source file opens as an image")
    open_problems = probe_images(rows)
    problems += open_problems
    say("  %d of %d located files open correctly." % (n_resolved - len(open_problems), n_resolved))
    if problems:
        stop_with_problems(problems, out, "IMAGE PROBLEMS", context)
    say("  OK  all %d images found exactly once and valid." % n_rows)

    # STEP 4 ------------------------------------------------------------------
    say("STEP 4/5  Building (byte-exact copies, nothing re-encoded)")
    try:
        build_output(out, cases_order, by_case)
    except StopRun:
        raise
    except Exception as exc:
        raise StopRun("the build stopped part-way (%s: %s).\nThe output folder is INCOMPLETE and must not be used. "
                      "Use a new --out folder (or empty this one yourself) and run again." % (type(exc).__name__, exc), 1)

    # STEP 5 ------------------------------------------------------------------
    say("STEP 5/5  Leak and integrity checks")
    log_path = out / "_log" / "build_log.xlsx"
    checks = run_checks(out, rows, cases_order, by_case, manifest, manifest_sha_before, log_path)
    log_path.parent.mkdir()
    info = [("built_at", started.isoformat(timespec="seconds")),
            ("manifest", str(manifest)), ("images_folder", str(images_root)),
            ("cases_built", str(n_cases)), ("images_copied", str(n_rows)), ("text_files_made", str(n_cases)),
            ("zips_made", str(n_cases))]
    write_log(log_path, rows, checks.items, info)

    n_pass, n_fail, n_warn = checks.count("PASS"), checks.count("FAIL"), checks.count("WARN")
    say("")
    say("=" * 78)
    say(" SUMMARY")
    say("=" * 78)
    say("  Cases built    : %d" % n_cases)
    say("  Images copied  : %d" % n_rows)
    say("  Text files     : %d" % n_cases)
    say("  Zips made      : %d" % n_cases)
    say("  Checks         : %d passed, %d failed, %d warning(s)" % (n_pass, n_fail, n_warn))
    say("  Log            : %s" % log_path)
    say("  The log holds the REAL names. Give the blind study only cases/ or zips/, never _log/.")
    if n_fail:
        say("")
        say("  RESULT: %d CHECK(S) FAILED -- DO NOT USE THIS OUTPUT until the failures above are resolved." % n_fail)
        return 1
    say("  RESULT: OK" + (" (read the warning(s) above)" if n_warn else ""))
    return 0


def run():
    try:
        return main()
    except StopRun as exc:
        say("")
        say("STOPPED: %s" % exc)
        return exc.code
    except KeyboardInterrupt:
        say("")
        say("Interrupted. If the output folder was partly built, do not use it.")
        return 130
    except Exception as exc:
        say("")
        say("UNEXPECTED ERROR (%s): %s" % (type(exc).__name__, exc))
        say("If the output folder was partly built, do not use it. Details for the person helping you:")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(run())
