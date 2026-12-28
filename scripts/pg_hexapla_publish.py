#!/usr/bin/env python3
"""
pg_hexapla_publish.py - the reviewed Hexapla tables (PG 15, PG 16.1-16.3) as folders for texts/

    python3 pg_hexapla_publish.py --root /mnt/e/PG_OCR --out <repository>/texts

Reads output/PGxxx/hexapla/reviewed/ (pg_hexapla_apply_review.py), for PG 15 also hexapla/six_columns/,
and writes texts/PG015, PG016_1, PG016_2, PG016_3 (internal numbers 15, 161, 162, 163):
  <tag>_hexapla.md            the reviewed Greek tables page by page, with the reference to Field
  <tag>_hexapla.jsonl         one cell per line: place, version, text, OCR text, corrections, Field reference
  <tag>_review_applied.tsv    every decision of the review
  <tag>_review_held.tsv       (PG 16) items that have to be checked again
  <tag>_hebrew_checked.tsv    (PG 15) / <tag>_hebrew_unchecked.tsv (PG 16) the Hebrew column
  six_columns/                (PG 15) the six-column arrangement, one file per book; the rows listed in
                              <tag>_placement_corrections.tsv are then moved (pg_hexapla_place_fix.py)
Migne's column numbers, misread in runs, are set right from the page sequence.  The wording of Field's readings and the local image names are left out of the jsonl file.
"""
import argparse
import collections
import csv
import io
import json
import re
from pathlib import Path

import pg_hexapla_place_fix

VOLS = {15: ("PG015", "PG 15"), 161: ("PG016_1", "PG 16.1"), 162: ("PG016_2", "PG 16.2"), 163: ("PG016_3", "PG 16.3")}
KEEP = ["page", "migne_col", "quarter", "region", "kind", "chapter_migne", "row", "verse", "verse_from", "version",
        "siglum", "text", "text_ocr", "conf", "review", "exclude"]
ROLES = {"gr_soth": ["Σ", "Ο΄", "Θ"], "gr_hebaq": ["Hebr-gr", "Ἀ"]}


def fit_columns(read):
    """{page: column numbers read on it} -> {page: its left column}.

    The column numbers are misread in runs (2400 as 2100 or 9400, 301 as 1).  Left column = 2 * page +
    offset, and the offset changes only where leaves are repeated or missing.  Taken is the path of offsets
    that explains the readings best; a reading with one wrong digit or without its hundreds counts as near."""
    pages = sorted(read)

    def near(n, e):
        s = str(e)
        if len(s) == len(n) and sum(a != b for a, b in zip(s, n)) == 1:
            return True
        return int(n) < 100 and 0 < e - int(n) < 1000 and (e - int(n)) % 100 == 0

    def cost(p, o):
        best = 1.0
        for n in read[p]:
            for e in (2 * p + o, 2 * p + o + 1):
                best = min(best, 0 if str(e) == n else 0.35 if near(n, e) else 1.0)
        return best

    cand = set()
    for p in pages:
        for n in read[p]:
            values = [int(n) + h for h in range(100, 1000, 100)] if int(n) < 100 else []
            if n.isdigit():
                values += [int(n[:i] + d + n[i + 1:]) for i in range(len(n)) for d in "0123456789"]
            cand |= {m - 2 * p - (1 - m % 2) for m in values}
    cand = [o for o in cand if sum(cost(p, o) < 1 for p in pages) >= 6]

    def step(a, b):
        return 0 if a == b else 1.0 + 0.15 * abs(a - b)
    score, back = {o: cost(pages[0], o) for o in cand}, []
    for p in pages[1:]:
        prev = {o: min(cand, key=lambda r: score[r] + step(r, o)) for o in cand}
        score = {o: score[prev[o]] + step(prev[o], o) + cost(p, o) for o in cand}
        back.append(prev)
    o = min(score, key=score.get)
    path = [o]
    for prev in reversed(back):
        o = prev[o]
        path.append(o)
    return {p: 2 * p + o for p, o in zip(pages, reversed(path))}


def numbers(col):
    return re.findall(r"(?<!\d)-?\d+", str(col))


def right_col(col, page, left):
    """the column reference of a page with its misread numbers set right"""
    if page not in left:
        return col
    lc = left[page]
    return re.sub(r"(?<!\d)-?\d+", lambda m: m.group(0) if int(m.group(0)) in (lc, lc + 1)
                  else str(lc + 1 - int(m.group(0)) % 2), str(col))


def copy_tsv(src, dst, left):
    """a table of the review with its migne_col(s) column set right"""
    text = src.read_text(encoding="utf-8")
    rows = [x.split("\t") for x in text.rstrip("\n").split("\n")]
    quoted = any(len(r) != len(rows[0]) for r in rows) or '\t"' in text      # written by the csv module
    if quoted:
        rows = list(csv.reader(io.StringIO(text), delimiter="\t"))
    assert all(len(r) == len(rows[0]) for r in rows), src
    h = rows[0]
    if "migne_col" in h:
        i, j = h.index("migne_col"), h.index("pdf_page")
        for r in rows[1:]:
            if r[j].isdigit():
                r[i] = right_col(r[i], int(r[j]), left)
    elif "migne_cols" in h:                 # six columns: several pages in one row, "143/144A 144A 165A"
        i, j = h.index("migne_cols"), h.index("pdf_pages")
        for r in rows[1:]:
            pages = [int(x) for x in r[j].split()]
            good = {left[p] + k for p in pages if p in left for k in (0, 1)}
            out = []
            for tok in r[i].split():
                if any(int(n) not in good for n in numbers(tok)):
                    p = next((p for p in pages if set(numbers(tok)) <= left_read.get(p, set())), None)
                    tok = right_col(tok, p, left) if p else tok
                if tok not in out:
                    out.append(tok)
            r[i] = " ".join(out)
    with open(dst, "w", encoding="utf-8", newline="") as fh:
        if quoted:
            csv.writer(fh, delimiter="\t", lineterminator="\n").writerows(rows)
        else:
            fh.write("\n".join("\t".join(r) for r in rows) + "\n")
    return rows


left_read = {}


def field_ref(c):
    f = c.get("field")
    return {k: f[k] for k in ("book", "key", "vol", "page")} if f else None


def readable(label, cells, note):
    md = [f"# {label}: Origenis Hexapla (Montfaucon, ed. Drach), the Greek tables", "", note, "",
          "Verse numbers are Migne's; `?` = supplied from Field, `…` = continues the cell of the page before. "
          "Migne prints no section letters here. Field = F. Field, "
          "*Origenis Hexaplorum quae supersunt* (Oxford 1875), volume:page, linked through the digital "
          "transcription by I. M. Itkin (field-hexapla, CC BY 4.0); the verse given there is Field's.", ""]
    pages = collections.defaultdict(list)
    for c in cells:
        if not c.get("exclude") and c["text"].strip():
            pages[c["page"]].append(c)
    for p in sorted(pages):
        cols = sorted({int(x) for c in pages[p] for x in str(c["migne_col"]).split("/") if x.isdigit()})
        md += [f"## PDF p. {p} — col. {'–'.join(map(str, sorted({cols[0], cols[-1]}))) if cols else '?'}", ""]
        for rid in sorted({c["region"] for c in pages[p]}):
            rcs = [c for c in pages[p] if c["region"] == rid]
            roles = ROLES.get(rcs[0]["kind"], [])
            vers = roles + (["other"] if any(c["version"] not in roles for c in rcs) else [])
            ch = rcs[0].get("chapter_migne")
            if ch:
                md += [f"*chapter {ch}*", ""]
            md += ["| v. | " + " | ".join(vers) + " | Field |", "|---|" + "---|" * (len(vers) + 1)]
            for rk in sorted({c["row"] for c in rcs}):
                row = [c for c in rcs if c["row"] == rk]
                v = next((c["verse"] for c in row if c["verse"]), "")
                sup = "?" if any(c["verse_from"] == "from Field" for c in row) else ""
                txt = []
                for name in vers:
                    ts = []
                    for c in row:
                        if c["version"] != name and not (name == "other" and c["version"] not in roles):
                            continue
                        # Montfaucon's own label of a reading inside the column (Ἄλλος, Ἀ., Οἱ λοιποί)
                        sig = c.get("siglum") or (c["version"] if name == "other" and c["version"] not in ("?", "mixed") else "")
                        ts.append(f"{sig} {c['text']}".strip())
                    txt.append(" ".join(ts).replace("|", "¦"))
                refs = []
                for c in row:
                    f = field_ref(c)
                    if f:
                        r = f"{f['book']} {f['key']} (F. {f['vol']}:{f['page']})"
                        if r not in refs:
                            refs.append(r)
                md.append(f"| {v}{'…' if rk == -1 else ''}{sup} | " + " | ".join(txt) + " | " + "; ".join(refs) + " |")
            md.append("")
    return "\n".join(md)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path("/mnt/e/PG_OCR"))
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    for vol, (tag, label) in VOLS.items():
        t = f"PG{vol:03d}"
        hx = args.root / "output" / t / "hexapla"
        rv = hx / "reviewed"
        out = args.out / tag
        out.mkdir(parents=True, exist_ok=True)
        cells = [json.loads(x) for x in open(rv / f"{t}_hexapla_reviewed.jsonl", encoding="utf-8") if x.strip()]
        left_read.clear()
        for c in cells:
            left_read.setdefault(c["page"], set()).update(numbers(c["migne_col"]))
        left = fit_columns(left_read)
        n_col = sum(1 for p in left if not left_read[p] & {str(left[p]), str(left[p] + 1)})
        for c in cells:
            c["migne_col"] = right_col(c["migne_col"], c["page"], left)
        with open(out / f"{tag}_hexapla.jsonl", "w", encoding="utf-8") as fh:
            for c in cells:
                d = {k: c[k] for k in KEEP if c.get(k) not in (None, [], "")}
                d["field"] = field_ref(c)
                if d["field"]:
                    d["field_score"] = c.get("field_score")
                fh.write(json.dumps(d, ensure_ascii=False) + "\n")
        note = ("Reviewed 2–4 December 2026: the words of the review list were checked against the scan; all other "
                "words are uncorrected OCR (see README.md).")
        (out / f"{tag}_hexapla.md").write_text(readable(label, cells, note), encoding="utf-8")
        copy_tsv(rv / f"{t}_review_applied.tsv", out / f"{tag}_review_applied.tsv", left)
        if vol == 15:
            copy_tsv(rv / f"{t}_hebrew_checked.tsv", out / f"{tag}_hebrew_checked.tsv", left)
            (out / "six_columns").mkdir(exist_ok=True)
            six = copy_tsv(hx / "six_columns" / f"{t}_hexapla_six_columns.tsv",
                           out / "six_columns" / f"{tag}_hexapla_six_columns.tsv", left)
            cols = collections.defaultdict(list)
            for r in six[1:]:
                cols[r[0]].append((r[2], r[3]))
            for book, lst in cols.items():  # the last cell of every row of the readable files
                name = f"{book.replace(' ', '_')}.md"
                lines, i = (hx / "six_columns" / name).read_text(encoding="utf-8").split("\n"), 0
                for k, x in enumerate(lines):
                    if x.startswith("| ") and not x.startswith("| v. |"):
                        verse, ref = lst[i]
                        assert x.startswith(f"| {verse} |"), (book, i, x[:20], verse)
                        lines[k] = x[:x[:-2].rindex(" | ")] + f" | {ref} |"
                        i += 1
                assert i == len(lst), (book, i, len(lst))
                (out / "six_columns" / name).write_text("\n".join(lines), encoding="utf-8")
            if (out / f"{tag}_placement_corrections.tsv").exists():     # rows under a wrong verse, kept in the repository
                pg_hexapla_place_fix.fix(out)
        else:
            copy_tsv(rv / f"{t}_review_held.tsv", out / f"{tag}_review_held.tsv", left)
            copy_tsv(hx / f"{t}_hebrew.tsv", out / f"{tag}_hebrew_unchecked.tsv", left)
        print(f"{tag}: {len(cells)} cells, {sum(1 for c in cells if c.get('exclude'))} left out of the table, "
              f"{sum(1 for c in cells if c['text'] != c['text_ocr'])} changed, {sum(1 for c in cells if c.get('field'))} linked to Field, "
              f"columns {min(left.values())}-{max(left.values()) + 1}, column numbers set right on {n_col} pages")


if __name__ == "__main__":
    main()
