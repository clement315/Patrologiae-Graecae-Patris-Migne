#!/usr/bin/env python3
"""
pg_hexapla.py - Origen's Hexapla in PG 15-16 (Montfaucon's edition, arranged by Drach and
reprinted by Migne): the Greek text of the hexaplaric tables cell by cell (version x verse),
with Migne's column numbers, scan slices, and a link from every cell to the matching reading
in Field, Origenis Hexaplorum quae supersunt (Oxford 1875), through Itkin's digital
transcription (field-hexapla, CC BY 4.0).

    python3 pg_hexapla.py --vol 161 --model <rec model> [--pages 240-260]   (via pg_ocr.sh N hexapla)
    PG 16 is bound in three parts: internal numbers 161, 162, 163.

How Migne prints the Hexapla
  An opening is printed on two pages:
    page "SOTh":  ΣΥΜΜΑΧΟΣ | Ο΄ | ΘΕΟΔΟΤΙΩΝ          (Greek table)
                  SYMMACHUS | LXX INTERPRETES | THEODOTIO   (Latin table)
    page "HebAq": ΤΟ ΕΒΡΑΙΚΟΝ | ΤΟ ΕΒΡΑΙΚΟΝ Ἑλληνικοῖς γράμμασι | ΑΚΥΛΑΣ
                  VERSIO HEBRAICI TEXT. | VULGATA LATINA | AQUILA
  each followed by "Notae et variae lectiones" in two columns.  The Minor Prophets (PG 16.3)
  are set more compactly: Hebrew lemma + verse + Ἀ. Σ. Ο΄. Θ. readings on the left, Latin on the
  right.  Montfaucon's prefaces (PG 15) and the Philosophumena (PG 16.3) are ordinary two-column
  pages: they are listed in prose_pages.txt for the normal pipeline (pg_ocr.sh N <pages>).
  Migne prints no section letters A-D on the Hexapla pages; the position of a cell on the page
  is given as a quarter (A-D, estimated, written ≈B).

Stages (work/PGxxx/hexapla/, output/PGxxx/hexapla/)
  layout  page image (3300 px) -> tesseract (Latin model) for headings, verse numbers, Migne's
          column numbers and the Latin text -> regions (Greek table, Latin table, notes, Minor
          Prophets, prose) -> column images; Hebrew in the Minor Prophets' Greek column is
          blanked out (tesseract heb) before the Greek recognition
  ocr     kraken with our Greek model on every Greek column image (as pg_ocr_volume.py)
  text    Greek lines -> cells; verse numbers resolved across the three columns (tesseract
          reads the bold 1 as 4); every cell linked to the closest reading of Field in the same
          book (Field page, Hebrew verse number, Field's own numbering); differences listed;
          the Hebrew column read with tesseract (heb), unchecked
Output (output/PGxxx/hexapla/)
  PGxxx_hexapla.tsv     one row per cell: page, Migne column, quarter, region, version, verse,
                        Greek text, confidence, Field reference and similarity
  PGxxx_hexapla.jsonl   the same with the lines, the word differences and the suggestions
  PGxxx_hexapla.md      readable: the tables row by row, with the Field reference
  PGxxx_field_diff.tsv  cells that differ from Field: OCR, Field, word differences
  PGxxx_hebrew.tsv      Hebrew column, row by row (tesseract heb, unchecked)
  PGxxx_latin.tsv       Latin tables and notes, region by region (tesseract, unchecked)
  PGxxx_prose.txt       running Greek on Hexapla pages (scholia, chapters printed from a codex)
  prose_pages.txt       pages without the Hexapla layout (run them with the normal pipeline)
  report.txt            page kinds, regions, recognition and Field statistics
  img/                  scan slices: every Greek, Hebrew and Latin column and the notes
                        [kept on this disk only]
"""
import argparse
import collections
import csv
import difflib
import io
import json
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

VERSION = "1.0"           # layout records of 1.0 stay valid
TEXT_VERSION = "1.3"

ROLES = {"gr_soth": ["Σ", "Ο΄", "Θ"], "gr_hebaq": ["Hebr", "Hebr-gr", "Ἀ"]}
LATIN_ROLES = {"la_soth": ["Symm.", "LXX", "Theod."], "la_hebaq": ["Hebr.", "Vulg.", "Aq."]}
QUARTERS = "ABCD"
LATIN_CONF = 60       # mean tesseract confidence (Latin model): Latin text above, Greek below

# heading words as tesseract's Latin model reads them (Greek capitals come out as Latin look-alikes)
HEAD_RE = {
    "GR_SOTH": [r"[A-Z]?YMMA[XNKH]", r"[OEU][AOSU][SOAQU]?T[IL][OAQU0]N", r"EO[AS]OT"],
    "GR_HEBAQ": [r"EB[PR]A[IL]K", r"BPAIK", r"AK[YV][AL][AL]"],
    "LA_SOTH": [r"SYMMA[CG]", r"INTERPRET", r"THEODOT"],
    "LA_HEBAQ": [r"VERSIO", r"HEBRAIC", r"VULGAT", r"LATINA", r"AQUILA"],
}
BOOKS = [  # Montfaucon's Latin names in the running heads -> book names of the Field data
    (r"GENES", "Genesis"), (r"EXOD", "Exodus"), (r"LEVIT", "Leviticus"), (r"NUMER", "Numbers"),
    (r"DEUTER", "Deuteronomy"), (r"JOSU", "Joshua"), (r"JUDIC", "Judges"), (r"RUTH", "Ruth"),
    (r"ESDR", "Ezra"), (r"NEHEM", "Nehemiah"), (r"ESTH", "Esther"), (r"\bJOB\b|^JOB", "Job"),
    (r"PSALM", "Psalms"), (r"PROVERB", "Proverbs"), (r"ECCLES", "Ecclesiastes"),
    (r"CANTIC", "Song_of_Songs"), (r"[HE]?[EI]?SAI|ISAI|ESAI", "Isaiah"), (r"JEREM", "Jeremiah"),
    (r"THREN|LAMENT", "Lamentations"), (r"EZECH", "Ezekiel"), (r"DANIEL", "Daniel"),
    (r"OSE[EA]|HOSE", "Hosea"), (r"JOEL", "Joel"), (r"\bAMOS", "Amos"), (r"ABDI", "Obadiah"),
    (r"JON[AÆ]", "Jonah"), (r"MICH", "Micah"), (r"NAHUM", "Nahum"), (r"HABAC", "Habakkuk"),
    (r"SOPHON", "Zephaniah"), (r"AGG", "Haggai"), (r"ZACH", "Zechariah"), (r"MALACH", "Malachi"),
]
SIGLA_RE = re.compile(r"(Ο΄\.?|Οʹ[.,]?|Ἀ\.|Α΄\.|Σ\.|Θ\.|Οἱ λοιποί[·.,]?|Οἱ Γ΄[.,]?|Ἄλλος[·.,]?|Ε΄\.|ς΄\.|Ζ΄\.|"
                      r"Ἑβρ\.|Alia exempl\.|Aliter:)")
# sigla as kraken reads them in the Minor Prophets ("Ἄλλος," "άλλος," "Οʹ." "Ο." "Σ,")
OCR_SIGLUM = re.compile(r"(?:^|(?<=[\s.,;·)\]]))(?:(Ἀ[ʹ΄]?[.,]|Α[ʹ΄]?[.,]|Σ[ʹ΄]?[.,]|Θ[ʹ΄]?[.,]|Ο[ʹ΄'][.,]?|Ο\.|"
                        r"Οἱ λοιποί[·.,]?|Οἱ Γ[ʹ΄][.,]?|[ἌἈάΆΑἀ]λλος[·.,:]|Ε[ʹ΄][.,]?|[ςϛ][ʹ΄][.,]?)|"
                        r"(Θ|Σ|Ἀ)(?=\s+[α-ωἀ-ῷ]))")
OCR_SIGLUM_NORM = [(r"^[ἌἈάΆΑἀ]λλος", "Ἄλλος"), (r"^Οἱ λοιπ", "λοιποί"), (r"^Οἱ Γ", "Γ΄"), (r"^(Ἀ|Α)", "Ἀ"),
                   (r"^Σ", "Σ"), (r"^Θ", "Θ"), (r"^Ο", "Ο΄"), (r"^Ε", "Ε΄"), (r"^[ςϛ]", "ς΄")]
SIGLUM_OF = {"Ο΄": "Ο΄", "Οʹ": "Ο΄", "Ἀ": "Ἀ", "Α΄": "Ἀ", "Σ": "Σ", "Θ": "Θ", "Οἱ λοιποί": "λοιποί",
             "Οἱ Γ΄": "Γ΄", "Ἄλλος": "Ἄλλος", "Ε΄": "Ε΄", "ς΄": "ς΄", "Ζ΄": "Ζ΄"}


def log(*a):
    print(*a, flush=True)


# ----------------------------------------------------------------- small helpers
def up(t):
    t = t.upper().replace("Æ", "AE").replace("Œ", "OE")
    return re.sub(r"[^A-Z0-9]", "", t)


def upper_share(t):
    letters = [c for c in t if c.isalpha()]
    return sum(c.isupper() for c in letters) / len(letters) if letters else 0.0


def norm_greek(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if "α" <= c <= "ω" or c == "ς" or c == " ")
    return re.sub(r"\s+", " ", s.replace("ς", "σ")).strip()


def letters_only(s):
    return norm_greek(s).replace(" ", "")


def roman_value(s):
    s = s.replace("l", "I").replace("J", "I").replace("H", "II").replace("1", "I").replace("U", "V")
    s = re.sub(r"[^IVXLC]", "", up(s))
    if not s or not re.fullmatch(r"C{0,1}(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", s):
        return None
    vals = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    tot = 0
    for i, c in enumerate(s):
        v = vals[c]
        tot += -v if i + 1 < len(s) and vals[s[i + 1]] > v else v
    return tot if 0 < tot < 200 else None


def number_candidates(tok):
    """Verse number as tesseract reads it -> {value: weight}.  Migne's bold 1 is often read as 4."""
    t = tok.strip().rstrip(".,;:·'’")
    t = t.replace("I", "1").replace("l", "1").replace("|", "1").replace("i", "1") \
         .replace("O", "0").replace("o", "0").replace("S", "5").replace("B", "8")
    if not re.fullmatch(r"\d{1,3}", t):
        return {}
    out = {int(t): 1.0}
    # digits tesseract confuses in Migne's bold figures: 1 -> 4, 2 -> 9, 3 <-> 5, 3 -> 8
    alt = {"4": [("1", 0.7)], "9": [("2", 0.6)], "5": [("3", 0.45)], "3": [("5", 0.45)], "8": [("3", 0.4)]}
    variants = [("", 1.0)]
    for ch in t:
        nxt = []
        for pre, w in variants:
            nxt.append((pre + ch, w))
            for a, wa in alt.get(ch, []):
                nxt.append((pre + a, min(w, wa) * (0.9 if w < 1 else 1)))
        variants = nxt
    for u, w in variants:
        v = int(u)
        out[v] = max(out.get(v, 0), w)
    return {v: w for v, w in out.items() if 0 < v < 200}


def is_number_token(t):
    return bool(re.fullmatch(r"[\dIl|SOoB]{1,3}[.,;:]?", t)) and any(ch.isdigit() for ch in t)


def tess_langs():
    try:
        out = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True).stdout
        return set(out.split()[1:]) if out else set()
    except FileNotFoundError:
        return set()


def tesseract(img, lang, psm=3, extra=()):
    """Words of an image: [{t, x0, y0, x1, y1, c, k=(block, par, line)}]."""
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    try:
        p = subprocess.run(["tesseract", "stdin", "stdout", "--psm", str(psm), "-l", lang, *extra, "tsv"],
                           input=buf.getvalue(), capture_output=True, timeout=180)
    except subprocess.TimeoutExpired:
        return []                       # (a page tesseract cannot finish: treated as having no text)
    rows = csv.DictReader(io.StringIO(p.stdout.decode("utf-8", "replace")), delimiter="\t",
                          quoting=csv.QUOTE_NONE)
    words = []
    for r in rows:
        if r.get("level") == "5" and (r.get("text") or "").strip():
            x0, y0 = int(r["left"]), int(r["top"])
            words.append({"t": r["text"], "x0": x0, "y0": y0, "x1": x0 + int(r["width"]),
                          "y1": y0 + int(r["height"]), "c": float(r["conf"]),
                          "k": [int(r["block_num"]), int(r["par_num"]), int(r["line_num"])]})
    return words


def text_lines(words):
    d = collections.OrderedDict()
    for w in words:
        d.setdefault(tuple(w["k"]), []).append(w)
    out = []
    for ws in d.values():
        ws.sort(key=lambda w: w["x0"])
        out.append({"words": ws, "x0": min(w["x0"] for w in ws), "y0": min(w["y0"] for w in ws),
                    "x1": max(w["x1"] for w in ws), "y1": max(w["y1"] for w in ws),
                    "text": " ".join(w["t"] for w in ws)})
    return out


def white_runs(profile, lo, hi, thr, min_w):
    runs, s = [], None
    for x in range(lo, hi):
        if profile[x] <= thr:
            if s is None:
                s = x
        else:
            if s is not None and x - s >= min_w:
                runs.append((s, x))
            s = None
    if s is not None and hi - s >= min_w:
        runs.append((s, hi))
    return runs


# ----------------------------------------------------------------- page images
class Pages:
    def __init__(self, pdf, height):
        self.pdf, self.height = Path(pdf), height
        try:
            try:
                import pymupdf as fitz
            except ImportError:
                import fitz
            self.doc = fitz.open(str(self.pdf))
            self.fitz = fitz
            self.n = len(self.doc)
        except ImportError:
            self.doc = None
            out = subprocess.run(["pdfinfo", str(self.pdf)], capture_output=True, text=True).stdout
            self.n = int(re.search(r"^Pages:\s+(\d+)", out, re.M).group(1))

    def image(self, pno):
        from PIL import Image
        if self.doc is not None:
            page = self.doc[pno - 1]
            zoom = self.height / page.rect.height
            pix = page.get_pixmap(matrix=self.fitz.Matrix(zoom, zoom), colorspace=self.fitz.csGRAY, alpha=False)
            return Image.frombytes("L", (pix.width, pix.height), pix.samples)
        p = subprocess.run(["pdftoppm", "-f", str(pno), "-l", str(pno), "-gray", "-scale-to-y", str(self.height),
                            "-scale-to-x", "-1", "-png", str(self.pdf)], capture_output=True)
        return Image.open(io.BytesIO(p.stdout)).convert("L")


# ----------------------------------------------------------------- stage 1: layout
def find_bands(words, W):
    """Heading bands of a page: [{y0, y1, kind, words}] (kind GR_SOTH, GR_HEBAQ, LA_SOTH, LA_HEBAQ,
    NOTES, CHAP, HEAD)."""
    if not words:
        return [], 0
    top = min(w["y0"] for w in words)
    hits = []
    for w in words:
        u = up(w["t"])
        if len(u) < 3:
            continue
        for kind, pats in HEAD_RE.items():
            if any(re.search(p, u) for p in pats):
                hits.append((kind, w))
                break
        else:
            if re.search(r"ECT[IL1]?ON|CTIONE|NOT[AEZ]|VARI[AE]", u):
                hits.append(("NOTES", w))
            elif re.search(r"CAPUT|PSALM|CANTIC", u) and upper_share(w["t"]) >= 0.7:
                hits.append(("CHAP", w))
            elif re.search(r"[HN]EXAPL|XAPLOR|SUPERSUNT", u) and upper_share(w["t"]) >= 0.7:
                hits.append(("HEX", w))
    hits.sort(key=lambda h: h[1]["y0"])
    groups = []
    for h in hits:
        if groups and h[1]["y0"] - groups[-1][-1][1]["y0"] < 35:
            groups[-1].append(h)
        else:
            groups.append([h])
    bands = []
    lines = text_lines(words)
    for g in groups:
        y0 = min(w["y0"] for _, w in g)
        y1 = max(w["y1"] for _, w in g)
        kinds = collections.defaultdict(list)
        for k, w in g:
            kinds[k].append(w)
        kind = None
        for k in ("GR_SOTH", "GR_HEBAQ", "LA_SOTH", "LA_HEBAQ"):
            ws = [w for w in kinds.get(k, []) if upper_share(w["t"]) >= 0.6]
            xs = [(w["x0"] + w["x1"]) / 2 for w in ws]
            if len(ws) >= 2 and max(xs) - min(xs) >= 0.2 * W:
                kind = k
                break
        if kind is None and kinds.get("NOTES"):
            ws = kinds["NOTES"]
            ln = [l for l in lines if any(w in l["words"] for w in ws)]
            if any(is_notes_heading(l, W) for l in ln):
                kind = "NOTES"
        if kind is None and (kinds.get("CHAP") or kinds.get("HEX")):
            kind = "HEAD" if y0 - top < 45 else ("CHAP" if kinds.get("CHAP") else None)
        if kind == "GR_HEBAQ":
            sub = [w for w in words if y1 < w["y0"] < y1 + 75 and 0.3 * W < (w["x0"] + w["x1"]) / 2 < 0.7 * W
                   and not is_number_token(w["t"])]
            if sub and not [w for w in words if y1 < w["y0"] < y1 + 75 and is_number_token(w["t"])]:
                y1 = max(w["y1"] for w in sub)
        if kind:
            bw = [w for w in words if y0 - 12 <= (w["y0"] + w["y1"]) / 2 <= y1 + 12]
            bands.append({"y0": y0, "y1": y1, "kind": kind, "text": " ".join(w["t"] for w in sorted(bw, key=lambda w: w["x0"]))})
    return bands, top


def is_notes_heading(l, W):
    """ "Notae et variae lectiones ad cap. IX Exodi." - centred, short, two of its words recognisable."""
    u = up(l["text"])
    keys = sum(bool(re.search(p, u)) for p in (r"VARI", r"ECT[IL1]?ON|CTIONE"))
    centred = abs((l["x0"] + l["x1"]) / 2 - W / 2) < 0.15 * W and l["x1"] - l["x0"] < 0.8 * W
    # (the Philosophumena have footnotes headed "VARIAE LECTIONES" - without "Notae")
    return keys >= 1 and centred and bool(re.search(r"N[O0][LI]?T[AEZ]|ADCAP|CAP[IVXL]|ADPSAL", u))


NUMBERED = {"REG": ["I Samuel", "II Samuel", "I Kings", "II Kings"], "PARALIP": ["I Chronicles", "II Chronicles"],
            "ESDR": ["Ezra", "Nehemiah"]}


def numbered_book(u):
    """ "LIB. II REGUM", "REGUM LIB. III", "I PARALIPOMENON" -> book of the Field data."""
    for key, names in NUMBERED.items():
        m = re.search(key, u)
        if not m:
            continue
        near = u[max(0, m.start() - 14):m.end() + 16]
        for tok in re.findall(r"\b([IVX1l]{1,4}|\d)\b", near):
            n = len(tok) if re.fullmatch(r"[1l]+", tok) else roman_value(tok) if not tok.isdigit() else int(tok)
            if n and 1 <= n <= len(names):
                return names[n - 1]
        return None
    return False


def parse_head(band_text):
    u = band_text.upper().replace("Æ", "AE").replace("Œ", "OE")
    book = None
    nb = numbered_book(u)
    if nb is not False:
        book = nb
    for pat, name in ([] if nb is not False else BOOKS):
        if re.search(pat, re.sub(r"[^A-Z ]", "", u)):
            book = name
            break
    chap = None
    m = re.search(r"(?:CAPUT|CAP\.|PSALMUS|PSALM\.?|CANTICUM)\s*([IVXLCUJH1]{1,7})", u)
    if m:
        chap = roman_value(m.group(1))
    nums = [int(x) for x in re.findall(r"(?<!\d)(\d{1,4})(?!\d)", band_text)]
    return book, chap, nums


def ink_profile(a, y0, y1, x0, x1):
    import numpy as np
    reg = a[max(0, y0):y1, x0:x1] < 140
    return reg.sum(axis=0) if reg.size else np.zeros(max(0, x1 - x0), dtype=int)


def latin_score(words):
    ws = [w for w in words if sum(ch.isalpha() for ch in w["t"]) >= 3]
    if len(ws) < 3:
        return None
    return sum(w["c"] for w in ws) / len(ws)


def column_edges(a, region, words, W, kind, geom):
    """x boundaries [x0, b1, b2, x1] of the three columns of a table region.  The verse numbers
    stand at the left edge of every column; the gutter is the white strip just left of them
    (continuation lines hang ~35 px further left)."""
    y0, y1 = region["y0"], region["y1"]
    nums = [w for w in words if y0 <= w["y0"] < y1 and is_number_token(w["t"])]
    xs = sorted(w["x0"] for w in nums)
    clusters = []
    for x in xs:
        if clusters and x - clusters[-1][-1] < 45:
            clusters[-1].append(x)
        else:
            clusters.append([x])
    clusters = [c for c in clusters if len(c) >= 2]
    g = geom.get(kind)
    # the numbers of the second and third column give the two gutters (on the HebAq page the
    # numbers of the Hebrew column stand at its right end and are not needed)
    big = sorted(sorted(clusters, key=len)[-3:], key=lambda c: c[0])
    meds = [sorted(c)[len(c) // 2] for c in big]
    meds = [m for m in meds if m > 0.25 * W]
    if len(meds) >= 2 and meds[-1] - meds[-2] > 0.18 * W:
        lefts = [None, meds[-2], meds[-1]]
    elif g:
        lefts = g["lefts"]
    else:
        lefts = [None] + [int(W * f) for f in ((0.33, 0.615) if kind.endswith("soth") else (0.43, 0.71))]
    prof = ink_profile(a, y0, y1, 0, W)
    thr = max(1, int(0.004 * (y1 - y0)))
    edges = []
    for L in lefts[1:]:
        runs = white_runs(prof, max(0, L - 140), min(W, L + 5), thr, 8)
        runs = [r for r in runs if r[1] >= L - 90]
        if runs:
            r = max(runs, key=lambda r: r[1])
            edges.append((r[0] + r[1]) // 2 if r[1] - r[0] < 60 else r[1] - 20)
        else:
            edges.append(L - 45)
    x0, x1 = page_bounds(words, W)
    return [x0] + edges + [x1], lefts, len(meds) >= 2


def page_bounds(words, W):
    """Left and right edge of the printed text (lines of the whole page; specks at the edges ignored)."""
    ls = text_lines(words)
    xs0 = sorted(l["x0"] for l in ls if l["x1"] - l["x0"] > 40)
    xs1 = sorted(l["x1"] for l in ls if l["x1"] - l["x0"] > 40)
    if len(xs0) < 5:
        return int(0.03 * W), int(0.97 * W)
    x0 = xs0[max(0, len(xs0) // 50)]
    x1 = xs1[min(len(xs1) - 1, len(xs1) - 1 - len(xs1) // 50)]
    return max(0, x0 - 25), min(W, x1 + 25)


def two_columns(a, region, W):
    """x of the gutter of a two-column region (notes, Minor Prophets, prose)."""
    prof = ink_profile(a, region["y0"], region["y1"], 0, W)
    thr = max(1, int(0.004 * (region["y1"] - region["y0"])))
    runs = white_runs(prof, int(0.38 * W), int(0.62 * W), thr, 8)
    if runs:
        r = min(runs, key=lambda r: abs((r[0] + r[1]) / 2 - W / 2))
        return (r[0] + r[1]) // 2
    seg = prof[int(0.42 * W):int(0.58 * W)]
    return int(0.42 * W) + int(seg.argmin()) if len(seg) else W // 2


def classify_region(a, region, words, W, side, notes_page):
    """Kind of a region that has no heading of its own (top of a page, after a chapter heading)."""
    ws = [w for w in words if region["y0"] <= (w["y0"] + w["y1"]) / 2 < region["y1"]]
    if len(ws) < 4:
        return "empty"
    gx = two_columns(a, region, W)
    left = [w for w in ws if w["x1"] <= gx + 10]
    right = [w for w in ws if w["x0"] >= gx - 10]
    ls, rs, al = latin_score(left), latin_score(right), latin_score(ws)
    # three columns: verse numbers in three groups
    xs = sorted(w["x0"] for w in ws if is_number_token(w["t"]))
    groups = 0
    last = None
    for x in xs:
        if last is None or x - last >= 45:
            groups += 1
        last = x
    if groups >= 3 and side:
        return ("la_" if (al or 0) >= LATIN_CONF else "gr_") + side
    if ls is not None and rs is not None:
        if ls >= LATIN_CONF and rs >= LATIN_CONF:
            return "notes" if notes_page else "latin"
        if ls < LATIN_CONF <= rs:
            # Minor Prophets: the Latin lines begin "1. Hebr. A. S. Vul. ..."; prose has no such lines
            lat_lines = text_lines(right)
            verse_lines = sum(1 for l in lat_lines if re.match(r"^\S{1,3}[.,]\s*(Hebr|Heb|H\.|LXX|A\.|S\.|Vul|Sym|Th)", l["text"]))
            return "prophets" if verse_lines >= 2 else "prose"
        if rs < LATIN_CONF <= ls:
            return "prose"
    if al is not None and al >= LATIN_CONF:
        return "notes" if notes_page else "latin"
    return "other"


def page_layout(pno, img, args, geom, langs):
    """Layout record of one page."""
    import numpy as np
    W, H = img.size
    a = np.asarray(img)
    lang = "lat" if "lat" in langs else "eng"
    words = tesseract(img, lang, psm=3)
    # Google's stamp at the foot of the page
    words = [w for w in words if not re.search(r"Digiti|Google|Goog", w["t"])]
    bands, top = find_bands(words, W)
    bottom = max((w["y1"] for w in words if w["y1"] < 0.965 * H), default=int(0.95 * H))
    head = next((b for b in bands if b["kind"] == "HEAD"), None)
    if head is None:
        hw = [w for w in words if w["y0"] - top < 45]
        if hw:
            head = {"y0": top, "y1": max(w["y1"] for w in hw), "kind": "HEAD",
                    "text": " ".join(w["t"] for w in sorted(hw, key=lambda w: w["x0"]))}
    hbook, hchap, hnums = parse_head(head["text"]) if head else (None, None, [])
    kinds = [b["kind"] for b in bands]
    side = "soth" if ("GR_SOTH" in kinds or "LA_SOTH" in kinds) else \
           "hebaq" if ("GR_HEBAQ" in kinds or "LA_HEBAQ" in kinds) else None
    htxt = up(head["text"]) if head else ""
    hexapla_page = bool(side or "NOTES" in kinds or "CHAP" in kinds or re.search(r"[HN]EXAPLOR|XAPLORUM", htxt)
                        or hbook or re.search(r"CAPUT|PSALM", htxt))
    rec = {"page": pno, "size": [W, H], "top": top, "bottom": bottom,
           "head": {"text": head["text"] if head else "", "book": hbook, "chapter": hchap, "nums": hnums},
           "side": side, "hexapla": hexapla_page, "bands": [b for b in bands if b["kind"] != "HEAD"],
           "regions": [], "numbers": [], "crops": [], "latin": [], "version": VERSION}
    if not hexapla_page:
        rec["kind"] = "prose"
        rec["prose"] = True
        return rec, words
    # regions between the headings
    marks = [b for b in bands if b["kind"] != "HEAD"]
    start = (head["y1"] + 8) if head else top
    cur_kind, cur_chap = None, None
    spans = []
    for b in marks:
        if b["y0"] - start > 30:
            spans.append((start, b["y0"] - 6, cur_kind))
        start = b["y1"] + 8
        cur_kind = {"GR_SOTH": "gr_soth", "GR_HEBAQ": "gr_hebaq", "LA_SOTH": "la_soth",
                    "LA_HEBAQ": "la_hebaq", "NOTES": "notes", "CHAP": None}[b["kind"]]
    if bottom - start > 30:
        spans.append((start, bottom + 6, cur_kind))
    chap_marks = [(b["y0"], parse_head(b["text"])) for b in marks if b["kind"] == "CHAP"]
    notes_page = True          # a two-column Latin region on a Hexapla page holds notes
    for i, (y0, y1, kind) in enumerate(spans):
        region = {"id": i + 1, "y0": int(y0), "y1": int(y1)}
        if kind is None:
            kind = classify_region(a, region, words, W, side, notes_page)
        region["kind"] = kind
        ch = [c for y, c in chap_marks if y <= y0]
        region["chapter"] = ch[-1][1] if ch else None
        region["book"] = ch[-1][0] if ch else None
        region["new_chapter"] = bool(ch)           # a chapter heading above (number possibly unread)
        rec["regions"].append(region)
    rk = {r["kind"] for r in rec["regions"]}
    rec["prose"] = "prose" in rk          # running Greek beside its Latin version (scholion, codex chapter)
    if side:
        rec["kind"] = side
    elif "prophets" in rk:
        rec["kind"] = "prophets"
    elif "prose" in rk:
        rec["kind"] = "prose"
    elif "notes" in rk:
        rec["kind"] = "notes"
    else:
        rec["kind"] = "latin"
    return rec, words


def save_crop(img, box, path, binarize, min_h, mask=()):
    from PIL import Image, ImageDraw
    crop = img.crop(tuple(box))
    if mask:
        dr = ImageDraw.Draw(crop)
        for m in mask:
            dr.rectangle([m[0] - box[0], m[1] - box[1], m[2] - box[0], m[3] - box[1]], fill=255)
    if binarize:
        try:
            from kraken.binarization import nlbin
            crop = nlbin(crop).convert("L")
        except Exception:
            pass
    if crop.height < min_h:
        canvas = Image.new("L", (crop.width, min_h), 255)
        canvas.paste(crop, (0, 0))
        crop = canvas
    crop.save(path)


def hebrew_boxes(img, box, langs):
    """Hebrew words inside a box (tesseract heb): [(x0, y0, x1, y1, text, conf)] on the page."""
    if "heb" not in langs:
        return []
    crop = img.crop(tuple(box))
    out = []
    for w in tesseract(crop, "heb", psm=6):
        heb = sum("א" <= ch <= "ת" for ch in w["t"])
        if heb >= 2 and heb >= 0.6 * len(w["t"]) and w["c"] >= 45:
            out.append((w["x0"] + box[0], w["y0"] + box[1], w["x1"] + box[0], w["y1"] + box[1], w["t"], w["c"]))
    return out


def layout_one(args_d, pno, geom):
    """Worker: layout, number tokens, crops and slices of one page (runs in a process pool)."""
    args = argparse.Namespace(**args_d)
    langs = set(args.langs)
    pages = Pages(args.pdf, args.target_height)
    img = pages.image(pno)
    rec, words = page_layout(pno, img, args, geom, langs)
    work, out = Path(args.work), Path(args.outdir)
    crops_dir, img_dir = work / "crops", out / "img"
    W, H = img.size
    if not rec["hexapla"]:
        return rec
    import numpy as np
    a = np.asarray(img)
    for r in rec["regions"]:
        k = r["kind"]
        y0, y1 = max(0, r["y0"] - args.pad_y), min(H, r["y1"] + args.pad_y)
        if k in ("gr_soth", "gr_hebaq", "la_soth", "la_hebaq"):
            side = k.split("_")[1]
            edges, lefts, read = column_edges(a, r, words, W, k, geom)
            r["edges"] = edges
            r["lefts"] = lefts
            r["lefts_read"] = read
            roles = ROLES.get(k) or LATIN_ROLES[k]
            for ci in range(3):
                x0, x1 = edges[ci], edges[ci + 1]
                box = [int(x0), int(y0), int(x1), int(y1)]
                name = f"p{pno:04d}_r{r['id']}_c{ci + 1}"
                role = roles[ci]
                c = {"crop": name, "region": r["id"], "col": ci + 1, "role": role, "box": box, "kind": k}
                cw = [w for w in words if x0 - 5 <= w["x0"] < x1 - 5 and y0 <= (w["y0"] + w["y1"]) / 2 < y1]
                for w in cw:
                    if is_number_token(w["t"]):
                        # a verse number begins a line (or, in the Hebrew column, ends the Hebrew)
                        line_start = not any(v is not w and v["k"] == w["k"] and v["x0"] < w["x0"] - 5
                                             for v in cw)
                        if line_start or role == "Hebr":
                            rec["numbers"].append({"region": r["id"], "col": ci + 1, "y0": w["y0"], "y1": w["y1"],
                                                   "x0": w["x0"], "t": w["t"]})
                if k.startswith("gr_") and role != "Hebr":
                    save_crop(img, box, crops_dir / f"{name}.png", args.binarize, args.min_seg_height)
                    c["ocr"] = True
                if k.startswith("la_"):
                    rec["latin"].append({"region": r["id"], "col": ci + 1, "role": role,
                                         "lines": [[l["y0"], l["text"]] for l in text_lines(cw)]})
                if not args.no_images:
                    img.crop(tuple(box)).save(img_dir / f"{name}_{slug(role)}.jpg", quality=args.quality)
                    c["img"] = f"{name}_{slug(role)}.jpg"
                rec["crops"].append(c)
        elif k == "prophets":
            gx = two_columns(a, r, W)
            r["gutter"] = gx
            lw = [w for w in words if w["x1"] <= gx + 10 and r["y0"] <= (w["y0"] + w["y1"]) / 2 < r["y1"]]
            x0 = max(0, min((w["x0"] for w in lw), default=int(0.05 * W)) - 20)
            box = [int(x0), int(y0), int(gx), int(y1)]
            name = f"p{pno:04d}_r{r['id']}_c1"
            heb = hebrew_boxes(img, box, langs)
            mask = [(h[0] - 3, h[1] - 3, h[2] + 3, h[3] + 3) for h in heb]
            # verse numbers after the Hebrew lemma; Hebrew left of them is blanked out as well
            for l in text_lines(lw):
                for j, w in enumerate(l["words"]):
                    if is_number_token(w["t"]) and j <= 4:
                        rec["numbers"].append({"region": r["id"], "col": 1, "y0": w["y0"], "y1": w["y1"],
                                               "x0": w["x0"], "t": w["t"]})
                        if j > 0 and not heb:
                            mask.append((l["x0"] - 3, l["y0"] - 3, w["x0"] - 4, l["y1"] + 3))
                        mask.append((w["x0"] - 2, w["y0"] - 2, w["x1"] + 2, w["y1"] + 2))
                        break
            save_crop(img, box, crops_dir / f"{name}.png", args.binarize, args.min_seg_height, mask)
            c = {"crop": name, "region": r["id"], "col": 1, "role": "mixed", "box": box, "kind": k, "ocr": True,
                 "hebrew": [[h[1], h[4], round(h[5], 1)] for h in heb]}
            rw = [w for w in words if w["x0"] >= gx - 10 and r["y0"] <= (w["y0"] + w["y1"]) / 2 < r["y1"]]
            rec["latin"].append({"region": r["id"], "col": 2, "role": "Latin",
                                 "lines": [[l["y0"], l["text"]] for l in text_lines(rw)]})
            if not args.no_images:
                img.crop(tuple(box)).save(img_dir / f"{name}_gr.jpg", quality=args.quality)
                c["img"] = f"{name}_gr.jpg"
                img.crop((int(gx), int(y0), W, int(y1))).save(img_dir / f"p{pno:04d}_r{r['id']}_c2_lat.jpg",
                                                              quality=args.quality)
            rec["crops"].append(c)
        elif k == "prose":
            # continuous Greek beside its Latin version (a scholion, a chapter from a codex): the Greek
            # side is read as running text (PGxxx_prose.txt)
            gx = two_columns(a, r, W)
            rw = [w for w in words if r["y0"] <= (w["y0"] + w["y1"]) / 2 < r["y1"]]
            ls = latin_score([w for w in rw if w["x1"] <= gx + 10]) or 100
            rs = latin_score([w for w in rw if w["x0"] >= gx - 10]) or 100
            px0, px1 = page_bounds(words, W)
            box = [int(px0), int(y0), int(gx), int(y1)] if ls < rs else [int(gx), int(y0), int(px1), int(y1)]
            name = f"p{pno:04d}_r{r['id']}_c1"
            save_crop(img, box, crops_dir / f"{name}.png", args.binarize, args.min_seg_height)
            c = {"crop": name, "region": r["id"], "col": 1, "role": "prose", "box": box, "kind": k, "ocr": True}
            if not args.no_images:
                img.crop(tuple(box)).save(img_dir / f"{name}_prose.jpg", quality=args.quality)
                c["img"] = f"{name}_prose.jpg"
            rec["crops"].append(c)
        elif k in ("notes", "other"):
            rw = [w for w in words if r["y0"] <= (w["y0"] + w["y1"]) / 2 < r["y1"]]
            rec["latin"].append({"region": r["id"], "col": 0, "role": k,
                                 "lines": [[l["y0"], l["text"]] for l in text_lines(rw)]})
            if not args.no_images and y1 - y0 > 20:
                img.crop((0, int(y0), W, int(y1))).save(img_dir / f"p{pno:04d}_r{r['id']}_{k}.jpg",
                                                        quality=args.quality)
    # the Hebrew column (tesseract heb, unchecked)
    for c in rec["crops"]:
        if c["role"] == "Hebr" and "heb" in langs:
            cw = tesseract(img.crop(tuple(c["box"])), "heb", psm=4)
            c["hebrew"] = [[l["y0"] + c["box"][1], l["text"]] for l in text_lines(cw)
                           if sum("א" <= ch <= "ת" for ch in l["text"]) >= 2]
    if args.preview:
        preview(img, rec, Path(args.work) / "previews" / f"p{pno:04d}.jpg")
    return rec


def slug(role):
    return {"Σ": "S", "Ο΄": "O", "Θ": "Th", "Hebr": "Hebr", "Hebr-gr": "Hgr", "Ἀ": "A", "Symm.": "latS",
            "LXX": "latO", "Theod.": "latTh", "Hebr.": "latHebr", "Vulg.": "latVulg", "Aq.": "latA"}.get(role, "x")


def preview(img, rec, path):
    from PIL import ImageDraw
    path.parent.mkdir(parents=True, exist_ok=True)
    s = 1000.0 / img.height
    pv = img.convert("RGB").resize((int(img.width * s), 1000))
    dr = ImageDraw.Draw(pv)
    col = {"gr_soth": (0, 160, 0), "gr_hebaq": (0, 160, 0), "la_soth": (200, 0, 0), "la_hebaq": (200, 0, 0),
           "notes": (0, 0, 220), "prophets": (0, 150, 150), "other": (150, 150, 150), "empty": (200, 200, 200)}
    for c in rec["crops"]:
        b = [v * s for v in c["box"]]
        dr.rectangle(b, outline=(255, 140, 0) if c["role"] == "Hebr" else col.get(c["kind"], (0, 0, 0)), width=2)
    for r in rec["regions"]:
        dr.rectangle([2, r["y0"] * s, 8, r["y1"] * s], fill=col.get(r["kind"], (0, 0, 0)))
    for n in rec["numbers"]:
        dr.rectangle([n["x0"] * s - 2, n["y0"] * s, n["x0"] * s, n["y1"] * s], fill=(255, 0, 255))
    pv.save(path, quality=80)


def stage_layout(args, pages, work, outdir):
    lf = work / "layout.jsonl"
    done = set()
    if lf.exists():
        for line in lf.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("version") == VERSION:
                    done.add(r["page"])
    todo = [p for p in pages if p not in done]
    log(f"[layout] {len(pages)} pages requested, {len(done & set(pages))} already done, {len(todo)} to do")
    if not todo:
        return
    (work / "crops").mkdir(parents=True, exist_ok=True)
    (outdir / "img").mkdir(parents=True, exist_ok=True)
    langs = tess_langs()
    if not langs:
        sys.exit("tesseract is not installed:  sudo apt-get install -y tesseract-ocr tesseract-ocr-lat tesseract-ocr-heb")
    log(f"[layout] tesseract languages: {'lat' if 'lat' in langs else 'eng (install tesseract-ocr-lat for better Latin)'}"
        f"{', heb' if 'heb' in langs else ' (no heb: Hebrew column not read; install tesseract-ocr-heb)'}")
    args_d = {"pdf": str(args.pdf), "target_height": args.target_height, "work": str(work), "outdir": str(outdir),
              "binarize": args.binarize, "min_seg_height": args.min_seg_height, "pad_y": args.pad_y,
              "no_images": args.no_images, "quality": args.quality, "preview": args.previews,
              "langs": sorted(langs)}
    geom = {}
    t0 = time.time()
    from concurrent.futures import ProcessPoolExecutor, as_completed
    n_done, failed = 0, []
    with open(lf, "a", encoding="utf-8") as fh, ProcessPoolExecutor(max_workers=args.jobs) as ex:
        # pages are handed out a few at a time; every finished page is written at once (a re-run resumes)
        pending = {}
        queue = list(todo)
        while queue or pending:
            while queue and len(pending) < args.jobs * 3:
                p = queue.pop(0)
                pending[ex.submit(layout_one, args_d, p, dict(geom))] = p
            done_f = next(as_completed(pending))
            p = pending.pop(done_f)
            try:
                rec = done_f.result()
            except Exception as e:
                failed.append(p)
                log(f"[layout] p{p}: {type(e).__name__}: {e} - left out (a re-run tries it again)")
                continue
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            n_done += 1
            for r in rec["regions"]:
                if r.get("lefts") and r.get("lefts_read"):      # typical column positions
                    g = geom.setdefault(r["kind"], {"all": []})
                    g["all"].append(r["lefts"])
                    last = g["all"][-40:]
                    g["lefts"] = [None] + [sorted(v[j] for v in last)[len(last) // 2] for j in (1, 2)]
            if n_done % 10 == 0 or n_done == len(todo) or n_done <= 2:
                el = time.time() - t0
                log(f"[layout] {n_done}/{len(todo)} pages  ({el / n_done:.1f} s/page)  last: p{p} ({rec['kind']}, "
                    f"{len(rec['regions'])} regions, {sum(1 for c in rec['crops'] if c.get('ocr'))} Greek columns)")
    if failed:
        log(f"[layout] WARNING: {len(failed)} page(s) failed: {failed[:20]}")


# ----------------------------------------------------------------- stage 2: kraken
def stage_ocr(args, pages, work):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from pg_ocr_volume import run_limited, xml_complete
    crops_dir = work / "crops"
    page_set = set(pages)
    crops = sorted(c for c in crops_dir.glob("p*_r*_c*.png") if int(c.stem[1:5]) in page_set)
    todo = [c for c in crops if not xml_complete(c.with_suffix(".xml"))]
    log(f"[ocr] {len(crops)} column images, {len(todo)} still to recognise")
    t0 = time.time()
    for i in range(0, len(todo), args.chunk):
        chunk = todo[i:i + args.chunk]
        cmd = ["kraken", "-d", args.device, "-x"]
        for c in chunk:
            cmd += ["-i", str(c), str(c.with_suffix(".xml"))]
        cmd += ["segment", "-bl", "ocr", "-m", str(args.model), "-B", str(args.ocr_batch)]
        rc = run_limited(cmd, args.col_timeout * len(chunk) // 8 + 120)
        if rc == "timeout":
            log(f"[ocr] kraken stopped on the chunk starting {chunk[0].name} - its columns one by one")
            for c in chunk:
                if not xml_complete(c.with_suffix(".xml")):
                    one = ["kraken", "-d", args.device, "-x", "-i", str(c), str(c.with_suffix(".xml")),
                           "segment", "-bl", "ocr", "-m", str(args.model), "-B", str(args.ocr_batch)]
                    if run_limited(one, args.col_timeout) == "timeout":
                        log(f"[ocr] {c.name}: kraken hangs on this column - left out")
        elif rc != 0:
            log(f"[ocr] kraken returned {rc} for the chunk starting {chunk[0].name}")
        n = min(i + args.chunk, len(todo))
        log(f"[ocr] {n}/{len(todo)} columns  ({(time.time() - t0) / max(n, 1):.1f} s/column)")
    missing = [c.name for c in crops if not xml_complete(c.with_suffix(".xml"))]
    if missing:
        log(f"[ocr] WARNING: {len(missing)} column(s) failed: {missing[:5]} ...")


# ----------------------------------------------------------------- Field (Itkin's transcription)
class Field:
    def __init__(self, root):
        self.entries = []
        self.by_book = collections.defaultdict(list)
        for f in sorted(Path(root).glob("data/*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            for key, es in d["verses"].items():
                for e in es:
                    t = e.get("t", "")
                    n = letters_only(re.sub(r"\^\d+", "", t))
                    if len(n) < 4:
                        continue
                    i = len(self.entries)
                    self.entries.append({"book": d["book"], "key": key, "field": e.get("field", key), "vol": d.get("vol"),
                                         "pg": e.get("pg"), "leaf": e.get("leaf"), "fn": e.get("fn", []),
                                         "t": t, "n": n, "segs": self.segments(t) + self.segments_main(t)})
                    self.by_book[d["book"]].append(i)
        self.index = {}
        for b, ids in self.by_book.items():
            idx = collections.defaultdict(set)
            for i in ids:
                n = self.entries[i]["n"]
                for j in range(len(n) - 2):
                    idx[n[j:j + 3]].add(i)
            self.index[b] = idx
        self.books = sorted(self.by_book)

    @staticmethod
    def segments(t):
        """[(sigla, text)]: the readings of an entry by version ("Ἀ. Σ. ..." = both)."""
        t = re.sub(r"\^\d+", "", t)
        parts = SIGLA_RE.split(t)
        out, cur = [], []
        for p in parts:
            if not p or not p.strip():
                continue
            m = SIGLA_RE.fullmatch(p.strip())
            if m:
                s = p.strip().rstrip(".·,:")
                cur.append(SIGLUM_OF.get(s, s))
            else:
                out.append((tuple(cur) or ("?",), p.strip(" ,;·")))
                cur = []
        return [(s, x, letters_only(x)) for s, x in out if letters_only(x)]

    @classmethod
    def segments_main(cls, t):
        """The readings without Field's insertions in brackets ("σὲ αἰνέσαισαν (Ἀ. ...) οἱ ἀδελφοί"):
        Montfaucon prints the reading itself and the other versions apart."""
        t2 = re.sub(r"\^\d+", "", t)
        for _ in range(3):
            t2 = re.sub(r"[(\[][^()\[\]]*[)\]]", " ", t2)
        if t2 == re.sub(r"\^\d+", "", t):
            return []
        return cls.segments(t2)

    @staticmethod
    def matched(n, m):
        sm = difflib.SequenceMatcher(None, n, m, autojunk=False)
        return sum(b.size for b in sm.get_matching_blocks() if b.size >= 3)

    @classmethod
    def score(cls, n, m):
        """Share of the OCR letters found in the Field text (finds the entry)."""
        return cls.matched(n, m) / len(n) if n and m else 0.0

    @classmethod
    def sym(cls, n, m):
        """Similarity of the OCR cell and one Field reading (both ways)."""
        return 2 * cls.matched(n, m) / (len(n) + len(m)) if n and m else 0.0

    def best(self, n, books, k=12, near=None):
        """Best entry for the letters n in the given books.  near = (chapter, verse) in Migne's
        numbering: entries of that chapter (+-1, either numbering) are preferred."""
        cand = collections.Counter()
        tg = {n[j:j + 3] for j in range(len(n) - 2)}
        for b in books:
            idx = self.index.get(b, {})
            for t in tg:
                s = idx.get(t)
                if s and len(s) < 2500:
                    cand.update(s)
        best = (0.0, None, 0.0)
        for i, _ in cand.most_common(k):
            e = self.entries[i]
            sc = self.score(n, e["n"])
            bonus = 0.0
            if near and near[0]:
                chs = {int(x.split(":")[0]) for x in (e["key"], e["field"]) if re.match(r"\d+:", str(x))}
                if any(abs(c - near[0]) <= 1 for c in chs):
                    bonus += 0.12
                    if near[1] and any(str(x) == f"{c}:{near[1]}" for x in (e["key"], e["field"]) for c in chs):
                        bonus += 0.1
            if sc + bonus > best[0] + best[2]:
                best = (sc, i, bonus)
        return best[0], best[1]

    def global_book(self, n):
        sc, i = self.best(n, self.books, k=8)
        return (self.entries[i]["book"], sc) if i is not None else (None, 0)

    @classmethod
    def window(cls, n, txt):
        """The run of words of txt most like the OCR letters n (Montfaucon often cites only part of
        the reading Field gives in full)."""
        w = txt.split()
        lw = [letters_only(x) for x in w]
        best = (0.0, txt)
        target = len(n)
        for i in range(len(w)):
            acc = ""
            for j in range(i, len(w)):
                acc += lw[j]
                if len(acc) > 1.6 * target + 6:
                    break
                if len(acc) >= 0.5 * target:
                    sc = cls.sym(n, acc)
                    if sc > best[0]:
                        best = (sc, " ".join(w[i:j + 1]).strip(" ,;·(")
                                if j + 1 < len(w) else " ".join(w[i:]))
        return best

    def segment_for(self, i, version, n, partial=False):
        """The reading of entry i for this version (Σ, Ο΄, Θ, Ἀ) and its similarity to the cell;
        the whole entry if no single reading fits better."""
        e = self.entries[i]
        best = (self.sym(n, e["n"]), re.sub(r"\^\d+", "", e["t"]))
        vs = version.split("+")
        for sig, txt, sn in e["segs"]:
            if version == "mixed" or "?" in vs or "Ἄλλος" in vs or any(v in sig for v in vs) or "?" in sig or \
                    ("Ο΄" not in vs and ("λοιποί" in sig or "Γ΄" in sig)) or "Ἄλλος" in sig or \
                    ("λοιποί" in vs and "Ο΄" not in sig):
                sc = self.sym(n, sn)
                if sc > best[0]:
                    best = (sc, txt)
                if partial and len(n) >= 6 and len(sn) > len(n) * 1.3:
                    wsc, wtxt = self.window(n, txt)
                    if wsc > best[0] + 0.05:
                        best = (wsc, wtxt)
        return best


def siglum_name(s):
    for pat, name in OCR_SIGLUM_NORM:
        if re.match(pat, s):
            return name
    return s


# "Ἄλλος," (another version) and "Οἱ λοιποί" inside a cell of the tables, as kraken reads them
TABLE_MARK = re.compile(r"(?:^|(?<=[\s.,;·]))([ἌἈἊἃἍΑἀἄά]\s?λ[λδ]?(?:ος|ως)?[.,·:]|[ΛA]λλος[.,·]|Οἱ\s?[ΛλΧ]οιπο[ὶί][.,·]?)(?=\s|$)")


def split_table_cell(c):
    """A cell of the tables: the column's reading, then readings of other versions ("Ἄλλος, ...") -
    one part each; the version stays the column's, the siglum is kept, Field is matched freely."""
    t = c["text"]
    ms = [m for m in TABLE_MARK.finditer(t) if m.start() > 0]
    if not ms:
        return [c]
    out = []
    bounds = [(0, ms[0].start(), "", None)] + [
        (m.end(), ms[k + 1].start() if k + 1 < len(ms) else len(t), m.group(1),
         "λοιποί" if "οιπ" in m.group(1) else "Ἄλλος") for k, m in enumerate(ms)]
    for k, (a, b, raw, mv) in enumerate(bounds):
        body = t[a:b].strip(" ,;·")
        if not letters_only(body):
            continue
        toks = set(body.split())
        out.append({**c, "text": body, "siglum": raw, "part": k, "match_version": mv or c["version"],
                    "words": [w for w in c.get("words", []) if w[0] in toks], "_ctx": letters_only(t)})
    return out or [c]


def suspect_regions(layout, cells):
    """Regions laid out as a Greek table that are something else: the notes running on from the
    previous page, or a block of text (Montfaucon's prefaces, "Ex versione LXX ... ex cod. Colb.")
    after a chapter heading.  Only regions without a table heading directly above are judged."""
    by = collections.defaultdict(list)
    for c in cells:
        by[(c["page"], c["region"])].append(c)
    bad = {}
    for (p, rid), cs in by.items():
        rec = layout[p]
        reg = next((r for r in rec["regions"] if r["id"] == rid), None)
        if reg is None or not reg["kind"].startswith("gr_"):
            continue
        above = [b for b in rec.get("bands", []) if b["y1"] <= reg["y0"] + 5]
        if above and above[-1]["kind"].startswith("GR_"):
            continue
        cs2 = [c for c in cs if c["version"] != "Hebr-gr"] or cs
        mean_len = sum(len(c["text"]) for c in cs2) / len(cs2)
        segs = sorted(c.get("field_seg_score") or 0 for c in cs2)
        med = segs[len(segs) // 2]
        prev = layout.get(p - 1)
        if not above and prev and prev["regions"] and prev["regions"][-1]["kind"] == "notes" and med < 0.5:
            bad[(p, rid)] = f"continues the notes of p. {p - 1}"
        elif mean_len >= 45 and med < 0.3:
            bad[(p, rid)] = "text block, not a table (no table heading above; nothing like Field)"
    return bad


def merge_continuations(cells):
    """A table cell broken over a row whose number was not resolved ("πορ-" / "φύρα ..."): joined again."""
    out = []
    for c in cells:
        p = out[-1] if out else None
        if p and c["kind"].startswith("gr_") and p["crop"] == c["crop"] and c["verse"] is None and \
                c["verse_from"] in ("read", "continued") and \
                (p["text"].endswith("-") or (not re.search(r"[.·;:)\]]$", p["text"]) and c["text"][:1].islower())):
            p["text"] = join_lines([p["text"], c["text"]])
            p["lines"] = p["lines"] + c["lines"]
            p["words"] = p.get("words", []) + c.get("words", [])
            p["merged"] = p.get("merged", 0) + 1
            continue
        out.append(c)
    return out


def split_prophets(c):
    """A Minor Prophets cell holds the readings of several versions ("Ἀ. ... Σ. ... Ο΄. ..."): one cell per
    reading, version = its siglum ("Ἀ+Σ" where one reading has two).  A short garbled start before the
    first siglum (Hebrew read as Greek, "εανηγ τῶν") is set aside as hebrew_residue."""
    t = c["text"]
    ms = list(OCR_SIGLUM.finditer(t))
    if not ms:
        return [c]
    parts, residue = [], ""
    pre = t[:ms[0].start()].strip(" ,;·")
    if pre:
        first = c["lines"][0] if c.get("lines") else None
        garbled = first is not None and first[2] < 0.8 and pre in first[1]
        if garbled or (len(pre) <= 12 and len(pre.split()) <= 2):
            residue = pre
        else:
            parts.append((["?"], "", pre))
    sigs, raw = [], ""
    for k, m in enumerate(ms):
        end = ms[k + 1].start() if k + 1 < len(ms) else len(t)
        body = t[m.end():end].strip(" ,;·")
        g = m.group(1) or m.group(2)
        sigs.append(siglum_name(g))
        raw = (raw + " " + g).strip()
        if letters_only(body):
            parts.append((sigs, raw, body))
            sigs, raw = [], ""
    if sigs and parts:          # siglum at the very end: belongs to nothing that was read
        residue = (residue + " " + raw).strip()
    if not parts:
        return [c]
    out = []
    for k, (sg, raw, body) in enumerate(parts):
        toks = set(body.split())
        d = {**c, "text": body, "version": "+".join(dict.fromkeys(sg)), "siglum": raw, "part": k,
             "words": [w for w in c.get("words", []) if w[0] in toks], "_ctx": letters_only(t)}
        if k == 0 and residue:
            d["hebrew_residue"] = residue
        out.append(d)
    return out


def word_diff(ocr, field_txt):
    a = norm_greek(ocr).split()
    b = norm_greek(field_txt).split()
    ao, bo = ocr.split(), field_txt.split()
    out = []
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        out.append({"op": op, "ocr": " ".join(ao[i1:i2]) if len(ao) == len(a) else " ".join(a[i1:i2]),
                    "field": " ".join(bo[j1:j2]) if len(bo) == len(b) else " ".join(b[j1:j2])})
    return out


# ----------------------------------------------------------------- stage 3: text
def resolve_rows(tokens):
    """tokens: [(y_center, y_bottom, col, text)] of one region -> rows [{y, ybot, toks, verse, raw}] with
    the verse numbers resolved: the columns vote (tesseract often reads the bold 1 as 4), and the
    numbers must rise down the region."""
    rows = []
    for y, yb, col, t in sorted(tokens):
        if rows and y - rows[-1]["y"] < 22:
            rows[-1]["toks"].append((col, t))
            rows[-1]["ybot"] = max(rows[-1]["ybot"], yb)
        else:
            rows.append({"y": y, "ybot": yb, "toks": [(col, t)]})
    for r in rows:
        votes = collections.Counter()
        for _, t in r["toks"]:
            for v, w in number_candidates(t).items():
                votes[v] += w
        r["votes"] = votes
        r["raw"] = "/".join(t for _, t in r["toks"])
    # dynamic programming: state = last verse chosen so far (0 = none yet); a row may stay unread
    states = {0: (0.0, [])}
    for r in rows:
        new = {}
        for last, (sc, path) in states.items():
            # row left without a number
            cand = (sc - 0.05, path + [None])
            if last not in new or cand[0] > new[last][0]:
                new[last] = cand
            for v, w in r["votes"].items():
                if last and v <= last:
                    continue
                gain = w + (0.3 if last and v == last + 1 else 0.0) - (0.2 if last and v > last + 6 else 0.0)
                cand = (sc + gain, path + [v])
                if v not in new or cand[0] > new[v][0]:
                    new[v] = cand
        states = new
    best = max(states.values(), key=lambda t: t[0])[1] if rows else []
    for r, v in zip(rows, best):
        r["verse"] = v
    for i, r in enumerate(rows):
        if r["verse"] is None and 0 < i < len(rows) - 1:
            a, b = rows[i - 1]["verse"], rows[i + 1]["verse"]
            if a and b and b - a == 2:
                r["verse"] = a + 1
                r["inferred"] = True
    return rows


GARBLED_NUMBER = re.compile(r"^\s*([^\s.,·]{1,5})[.,·]+\s+(\S.*)$")


def strip_number(txt, table=True):
    """A verse number at the start of a Greek line (read as Greek letters, e.g. "ΙΕ." for 15) is cut off.
    In the tables a cell never begins with a siglum, so "Θ." there is a misread number too."""
    m = re.match(r"^\s*([^\s]{1,5}?)[.,·]+\s*(.*)$", txt)
    if m and len(m.group(1)) <= 4 and (table or not re.fullmatch(r"(Ἀ|Σ|Θ|Ο΄|Οʹ|Οἱ|Ε΄|ς΄|Ἄλλος)", m.group(1))):
        return m.group(2).lstrip(" .,·"), m.group(1)
    return txt.lstrip(" .,·"), None


def garbled_row_start(txt):
    """A line that begins with a verse number tesseract did not read (kraken: "ΛθΙΘ. Πτωχός ...")."""
    m = GARBLED_NUMBER.match(txt)
    if not m:
        return False
    tok = m.group(1)
    if "ʹ" in tok or "΄" in tok or re.fullmatch(r"(Ἀ|Σ|Οἱ|Ἄλλος|Ἀλλ|Ἄλλ)", tok):
        return False                    # sigla: Ε΄ (Quinta), ϛ΄ (Sexta) ...
    upper = sum(ch.isupper() or ch.isdigit() or ch.isascii() for ch in tok)     # Latin letters: a misread digit
    lower = sum(ch.islower() and not ch.isascii() for ch in tok)
    return upper >= 1 and lower <= 1 and (upper >= 2 or len(tok) == 1)


def join_lines(lines):
    out = ""
    for l in lines:
        l = l.strip()
        if not l:
            continue
        if out.endswith("-") and len(out) > 1 and out[-2].isalpha():
            out = out[:-1] + l
        else:
            out = (out + " " + l).strip()
    return out


def pagecols_fit(layout):
    """Migne column numbers (left, right) of every page from the numbers in the running heads."""
    pages = sorted(layout)
    votes = {}
    for p in pages:
        v = collections.Counter()
        for n in layout[p]["head"]["nums"]:
            if 1 <= n <= 9999:
                # Migne's left columns have odd numbers
                v[(n if n % 2 else n - 1) - 2 * p] += 1
        votes[p] = v
    cols = {}
    for k, p in enumerate(pages):
        tot = collections.Counter()
        for q in pages:
            if abs(q - p) <= 12:
                tot.update(votes[q])
        if tot:
            c, _ = tot.most_common(1)[0]
            cols[p] = (2 * p + c, 2 * p + c + 1)
    return cols


def stage_text(args, pages, work, outdir):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from pg_ocr_volume import read_lines, xml_complete
    tag = f"PG{args.vol:03d}"
    label = {161: "PG 16.1", 162: "PG 16.2", 163: "PG 16.3"}.get(args.vol, f"PG {args.vol}")
    layout = {}
    lf = work / "layout.jsonl"
    for line in lf.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            layout[r["page"]] = r
    pset = set(pages)
    plist = [p for p in sorted(layout) if p in pset]
    if not plist:
        sys.exit("[text] no laid-out pages - run the layout stage first")
    fpath = args.field
    log(f"[text] Field data: {fpath}")
    field = Field(fpath)
    log(f"[text] {len(field.entries)} Field readings in {len(field.books)} books")
    cols = pagecols_fit(layout)
    cells = []
    hebrew_rows = []
    latin_rows = []
    suspect = []
    prose_rows = []
    last_verse = {}          # (page kind, column) -> last verse on the previous page of that kind
    chap_state = {}          # page kind -> last chapter (Migne's numbering)
    for p in plist:
        rec = layout[p]
        if not rec["hexapla"]:
            continue
        W, H = rec["size"]
        pkind = rec.get("side") or rec["kind"]
        if rec["head"].get("chapter"):
            chap_state[pkind] = rec["head"]["chapter"]
        for lt in rec["latin"]:
            for y, t in lt["lines"]:
                latin_rows.append([p, lt["region"], lt["col"], lt["role"], y, t])
        for c in rec["crops"]:
            if c["role"] == "prose":
                xml = work / "crops" / f"{c['crop']}.xml"
                if xml_complete(xml):
                    ls_ = [l for l in read_lines(xml) if l[1] >= args.drop_conf]
                    prose_rows.append((p, c["region"], c.get("img", ""), join_lines([l[0] for l in ls_]),
                                       sum(l[1] for l in ls_) / max(1, len(ls_))))
        for r in rec["regions"]:
            if r.get("new_chapter"):
                chap_state[pkind] = r.get("chapter")      # None if the heading's number was not read
            chapter = chap_state.get(pkind)
            if not r["kind"].startswith("gr_") and r["kind"] != "prophets":
                continue
            toks = [((n["y0"] + n["y1"]) / 2, n["y1"], n["col"], n["t"]) for n in rec["numbers"] if n["region"] == r["id"]]
            rows = resolve_rows(toks)
            crops = [c for c in rec["crops"] if c["region"] == r["id"] and c["role"] != "prose"]
            for c in crops:
                ckey = (pkind, c["col"])
                lines = []
                if c.get("ocr"):
                    xml = work / "crops" / f"{c['crop']}.xml"
                    if not xml_complete(xml):
                        suspect.append([p, c["crop"], "", "not recognised", ""])
                        continue
                    for txt, conf, x, y, words in read_lines(xml):
                        py = c["box"][1] + y
                        if conf < args.drop_conf:
                            suspect.append([p, c["crop"], f"{conf:.3f}", "low confidence", txt])
                            continue
                        lines.append({"t": txt, "conf": conf, "y": py, "words": words})
                elif c["role"] == "Hebr":
                    for y, t in c.get("hebrew", []):
                        lines.append({"t": t, "conf": None, "y": y + 30, "words": []})
                else:
                    continue
                # lines -> rows: a line belongs to the last row whose number stands at or above it
                groups = collections.OrderedDict()
                table = r["kind"].startswith("gr_")
                sub = {}
                for ln in sorted(lines, key=lambda l: l["y"]):
                    ri = None
                    for k, row in enumerate(rows):
                        if ln["y"] >= row["ybot"] - 30:
                            ri = k
                    # (kraken's baseline lies 4-23 px above the foot of tesseract's number box)
                    anchor = ri is not None and -30 <= ln["y"] - rows[ri]["ybot"] <= 12 and \
                        any(col == c["col"] for col, _ in rows[ri]["toks"])
                    t = ln["t"]
                    if ri is not None and -30 <= ln["y"] - rows[ri]["ybot"] <= 12 and \
                            re.fullmatch(r"\S{1,4}[.,·]*", t.strip()) and c["role"] != "Hebr":
                        continue        # only the verse number (e.g. "16." read as "Τβ.") on this line
                    if anchor and c["role"] != "Hebr":
                        t, _ = strip_number(t, table)
                        sub[ri] = 0
                    elif ri is not None and -30 <= ln["y"] - rows[ri]["ybot"] <= 12 and c["role"] != "Hebr":
                        t2, cut = strip_number(t, table)
                        if cut and len(cut) <= 3 and cut.upper() == cut:
                            t = t2
                    elif table and c["role"] != "Hebr" and garbled_row_start(t) and (ri is None or sub.get(ri, 0) < 9):
                        # a row whose number tesseract missed: a row of its own, verse from Field later
                        sub[ri] = sub.get(ri, 0) + 1
                        t, _ = strip_number(t, table)
                    if not table and anchor:
                        # Minor Prophets: Hebrew left of the verse number that was not blanked out
                        m = re.search(r"(Ἀ\.|Ἀ,|Σ[.,]|Θ[.,]|Ο[ʹ΄][.,]?|Οἱ λοιπο|Ἄλλος|Ε[ʹ΄])", t)
                        if m and 0 < m.start() <= 30:
                            t = t[m.start():]
                    groups.setdefault((ri, sub.get(ri, 0)), []).append({**ln, "t": t})
                for (ri, sb), lns in groups.items():
                    text = join_lines([l["t"] for l in lns])
                    if c["role"] == "Hebr":
                        verse = rows[ri]["verse"] if ri is not None else last_verse.get(ckey)
                        hebrew_rows.append([p, r["id"], verse, " | ".join(l["t"] for l in lns)])
                        continue
                    lo = letters_only(text)
                    if len(lo) < 2 or lo in ("ο", "οο") or (c["role"] == "Hebr-gr" and (
                            re.search(r"ελληνικ|γραμμασ", lo) or
                            difflib.SequenceMatcher(None, lo[:20], "ελληνικοισγραμμασι").ratio() >= 0.45)):
                        continue        # headings: "Ο΄." and the second line "Ἑλληνικοῖς γράμμασι"
                    if sb:
                        verse, how = None, "not read"
                    elif ri is None:
                        verse, how = last_verse.get(ckey), "continued"
                    else:
                        verse, how = rows[ri]["verse"], "inferred" if rows[ri].get("inferred") else "read"
                    confs = [l["conf"] for l in lns if l["conf"] is not None]
                    ymid = sum(l["y"] for l in lns) / len(lns)
                    xmid = (c["box"][0] + c["box"][2]) / 2
                    lc, rc = cols.get(p, (None, None))
                    left_share = max(0, min(c["box"][2], W / 2) - c["box"][0]) / max(1, c["box"][2] - c["box"][0])
                    mcol = (f"{lc}" if left_share > 0.7 else f"{rc}" if left_share < 0.3 else f"{lc}/{rc}") if lc else ""
                    q = (ymid - rec["top"]) / max(1, rec["bottom"] - rec["top"])
                    cells.append({
                        "page": p, "migne_col": mcol, "quarter": "≈" + QUARTERS[min(3, max(0, int(q * 4)))],
                        "region": r["id"], "kind": r["kind"], "page_kind": pkind, "version": c["role"],
                        "row": (ri if ri is not None else -1) + sb / 10, "verse": verse, "verse_from": how,
                        "verse_raw": rows[ri]["raw"] if ri is not None and not sb else "", "chapter_migne": chapter,
                        "book_head": r.get("book") or rec["head"].get("book"),
                        "text": text, "conf": round(sum(confs) / len(confs), 4) if confs else None,
                        "lines": [[round(l["y"]), l["t"], round(l["conf"], 4)] for l in lns],
                        "words": [w for l in lns for w in l["words"]], "crop": c["crop"], "img": c.get("img", ""),
                        "y": round(ymid)})
                vs = [rows[k]["verse"] for k, sb in groups if k is not None and not sb and rows[k]["verse"]]
                if vs:
                    last_verse[ckey] = vs[-1]
    log(f"[text] {len(cells)} Greek cells on {len({c['page'] for c in cells})} pages")

    link_and_write(args, outdir, tag, label, layout, plist, cells, hebrew_rows, latin_rows, suspect, cols, field, prose_rows)


def link_and_write(args, outdir, tag, label, layout, plist, cells, hebrew_rows, latin_rows, suspect, cols, field, prose_rows):
    # book of every page: Field votes (long cells, all books), smoothed; the running head counts twice
    votes = collections.defaultdict(collections.Counter)
    for c in cells:
        n = letters_only(c["text"])
        if len(n) >= 15:
            b, sc = field.global_book(n)
            if b and sc >= 0.75:
                votes[c["page"]][b] += 1
    last_head = None
    for p in plist:
        hb = layout[p]["head"].get("book") or next((r.get("book") for r in layout[p]["regions"] if r.get("book")), None)
        if hb:
            votes[p][hb] += 3
            last_head = (p, hb)
        elif last_head and p - last_head[0] <= 3:
            votes[p][last_head[1]] += 1.5          # the HebAq page has no book in its running head
    page_books = {}
    cp = sorted({c["page"] for c in cells})
    for k, p in enumerate(cp):
        tot = collections.Counter()
        for q in cp[max(0, k - 2):k + 3]:
            for b, v in votes[q].items():
                tot[b] += v * (2 if q == p else 1)
        top = tot.most_common(2)
        page_books[p] = [b for b, v in top if v >= 0.3 * top[0][1]] if top else []
    # Minor Prophets: a row "read" as 0./O. is a siglum Ο΄ in the number column - the verse goes on;
    # then every cell is split into its readings
    prev = {}
    for c in cells:
        if c["kind"] != "prophets":
            continue
        k = (c["page"], c["region"])
        if c["verse"] is None and re.fullmatch(r"[0OoΟο][.,]?", c["verse_raw"] or "") and prev.get(k):
            c["verse"], c["verse_from"] = prev[k], "continued"
        if c["verse"]:
            prev[k] = c["verse"]
    n_before = len(cells)
    cells = merge_continuations(cells)
    n_merged = len(cells)
    cells = [d for c in cells for d in (split_prophets(c) if c["kind"] == "prophets" else split_table_cell(c))]
    log(f"[text] cells: {n_before}, broken cells joined -> {n_merged}, split by siglum -> {len(cells)}")
    # every cell -> closest Field reading
    for c in cells:
        n = letters_only(c["text"])
        ctx = c.pop("_ctx", None) or n          # a split reading: the entry is found with the whole cell
        books = page_books.get(c["page"]) or field.books
        sc, i = field.best(ctx, books, near=(c["chapter_migne"], c["verse"]))
        if i is None or (len(ctx) < 12 and sc < 0.9) or len(n) < 2:
            c.update({"field": None, "field_score": round(sc, 3)})
            continue
        mv = c.get("match_version") or c["version"]
        seg_sc, seg = field.segment_for(i, mv, n, partial=True)
        if ctx is not n and seg_sc < 0.6 and len(n) >= 10:
            # a reading of a split cell may belong to the next verse: try it on its own
            sc2, i2 = field.best(n, books, near=(c["chapter_migne"], c["verse"]))
            if i2 is not None and i2 != i:
                s2, g2 = field.segment_for(i2, mv, n, partial=True)
                if s2 > seg_sc + 0.1:
                    sc, i, seg_sc, seg = sc2, i2, s2, g2
        e = field.entries[i]
        c.update({"field": {"book": e["book"], "key": e["key"], "printed": e["field"], "vol": e["vol"],
                            "page": e["pg"], "leaf": e["leaf"], "fn": e["fn"], "entry": e["t"], "reading": seg},
                  "field_score": round(sc, 3), "field_seg_score": round(seg_sc, 3)})
        if seg_sc < 0.4:
            # nothing in Field resembles this cell (names in Chronicles, readings Field dropped):
            # no link, the nearest entry is kept only as a hint
            c["field_hint"] = c.pop("field")
            c["field"] = None
            continue
        if seg_sc < 0.995:
            c["diff"] = word_diff(c["text"], seg)
            # suggestions: an uncertain OCR word that Field has almost the same (never applied)
            wc = {w[0]: w[1] for w in c["words"]} if c["words"] else {}
            sug = []
            for d in c["diff"]:
                if d["op"] == "replace" and len(d["ocr"].split()) == len(d["field"].split()):
                    for o, f in zip(d["ocr"].split(), d["field"].split()):
                        r_ = difflib.SequenceMatcher(None, letters_only(o), letters_only(f)).ratio()
                        if r_ >= 0.6 and wc.get(o, 0) < 0.95:
                            sug.append([o, f, round(r_, 2)])
            c["suggest"] = sug
    # regions that are not tables: out of the cells, listed for the normal (prose) recognition
    bad = suspect_regions(layout, cells)
    if bad:
        rows_ = ["pdf_page\tregion\ty0\ty1\treason\tcells\timages\ttext (kraken, cut by the table columns)"]
        for (p, rid), why in sorted(bad.items()):
            cs = [c for c in cells if c["page"] == p and c["region"] == rid]
            reg = next(r for r in layout[p]["regions"] if r["id"] == rid)
            rows_.append("\t".join(str(x) for x in [p, rid, reg["y0"], reg["y1"], why, len(cs),
                                                  " ".join(sorted({c["img"] for c in cs})),
                                                  " / ".join(c["text"] for c in cs).replace("\t", " ")]))
        outdir.mkdir(parents=True, exist_ok=True)
        (outdir / f"{tag}_layout_suspect.tsv").write_text("\n".join(rows_) + "\n", encoding="utf-8")
        n0 = len(cells)
        cells = [c for c in cells if (c["page"], c["region"]) not in bad]
        log(f"[text] {len(bad)} regions are not tables ({n0 - len(cells)} cells) -> {tag}_layout_suspect.tsv")
    # verse numbers misread although every column voted (31 read as 34): where the cells of a row
    # match Field readings of one verse and that verse is one of the readings of the number, it is taken
    by_row = collections.defaultdict(list)
    for c in cells:
        if c["row"] >= 0:
            by_row[(c["page"], c["region"], c["row"])].append(c)
    fixed = filled = 0
    for key in sorted(by_row):
        cs = by_row[key]
        cands = set()
        for t in (cs[0]["verse_raw"] or "").split("/"):
            cands |= set(number_candidates(t))
        fv = collections.Counter()
        for c in cs:
            f = c.get("field")
            if f and c.get("field_seg_score", 0) >= 0.5:
                for k in {f["key"], f["printed"]}:
                    m = re.match(r"(\d+):(\d+)", str(k))
                    if m:
                        fv[int(m.group(2))] += c["field_seg_score"]
        if fv:
            v = max(fv, key=fv.get)
            if v in cands and v != cs[0]["verse"]:
                for c in cs:
                    c["verse"], c["verse_from"] = v, "read, checked by Field"
                fixed += 1
            elif cs[0]["verse"] is None:
                # number not read: Field's verse, if it fits between the neighbouring rows
                same = sorted(k for k in by_row if k[:2] == key[:2])
                before = [by_row[k][0]["verse"] for k in same if k < key and by_row[k][0]["verse"]]
                after = [by_row[k][0]["verse"] for k in same if k > key and by_row[k][0]["verse"]]
                if (not before or before[-1] < v) and (not after or v < after[0]):
                    for c in cs:
                        c["verse"], c["verse_from"] = v, "from Field"
                    filled += 1
    if fixed or filled:
        log(f"[text] verse numbers from the matching Field readings: {fixed} corrected, {filled} supplied")
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / f"{tag}_prose.txt").write_text("".join(
        f"[{tag} p.{p} region {rid} - {cols.get(p, ('?', '?'))[0]}-{cols.get(p, ('?', '?'))[1]}, mean conf {cf:.3f}]\n{t}\n\n"
        for p, rid, im, t, cf in prose_rows), encoding="utf-8")
    write_outputs(args, outdir, tag, label, layout, plist, cells, hebrew_rows, latin_rows, suspect, cols, field)
    if bad:
        with open(outdir / "report.txt", "a", encoding="utf-8") as fh:
            fh.write(f"regions laid out as tables that are not ({tag}_layout_suspect.tsv): {len(bad)} - "
                     + ", ".join(f"p.{p}/{r}" for p, r in sorted(bad)) + "\n")


def write_outputs(args, outdir, tag, label, layout, plist, cells, hebrew_rows, latin_rows, suspect, cols, field):
    outdir.mkdir(parents=True, exist_ok=True)
    head = ["pdf_page", "migne_col", "quarter", "region", "kind", "version", "siglum", "verse", "verse_from", "verse_raw",
            "chapter_migne", "text", "conf", "field_book", "field_key", "field_printed", "field_vol", "field_page",
            "field_score", "field_seg_score", "field_reading", "img"]
    rows = ["\t".join(head)]
    for c in cells:
        f = c.get("field") or {}
        rows.append("\t".join(str(x if x is not None else "") for x in [
            c["page"], c["migne_col"], c["quarter"], c["region"], c["kind"], c["version"], c.get("siglum", ""),
            c["verse"], c["verse_from"],
            c["verse_raw"], c["chapter_migne"], c["text"], c["conf"], f.get("book"), f.get("key"), f.get("printed"),
            f.get("vol"), f.get("page"), c.get("field_score"), c.get("field_seg_score"),
            (f.get("reading") or "").replace("\t", " "), c["img"]]))
    (outdir / f"{tag}_hexapla.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    with open(outdir / f"{tag}_hexapla.jsonl", "w", encoding="utf-8") as fh:
        for c in cells:
            fh.write(json.dumps({k: v for k, v in c.items() if k != "words"}, ensure_ascii=False) + "\n")
    # differences from Field
    d = ["pdf_page\tmigne_col\tversion\tverse\tfield_key\tfield_page\tseg_score\tocr\tfield\tdifferences\tsuggestions"]
    for c in cells:
        f = c.get("field")
        if f and c.get("field_seg_score", 1) < 0.995:
            d.append("\t".join(str(x) for x in [
                c["page"], c["migne_col"], c["version"], c["verse"] or "", f["key"], f"{f['vol']}:{f['page']}",
                c["field_seg_score"], c["text"], f["reading"],
                " | ".join(f"{x['ocr']} → {x['field']}" for x in c.get("diff", [])),
                " | ".join(f"{a}→{b}" for a, b, _ in c.get("suggest", []))]))
    (outdir / f"{tag}_field_diff.tsv").write_text("\n".join(d) + "\n", encoding="utf-8")
    (outdir / f"{tag}_hebrew.tsv").write_text("pdf_page\tregion\tverse\thebrew (tesseract, unchecked)\n" + "".join(
        "\t".join(str(x if x is not None else "") for x in r) + "\n" for r in hebrew_rows), encoding="utf-8")
    (outdir / f"{tag}_latin.tsv").write_text("pdf_page\tregion\tcol\trole\ty\ttext (tesseract, unchecked)\n" + "".join(
        "\t".join(str(x) for x in r) + "\n" for r in latin_rows), encoding="utf-8")
    (outdir / f"{tag}_suspect.tsv").write_text("pdf_page\tcrop\tconf\treason\ttext\n" + "".join(
        "\t".join(str(x) for x in r) + "\n" for r in suspect), encoding="utf-8")
    # readable text
    md = [f"# {label}: Origenis Hexapla (Montfaucon, ed. Drach) - Greek tables cell by cell", "",
          "Text: kraken OCR of the Migne scan (not corrected). Verse numbers: Migne's; ≈A-D: position on the page "
          "(Migne prints no letters here). Field = F. Field, *Origenis Hexaplorum quae supersunt* (Oxford 1875), "
          "vol:page, after the digital transcription by I. M. Itkin (field-hexapla, CC BY 4.0); the verse is "
          "Field's (Hebrew numbering).", ""]
    by_page = collections.defaultdict(list)
    for c in cells:
        by_page[c["page"]].append(c)
    for p in sorted(by_page):
        cs = by_page[p]
        lc, rc = cols.get(p, ("?", "?"))
        md.append(f"## p. {p} — col. {lc}–{rc}")
        for rid in sorted({c["region"] for c in cs}):
            rcs = [c for c in cs if c["region"] == rid]
            kind = rcs[0]["kind"]
            versions = ROLES.get(kind, ["readings"])
            md.append("")
            md.append(f"*{kind}*, chapter (Migne) {rcs[0]['chapter_migne'] or '?'}")
            md.append("")
            md.append("| v. | " + " | ".join(v for v in versions if v != "Hebr") + " | Field |")
            md.append("|---|" + "---|" * (len([v for v in versions if v != "Hebr"]) + 1))
            rowkeys = sorted({c["row"] for c in rcs})
            for rk in rowkeys:
                rcells = [c for c in rcs if c["row"] == rk]
                verse = next((c["verse"] for c in rcells if c["verse"]), "")
                refs = []
                for c in rcells:
                    f = c.get("field")
                    if f:
                        refs.append(f"{c['version']}: {f['book'].replace('_', ' ')} {f['key']} (F. {f['vol']}:{f['page']}, "
                                    f"{c['field_seg_score']:.2f})")
                cellt = []
                for v in versions:
                    if v == "Hebr":
                        continue
                    t = " ".join(f"{c.get('siglum') or ''} {c['text']}".strip() for c in rcells if c["version"] == v) \
                        if v != "readings" else \
                        " ".join(f"{c.get('siglum') or ''} {c['text']}".strip() for c in rcells)
                    cellt.append(t.replace("|", "/"))
                md.append(f"| {verse}{'…' if rk == -1 else ''}{'?' if any(c['verse_from'] == 'from Field' for c in rcells) else ''} | " + " | ".join(cellt) + " | " + "; ".join(refs) + " |")
        md.append("")
    (outdir / f"{tag}_hexapla.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    # pages without the Hexapla layout
    # pages without the Hexapla layout; the Codex Syro-hexaplaris (Latin only) needs no Greek recognition
    prose = [p for p in plist if not layout[p]["hexapla"]
             and not re.search(r"SYR[IO]|SYHI|XAPLARIS", up(layout[p]["head"]["text"]))]
    ranges = []
    for p in prose:
        if ranges and p == ranges[-1][1] + 1:
            ranges[-1][1] = p
        else:
            ranges.append([p, p])
    rtxt = ",".join(f"{a}-{b}" if a != b else str(a) for a, b in ranges)
    (outdir / "prose_pages.txt").write_text(
        f"# {label}: pages without the Hexapla layout (prefaces, Philosophumena ...)\n"
        f"# recognise them with the normal pipeline:  bash pg_ocr.sh {args.vol} {rtxt or '<none>'}\n{rtxt}\n",
        encoding="utf-8")
    # report
    kinds = collections.Counter(layout[p]["kind"] for p in plist)
    regs = collections.Counter(r["kind"] for p in plist for r in layout[p]["regions"])
    linked = [c for c in cells if c.get("field")]
    sc = [c["field_seg_score"] for c in linked]
    hist = collections.Counter("≥0.95" if s >= 0.95 else "0.80-0.95" if s >= 0.8 else "0.60-0.80" if s >= 0.6 else "<0.60"
                               for s in sc)
    vers = collections.Counter(c["version"] for c in cells)
    vfrom = collections.Counter(c["verse_from"] for c in cells)
    rep = [f"pg_hexapla.py {VERSION}/{TEXT_VERSION} - {label} ({tag}), {len(plist)} pages", "",
           "page kinds: " + ", ".join(f"{k} {v}" for k, v in kinds.most_common()),
           "regions:    " + ", ".join(f"{k} {v}" for k, v in regs.most_common()),
           f"prose pages (normal pipeline): {rtxt or '-'}", "",
           f"Greek cells: {len(cells)}  (" + ", ".join(f"{k} {v}" for k, v in vers.most_common()) + ")",
           "verse numbers: " + ", ".join(f"{k} {v}" for k, v in vfrom.most_common()),
           f"cells linked to Field: {len(linked)} ({100 * len(linked) / max(1, len(cells)):.0f}%)",
           "similarity to Field's reading: " + ", ".join(f"{k} {hist[k]}" for k in ("≥0.95", "0.80-0.95", "0.60-0.80", "<0.60")),
           f"lines set aside (low confidence): {len(suspect)}",
           f"Hebrew rows (tesseract heb): {len(hebrew_rows)}", "",
           "Field: F. Field, Origenis Hexaplorum quae supersunt (Oxford 1875); digital transcription "
           "I. M. Itkin, field-hexapla (CC BY 4.0), used for the links and the comparison."]
    (outdir / "report.txt").write_text("\n".join(rep) + "\n", encoding="utf-8")
    log("\n".join(rep))
    log(f"[text] -> {outdir}")


# ----------------------------------------------------------------- main
def find_field(root):
    for c in [root / "field-hexapla-main" / "field-hexapla-main", root / "field-hexapla-main", root / "field-hexapla",
              root / "data" / "field-hexapla"]:
        if (c / "data" / "Genesis.json").exists():
            return c
    for c in root.glob("**/data/Genesis.json"):
        return c.parent.parent
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vol", type=int, required=True, help="15, or 161 162 163 for the parts of PG 16")
    ap.add_argument("--root", type=Path, default=Path("/mnt/e/PG_OCR"))
    ap.add_argument("--pdf", type=Path, default=None, help="default data/pdf/PGxxx.pdf")
    ap.add_argument("--pages", default="all", help="e.g. 240-260,300 or all")
    ap.add_argument("--model", type=Path, default=None, help="recognition model (.safetensors)")
    ap.add_argument("--field", type=Path, default=None,
                    help="Itkin's field-hexapla folder (default: found under the root, e.g. field-hexapla-main)")
    ap.add_argument("--stages", default="layout,ocr,text")
    ap.add_argument("--jobs", type=int, default=4, help="pages laid out at the same time (tesseract)")
    ap.add_argument("--target-height", type=int, default=3300)
    ap.add_argument("--pad-y", type=int, default=10)
    ap.add_argument("--min-seg-height", type=int, default=1800)
    ap.add_argument("--no-binarize", dest="binarize", action="store_false")
    ap.add_argument("--no-images", action="store_true", help="no scan slices in output/.../img")
    ap.add_argument("--previews", action="store_true", help="page previews with the regions drawn in")
    ap.add_argument("--quality", type=int, default=85)
    ap.add_argument("--drop-conf", type=float, default=0.55)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--ocr-batch", type=int, default=8)
    ap.add_argument("--chunk", type=int, default=40)
    ap.add_argument("--col-timeout", type=int, default=240)
    ap.add_argument("--tag", default="hexapla")
    args = ap.parse_args()
    tag = f"PG{args.vol:03d}"
    args.pdf = args.pdf or args.root / "data" / "pdf" / f"{tag}.pdf"
    if not args.pdf.exists():
        sys.exit(f"PDF not found: {args.pdf}")
    work = args.root / "work" / tag / args.tag
    outdir = args.root / "output" / tag / args.tag
    work.mkdir(parents=True, exist_ok=True)
    n = Pages(args.pdf, args.target_height).n
    if args.pages in ("all", ""):
        pages = list(range(1, n + 1))
    else:
        s = set()
        for part in args.pages.split(","):
            if "-" in part:
                a, b = part.split("-")
                s.update(range(int(a), int(b) + 1))
            elif part.strip():
                s.add(int(part))
        pages = sorted(p for p in s if 1 <= p <= n)
    log(f"pg_hexapla.py {VERSION}: {tag}, {n} PDF pages, processing {len(pages)} -> work/{tag}/{args.tag}")
    stages = set(args.stages.split(","))
    if "layout" in stages:
        stage_layout(args, pages, work, outdir)
    if "ocr" in stages:
        if not args.model or not Path(args.model).exists():
            sys.exit("--model <recognition model> is needed for the ocr stage")
        stage_ocr(args, pages, work)
    if "text" in stages:
        args.field = args.field or find_field(args.root)
        if not args.field:
            sys.exit("Itkin's field-hexapla folder not found under the root - give it with --field")
        stage_text(args, pages, work, outdir)


if __name__ == "__main__":
    main()
