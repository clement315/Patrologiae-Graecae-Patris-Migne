#!/usr/bin/env python3
"""
pg_concord_tlg.py - Migne column + section letter (A-D) <-> modern critical edition, through the
TLG E texts on this computer (Diogenes HTML export, E:\\Diogenes_database\\TLG-E\\TLG-E\\TLGnnnn).

The Migne OCR of a work (pg_columns' PGxxx_lines.jsonl) is aligned word for word with the TLG text
of the same work; every Migne unit (column + letter) gets the TLG citation (with line) and the
page of the edition where it begins and ends.

TLG licence: the TLG text is only read on this computer.  The output holds citations, edition pages
and words of OUR OCR - never TLG text.  Do not upload TLG files or excerpts.

  python3 pg_concord_tlg.py --lines output/PG008/columns/PG008_lines.jsonl --col-offset -11 \\
      --cols 247-684 --tlg "E:/Diogenes_database/TLG-E/TLG-E/TLG0555/0555_002.htm" --vol 8 \\
      --out output/PG008/concordance/PG008_0555_002.tsv
"""
import argparse, difflib, html, json, re, unicodedata, collections, sys

def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    w = ''.join(c for c in w if not unicodedata.combining(c))
    return re.sub(r'[^α-ω]', '', w.replace('ς', 'σ'))

def words(s):
    return [w for w in re.findall(r"[^\s\[\]()·.,;:!?«»\"“”—–]+", unicodedata.normalize('NFC', s)) if norm(w)]

HYPH = ('-', '‐', '‑')

def tlg_words(path):
    """[(word, citation, line, row)] and {row: edition page}, edition info."""
    s = open(path, encoding='utf-8-sig').read()
    info = re.search(r'<p class="EditionInfo">(.*?)</p>', s, re.S)
    info = html.unescape(re.sub(r'<[^>]+>', '', info.group(1))).strip() if info else ''
    style = re.search(r'<p class="CitationStyle">(.*?)</p>', s, re.S)
    style = html.unescape(re.sub(r'<[^>]+>', '', style.group(1))).strip() if style else ''
    body = s[s.find('<tr><td class=qS'):] if '<tr><td class=qS' in s else s
    rows = body.split('<tr>')
    out, marks = [], {}
    cite, line, carry = None, 0, None
    for ri, r in enumerate(rows):
        m = re.search(r'class=Y[^>]*>([^<]+)', r)
        if m:
            marks[ri] = m.group(1).strip()
        heads = re.findall(r'<h(\d)>([^<]*)</h\d>', r.split('<td', 2)[1] if r.count('<td') >= 2 else '')
        if heads:
            cite = '.'.join(v for _, v in heads)
            line = 0
        th = re.match(r'\s*<th[^>]*>(\d+)', r)
        if th:
            line = int(th.group(1)) - 1
        t = re.sub(r'<td class=Y[^>]*>[^<]*', '', r)
        t = re.sub(r'<td class=K[^>]*>', '', t)
        t = re.sub(r'<h\d>[^<]*</h\d>', '', t)
        t = re.sub(r'<th[^>]*>\d*', '', t)
        t = html.unescape(re.sub(r'<[^>]+>', '', t))
        for ln in t.split('\n'):
            if not ln.strip():
                continue
            line += 1
            ws = words(ln)
            if carry and ws:
                out.append((carry[0] + ws[0], *carry[1:]))
                ws = ws[1:]
                carry = None
            if ln.rstrip().endswith(HYPH) and ws:
                carry = (ws[-1].rstrip(''.join(HYPH)), cite, line, ri)
                ws = ws[:-1]
            out.extend((w, cite, line, ri) for w in ws)
    # a page marker stands in the last row of its page
    page_of, pending = {}, sorted(marks)
    k = 0
    for ri in range(len(rows)):
        while k < len(pending) and pending[k] < ri:
            k += 1
        page_of[ri] = marks[pending[k]] if k < len(pending) else (marks[pending[-1]] if pending else '')
    return out, page_of, info, style

def ocr_words(lines, lo, hi):
    out, carry = [], None
    for l in lines:
        if not (lo <= l['col'] <= hi):
            continue
        t = l['text'].replace('⟦?⟧', '').strip()
        ws = words(t)
        pos = (l['col'], l['section'], bool(l.get('letter')) and not l.get('letter_supplied'))
        if carry and ws:
            out.append((carry[0] + ws[0], *carry[1]))
            ws = ws[1:]
            carry = None
        if t.endswith(HYPH) and ws:
            carry = (ws[-1].rstrip(''.join(HYPH)), pos)
            ws = ws[:-1]
        out.extend((w, *pos) for w in ws)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lines', required=True)
    ap.add_argument('--col-offset', type=int, default=0, help='added to the column numbers of the lines file')
    ap.add_argument('--cols', required=True)
    ap.add_argument('--tlg', required=True)
    ap.add_argument('--vol', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--books', default='', help='only these first-level divisions of the TLG work, e.g. 1 or 2,3')
    a = ap.parse_args()
    lo, hi = map(int, a.cols.split('-'))
    lines = []
    for x in open(a.lines, encoding='utf-8'):
        d = json.loads(x); d['col'] += a.col_offset; lines.append(d)
    O = ocr_words(lines, lo, hi)
    T, page_of, info, style = tlg_words(a.tlg)
    if a.books:
        keep = set(a.books.split(','))
        T = [t for t in T if t[1] and t[1].split('.')[0] in keep]
    work = re.search(r'(\d{4})_(\d{3})', a.tlg)
    work = f'TLG {work.group(1)}.{work.group(2)}' if work else a.tlg
    sm = difflib.SequenceMatcher(None, [norm(w) for w, *_ in O], [norm(w) for w, *_ in T], autojunk=False)
    m = {}
    for b in sm.get_matching_blocks():
        if b.size >= 3:
            for k in range(b.size):
                m[b.a + k] = b.b + k
    units = collections.OrderedDict()
    for i, (w, col, sec, found) in enumerate(O):
        units.setdefault((col, sec), []).append(i)
    rows, back, last = [], 0, None
    def key(c, l):
        return tuple(int(x) if x.isdigit() else -1 for x in c.split('.')) + (l,)
    for (col, sec), idx in units.items():
        hit = [i for i in idx if i in m]
        found = any(O[i][3] for i in idx)
        r = {'migne': f'PG {a.vol}, {col}{sec}', 'letter': 'yes' if found else 'estimated', 'work': work,
             'share': f'{len(hit) / len(idx):.2f}', 'ocr': ' '.join(O[i][0] for i in idx[:6]), 'flag': ''}
        if hit:
            s0, s1 = T[m[hit[0]]], T[m[hit[-1]]]
            r.update(cs=f'{s0[1]} l.{s0[2]}', ce=f'{s1[1]} l.{s1[2]}', ps=page_of.get(s0[3], ''), pe=page_of.get(s1[3], ''),
                     ocr=' '.join(O[i][0] for i in range(hit[0], min(hit[0] + 6, idx[-1] + 1))))
            k = key(s0[1], s0[2])
            if last and k < last:
                back += 1; r['flag'] = 'BACKWARDS'
            last = k
        rows.append(r)
    with open(a.out, 'w', encoding='utf-8') as f:
        f.write(f'# {work}: {info}\n# TLG citation: {style}. Edition page: where the unit begins / ends (TLG page marks).\n'
                '# Our OCR words only; no TLG text in this file.\n')
        f.write('migne\tletter_on_page\twork\ttlg_start\ttlg_end\tedition_page_start\tedition_page_end\tocr_start\taligned_share\tflag\n')
        for r in rows:
            f.write('\t'.join([r['migne'], r['letter'], r['work'], r.get('cs', ''), r.get('ce', ''), r.get('ps', ''),
                               r.get('pe', ''), r['ocr'], r['share'], r['flag']]) + '\n')
    cited = sum(1 for r in rows if r.get('cs'))
    print(f'{work}: OCR words {len(O)}, TLG words {len(T)}, aligned {len(m)} ({len(m) / max(1, len(O)):.1%}); '
          f'units {len(rows)}, cited {cited}, going backwards {back}')

main()
