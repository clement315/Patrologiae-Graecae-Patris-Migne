#!/usr/bin/env python3
"""
pg_hexapla_place_fix.py - puts misplaced rows of the six-column table of PG 15 into their verses

    python3 pg_hexapla_place_fix.py --dir <repository>/texts/PG015

The table was arranged by the verse numbers read on the page.  Where a number was misread (15 as 5, 13 as
15, 25 as 95) or a page was given to a wrong chapter, the Hebrew row, and often the Greek cells printed
beside it, stood under a wrong verse.  Every checked Hebrew row was compared with the Hebrew Bible
(Westminster Leningrad Codex) and with the reference noted when it was checked; the Greek cells beside a
misplaced row were compared with the Septuagint, with the link to Field and, for the transliteration, with
the Hebrew.  The result is the list <tag>_placement_corrections.tsv, one line per piece:

    column  hebrew_id  pdf_page  from  to  text  evidence        (from = "-": the row was not in the table)

This script takes the cells of six_columns/ apart into the pieces they were made of, moves the pieces of
the list and writes the table and the readable files again.  A piece that already stands in its place is left
alone, so the script can be run again; pg_hexapla_publish.py calls it after writing six_columns/.
"""
import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

TAG = "PG015"
ORDER = ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy", "Joshua", "Judges", "Ruth", "I Samuel", "II Kings"]
VERSION = {"Hebr-gr": "transliteration", "Ἀ": "aquila", "Σ": "symmachus", "Ο΄": "lxx", "Θ": "theodotion"}
COLUMNS = ["hebrew", "transliteration", "aquila", "symmachus", "lxx", "theodotion"]
HEADS = ["Hebrew", "Transliteration", "Aquila", "Symmachus", "LXX (Ο΄)", "Theodotion"]
MARKS = re.compile(r"^((?: ⟦[?÷]⟧)+)(?= |$)")
INTRO = ("Placement: rows that stood under a wrong verse because a verse number or a chapter was misread were moved on "
         "29 December 2026; every move is listed in `../PG015_placement_corrections.tsv`. ")


class Piece:
    """one printed piece of a cell: a row of the Hebrew column or a cell of the Greek tables"""

    def __init__(self, text, page, order, hid="", col=""):
        self.text, self.page, self.order, self.hid, self.col = text, int(page), order, hid, col


def read_tsv(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def hebrew_text(h):
    if h["status"] in ("ok", "unclear") and h["hebrew"]:
        return h["hebrew"] + (" ⟦?⟧" if h["status"] == "unclear" else "")
    return re.sub(r"\s*\d+\s*", " ", h["ocr"]).strip() + " ⟦u⟧"


def split_hebrew(text, rows):
    """every way to read the cell as a sequence of rows"""
    if not text:
        return [[]]
    out = []
    for i, h in enumerate(rows):
        for mark in (" ⟦~⟧", ""):
            t = hebrew_text(h) + mark
            if text == t or text.startswith(t + " "):
                for rest in split_hebrew(text[len(t) + 1:], rows[:i] + rows[i + 1:]):
                    out.append([(h, t)] + rest)
                    if len(out) > 50:
                        return out
    return out


def split_greek(text, cells):
    """the cell as a sequence of cells of the Greek tables, with their marks; ⟦÷⟧ = a part of a longer cell"""
    if not text:
        return []
    for i in sorted(range(len(cells)), key=lambda x: -len(cells[x]["t"])):
        c = cells[i]
        if text.startswith(c["t"]):
            rest = text[len(c["t"]):]
            m = MARKS.match(rest)
            mark = m[1] if m else ""
            rest = rest[len(mark):]
            if rest and not rest.startswith(" "):
                continue
            y = split_greek(rest[1:], cells[:i] + cells[i + 1:])
            if y is not None:
                return [(c, c["t"] + mark)] + y
    m = re.match(r"(.*?)((?: ⟦\?⟧)? ⟦÷⟧)(?= |$)", text)
    if m and "⟦" not in m[1]:
        for p in dict.fromkeys(c["page"] for c in cells):
            here = [c for c in cells if c["page"] == p]
            if m[1] in " ".join(c["t"] for c in here):
                c = next((c for c in here if m[1] in c["t"]), None) or \
                    next((c for c in here if m[1].split()[0] in c["t"].split()), here[0])
                y = split_greek(text[m.end():][1:], cells)
                if y is not None:
                    return [(c, m[1] + m[2])] + y
    return None


def take_apart(table, heb, greek):
    """{(book, chapter, verse): {column: [Piece]}}"""
    rows, cells = collections.defaultdict(list), collections.defaultdict(list)
    for h in heb:
        if h["status"] != "nothebrew":
            rows[h["pdf_page"]].append(h)
    for n, c in enumerate(greek):
        c["n"] = n
        if c["version"] in VERSION:
            cells[(c["page"], VERSION[c["version"]])].append(c)
    out, open_cells, used = collections.OrderedDict(), [], set()
    for r in table:
        k = (r["book"], int(r["chapter_montfaucon"]), int(r["verse"]))
        pages = r["pdf_pages"].split()
        out[k] = {c: [] for c in COLUMNS}
        for c in COLUMNS[1:]:
            if r[c]:
                y = split_greek(r[c], [x for p in pages for x in cells[(int(p), c)]])
                assert y is not None, f"cell not understood: {k} {c}"
                out[k][c] = [Piece(t, x["page"], x["n"], col=f"{x.get('migne_col', '')}{str(x.get('quarter') or '').replace('≈', '')}")
                             for x, t in y]
        if r["hebrew"]:
            ways = split_hebrew(r["hebrew"], [h for p in pages for h in rows[p]])
            assert ways, f"Hebrew cell not understood: {k}"
            open_cells.append((k, ways))
    # the same words can stand twice on a page: a row is used once, the cells with one reading go first
    open_cells.sort(key=lambda x: len({tuple(sorted(h["id"] for h, _ in w)) for w in x[1]}) > 1)
    for k, ways in open_cells:
        w = next((w for w in ways if not {h["id"] for h, _ in w} & used), ways[0])
        used |= {h["id"] for h, _ in w}
        out[k]["hebrew"] = [Piece(t, h["pdf_page"], int(h["id"]), hid=h["id"]) for h, t in w]
    return out


def verse(ref):
    m = re.match(r"(.+) (\d+):(\d+)$", ref)
    return m[1], int(m[2]), int(m[3])


def fix(folder):
    folder = Path(folder)
    tsv = folder / "six_columns" / f"{TAG}_hexapla_six_columns.tsv"
    table, heb = read_tsv(tsv), read_tsv(folder / f"{TAG}_hebrew_checked.tsv")
    fields = list(table[0])
    greek = [json.loads(x) for x in open(folder / f"{TAG}_hexapla.jsonl", encoding="utf-8") if x.strip()]
    greek = [c for c in greek if not c.get("exclude") and (c.get("text") or "").strip()]
    for c in greek:
        c["t"] = ((c["siglum"] + " ") if c.get("siglum") else "") + c["text"].replace("\t", " ")
    cells = take_apart(table, heb, greek)
    byid = {h["id"]: h for h in heb}
    done = again = 0
    changed, lost = set(), []
    for x in read_tsv(folder / f"{TAG}_placement_corrections.tsv"):
        col, src, dst = x["column"], x["from"], verse(x["to"])

        def same(p):
            return p.hid == x["hebrew_id"] if col == "hebrew" else (p.page == int(x["pdf_page"]) and p.text == x["text"])
        there = cells.get(dst, {}).get(col, [])
        if src == "-":
            if any(same(p) for p in there):
                again += 1
                continue
            h = byid[x["hebrew_id"]]
            piece = Piece(hebrew_text(h), h["pdf_page"], int(h["id"]), hid=h["id"])
        else:
            here = cells.get(verse(src), {}).get(col, [])
            piece = next((p for p in here if same(p)), None)
            if piece is None:
                if any(same(p) for p in there):
                    again += 1
                else:
                    lost.append(x)
                continue
            here.remove(piece)
            changed.add(verse(src))
        cells.setdefault(dst, {c: [] for c in COLUMNS})[col].append(piece)
        cells[dst][col].sort(key=lambda p: (p.page, p.order))       # reading order
        changed.add(dst)
        done += 1
    for x in lost:
        print("not found, left alone:", x["column"], x["from"], "->", x["to"], x["text"][:60], file=sys.stderr)
    old = {(r["book"], int(r["chapter_montfaucon"]), int(r["verse"])): r for r in table}
    rows = []
    for k in sorted(cells, key=lambda k: (ORDER.index(k[0]), k[1], k[2])):
        if not any(cells[k].values()):
            continue
        if k in changed:
            pieces = [p for c in COLUMNS for p in cells[k][c]]
            r = {"book": k[0], "chapter_montfaucon": k[1], "verse": k[2],
                 "migne_cols": " ".join(sorted({p.col for c in COLUMNS[1:] for p in cells[k][c]})),
                 "pdf_pages": " ".join(map(str, sorted({p.page for p in pieces})))}
            r.update({c: " ".join(p.text for p in cells[k][c]) for c in COLUMNS})
        else:
            r = old[k]
        rows.append(r)
    if done:
        write(folder, fields, rows, tsv)
    print(f"{TAG} six columns: {done} pieces moved, {again} already in place, {len(lost)} not found; {len(rows)} verses")
    return done


def write(folder, fields, rows, tsv):
    with open(tsv, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fields, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    books = collections.OrderedDict()
    for r in rows:
        books.setdefault(r["book"], []).append(r)
    path = {b: folder / "six_columns" / f"{b.replace(' ', '_')}.md" for b in books}
    intro = path["Genesis"].read_text(encoding="utf-8").split("\n\n")[1].split("\n")[0]
    if INTRO not in intro:
        intro = intro.replace("Chapters and verses are Montfaucon's", INTRO + "Chapters and verses are Montfaucon's")
    for b, lst in books.items():
        path[b].write_text(readable(b, lst, intro), encoding="utf-8")


def readable(book, rows, intro):
    """as written by pg_hexapla_six_reviewed_out.py"""
    out, ch = [f"# {book} — Origen's Hexapla, ed. Montfaucon (PG 15)\n", intro + "\n"], None
    for r in rows:
        if str(r["chapter_montfaucon"]) != ch:
            ch = str(r["chapter_montfaucon"])
            out.append(f"\n## {book} {ch}\n\n| v. | " + " | ".join(HEADS) + " | col. |\n|---|" + "---|" * len(HEADS) + "---|")
        out.append(f"| {r['verse']} | " + " | ".join(r[c].replace("|", "¦").strip() for c in COLUMNS) + f" | {r['migne_cols']} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    fix(ap.parse_args().dir)
