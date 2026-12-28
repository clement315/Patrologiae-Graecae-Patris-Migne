#!/usr/bin/env python3
"""Hebrew column of Montfaucon's Hexapla (PG 15, PG 16.1-16.3): list for a transcription check.

    python3 pg_hexapla_hebrew_review.py --vol 161 [--root /mnt/e/PG_OCR]

Reads  output/PGxxx/hexapla/PGxxx_hexapla.jsonl, PGxxx_hebrew.tsv, work/PGxxx/hexapla/layout.jsonl,
       output/PGxxx/hexapla/img/*_Hebr.jpg, data/wlc_cons_all.json (Westminster Leningrad Codex,
       consonants; Open Scriptures Hebrew Bible, CC BY 4.0)
Writes output/PGxxx/hexapla/hebrew_review/ : PGxxx_hebrew_review.html/.tsv/.xlsx, README.txt, snips/
Each item is a verse row of the Hebrew column (verse number read by tesseract), or a line of the column
that no verse row took (its verse is taken from the row above it). The proposal is the MT text, not a reading.
"""
import argparse, collections, csv, difflib, html, json, re
from pathlib import Path
from PIL import Image

OSIS = {'Genesis': 'Gen', 'Exodus': 'Exod', 'Leviticus': 'Lev', 'Numbers': 'Num', 'Deuteronomy': 'Deut',
        'Joshua': 'Josh', 'Judges': 'Judg', 'Ruth': 'Ruth', 'I Samuel': '1Sam', 'II Samuel': '2Sam',
        'I Kings': '1Kgs', 'II Kings': '2Kgs', 'I Chronicles': '1Chr', 'II Chronicles': '2Chr', 'Ezra': 'Ezra',
        'Nehemiah': 'Neh', 'Esther': 'Esth', 'Job': 'Job', 'Psalms': 'Ps', 'Proverbs': 'Prov',
        'Ecclesiastes': 'Eccl', 'Song of Songs': 'Song', 'Isaiah': 'Isa', 'Jeremiah': 'Jer', 'Lamentations': 'Lam',
        'Ezekiel': 'Ezek', 'Daniel': 'Dan', 'Hosea': 'Hos', 'Joel': 'Joel', 'Amos': 'Amos', 'Obadiah': 'Obad',
        'Jonah': 'Jonah', 'Micah': 'Mic', 'Nahum': 'Nah', 'Habakkuk': 'Hab', 'Zephaniah': 'Zeph', 'Haggai': 'Hag',
        'Zechariah': 'Zech', 'Malachi': 'Mal'}
VOLNAME = {15: 'PG 15', 161: 'PG 16.1', 162: 'PG 16.2', 163: 'PG 16.3'}
IA = {15: 'patrologiae_cursus_completus_gr_vol_015', 161: 'patrologiae_cursus_completus_gr_vol_016a',
      162: 'patrologiae_cursus_completus_gr_vol_016b', 163: 'patrologiae_cursus_completus_gr_vol_016c'}

ap = argparse.ArgumentParser()
ap.add_argument('--vol', type=int, required=True)
ap.add_argument('--root', type=Path, default=Path('/mnt/e/PG_OCR'))
ap.add_argument('--template', type=Path, default=None)
args = ap.parse_args()
tag = f'PG{args.vol:03d}'
H = args.root / 'output' / tag / 'hexapla'
out_dir = H / 'hebrew_review'
(out_dir / 'snips').mkdir(parents=True, exist_ok=True)
V = json.load(open(args.root / 'data' / 'wlc_cons_all.json', encoding='utf-8'))
cells = [json.loads(l) for l in open(H / f'{tag}_hexapla.jsonl', encoding='utf-8') if l.strip()]
layout = {}
for l in open(args.root / 'work' / tag / 'hexapla' / 'layout.jsonl', encoding='utf-8'):
    r = json.loads(l); layout[r['page']] = r
rows = list(csv.reader(open(H / f'{tag}_hebrew.tsv', encoding='utf-8'), delimiter='\t'))[1:]

# book/chapter votes per (page, region, verse) and per (page, region); facing page (HebAq p, SOTh p+1) too
vv = collections.defaultdict(collections.Counter); rv = collections.defaultdict(collections.Counter)
mcol = collections.defaultdict(collections.Counter)
for c in cells:
    k = (c['page'], c['region'])
    mcol[k][(c['migne_col'], c['quarter'])] += 1
    f = c.get('field')
    if not f:
        continue
    ch = int(f['key'].split(':')[0])
    for kk in (k, (c['page'] - 1, c['region'])):
        vv[kk + (str(c['verse']),)][(f['book'], ch)] += 1
        rv[kk][(f['book'], ch)] += 1


def letters(s): return re.sub(r'[^א-ת ]', ' ', s)
def finals(s): return s.translate(str.maketrans('ךםןףץ', 'כמנפצ'))
def words(s): return [w for w in finals(letters(s)).split() if len(w) >= 2]
def norm(w): return finals(re.sub(r'[^א-ת]', '', w))


def score(ocr, mt):
    a, b = collections.Counter(words(ocr)), collections.Counter(words(mt))
    if not a or not b:
        return 0.0
    return sum((a & b).values()) / max(1, sum(a.values()))


def propose(ocr, mt):
    mw = mt.replace('־', '־ ').split(); mn = [norm(w) for w in mw]
    idx = []
    for w in words(ocr):
        wn = norm(w); best = (0, None)
        for i, m in enumerate(mn):
            if m:
                r = difflib.SequenceMatcher(None, wn, m).ratio()
                if r > best[0]: best = (r, i)
        if best[0] >= 0.6: idx.append(best[1])
    if not idx:
        return '', 0.0
    return ' '.join(mw[min(idx):max(idx) + 1]).replace('־ ', '־'), len(set(idx)) / max(1, len(words(ocr)))


def find_ref(book, ch, v, txt):
    if book not in OSIS or not ch:
        return None, 0.0
    cands = [(ch, v)] + [(ch, v + d) for d in (-1, 1, -2, 2)] + [(ch + 1, x) for x in (1, 2)] + [(ch - 1, v)]
    if book == 'Psalms':          # Montfaucon/LXX and MT numbering of the Psalms differ
        cands += [(ch + 1, v), (ch + 1, v + 1), (ch + 1, v - 1), (ch - 1, v + 1), (ch, v + 1)]
    best = (0.0, None)
    for cc, vx in cands:
        key = f'{OSIS[book]}.{cc}.{vx}'
        if key in V:
            s = score(txt, V[key]) - (0 if (cc, vx) == (ch, v) else 0.05)
            if s > best[0]: best = (s, (cc, vx))
    if best[1]:
        return (book, *best[1]), best[0]
    if f'{OSIS[book]}.{ch}.{v}' in V:
        return (book, ch, v), 0.0
    return None, 0.0


lines_of = {}
for p, r in layout.items():
    for c in r['crops']:
        if c.get('role') == 'Hebr':
            lines_of[(p, c['region'])] = (c, c.get('hebrew') or [])

items = []
used_lines = collections.defaultdict(set)
for p, reg, verse, txt in rows:
    p, reg = int(p), int(reg)
    k = (p, reg)
    crop, hl = lines_of.get(k, (None, []))
    ys = []
    for part in txt.split(' | '):
        for i, (y, t) in enumerate(hl):
            if i not in used_lines[k] and t == part:
                ys.append(y); used_lines[k].add(i); break
    bc = vv.get(k + (verse,)) or rv.get(k)
    book, ch = bc.most_common(1)[0][0] if bc else (None, None)
    ref, m = find_ref(book, ch, int(verse), txt) if (book and verse.isdigit()) else (None, 0.0)
    items.append(dict(p=p, reg=reg, pv=verse, ocr=txt, crop=crop, ys=ys, book=book, ch=ch, ref=ref, match=m,
                      kind_src='row'))
# lines of the Hebrew column that no verse row took
for k, (crop, hl) in lines_of.items():
    for i, (y, t) in enumerate(hl):
        if i in used_lines[k] or len(words(t)) < 1:
            continue
        items.append(dict(p=k[0], reg=k[1], pv='', ocr=t, crop=crop, ys=[y], book=None, ch=None, ref=None, match=0.0,
                          kind_src='line'))
items.sort(key=lambda o: (o['p'], o['reg'], (o['ys'] or [0])[0]))
# carry book/chapter/verse in reading order
state = None
for o in items:
    if o['ref']:
        state = o['ref']
    elif state and o['kind_src'] == 'row' and o['pv'].isdigit():
        b, ch, last = state
        r, m = find_ref(b, ch, int(o['pv']), o['ocr'])
        if r:
            o['ref'], o['match'] = r, m; state = r
    elif state and o['kind_src'] == 'line':
        b, ch, v = state
        r, m = find_ref(b, ch, v, o['ocr'])
        if r and m >= 0.3:
            o['ref'], o['match'] = r, m
        else:
            o['ref'] = state
for n, o in enumerate(items, 1):
    o['id'] = n
    o['mt'] = V.get(f"{OSIS[o['ref'][0]]}.{o['ref'][1]}.{o['ref'][2]}", '') if o['ref'] else ''
    o['proposal'], o['cover'] = propose(o['ocr'], o['mt']) if o['mt'] else ('', 0.0)
    mc = mcol.get((o['p'], o['reg'])) or mcol.get((o['p'] + 1, o['reg']))
    o['col'], o['q'] = mc.most_common(1)[0][0] if mc else ('', '')
    # cut-out of the scan
    o['snip'] = ''
    if o['crop'] and o['ys']:
        name = f"h{n:04d}.jpg"
        try:
            im = Image.open(H / 'img' / o['crop']['img'])
            b = o['crop']['box']
            top = max(0, min(o['ys']) - b[1] - 12); bot = min(im.size[1], max(o['ys']) - b[1] + 58)
            if bot > top + 10:
                im.crop((0, top, im.size[0], bot)).convert('L').save(out_dir / 'snips' / name, quality=75)
                o['snip'] = name
        except FileNotFoundError:
            pass


def kind(o):
    if not o['snip']: return 'no image'
    if not o['mt']: return 'no reference'
    if o['kind_src'] == 'line': return 'line: verse from the row above'
    if o['cover'] >= 0.6: return 'proposal'
    return 'full verse: trim'


cols = ['id', 'pdf_page', 'migne_col', 'quarter', 'ref', 'printed_verse', 'image', 'proposal', 'ocr_tesseract',
        'mt_full_verse', 'kind', 'status', 'transcription', 'note']
recs = [{'id': o['id'], 'pdf_page': o['p'], 'migne_col': o['col'], 'quarter': o['q'],
         'ref': f"{o['ref'][0]} {o['ref'][1]}:{o['ref'][2]}" if o['ref'] else '', 'printed_verse': o['pv'],
         'image': ('snips/' + o['snip']) if o['snip'] else '',
         'proposal': o['proposal'] if o['cover'] >= 0.6 else o['mt'], 'ocr_tesseract': o['ocr'],
         'mt_full_verse': o['mt'], 'kind': kind(o), 'status': '', 'transcription': '', 'note': ''} for o in items]
with open(out_dir / f'{tag}_hebrew_review.tsv', 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh, delimiter='\t', lineterminator='\n'); w.writerow(cols)
    for r in recs:
        w.writerow([str(r[c]).replace('\t', ' ').replace('\n', ' ') for c in cols])
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
wb = Workbook(); ws = wb.active; ws.title = f'{VOLNAME[args.vol]} Hebrew'
ws.append(cols)
for c in ws[1]: c.font = Font(bold=True)
for r in recs: ws.append([r[c] for c in cols])
widths = {'id': 6, 'pdf_page': 8, 'migne_col': 9, 'quarter': 7, 'ref': 18, 'printed_verse': 8, 'image': 18,
          'proposal': 45, 'ocr_tesseract': 40, 'mt_full_verse': 60, 'kind': 14, 'status': 10, 'transcription': 45,
          'note': 25}
for i, c in enumerate(cols, 1): ws.column_dimensions[ws.cell(1, i).column_letter].width = widths[c]
for row in ws.iter_rows(min_row=2):
    for c in row:
        if cols[c.column - 1] in ('proposal', 'ocr_tesseract', 'mt_full_verse', 'transcription'):
            c.alignment = Alignment(horizontal='right', readingOrder=2, wrap_text=True)
ws.freeze_panes = 'A2'
wb.save(out_dir / f'{tag}_hebrew_review.xlsx')
data = json.dumps([{'id': r['id'], 'p': r['pdf_page'], 'col': r['migne_col'], 'q': r['quarter'], 'ref': r['ref'],
                    'pv': r['printed_verse'], 'img': r['image'], 'prop': r['proposal'], 'ocr': r['ocr_tesseract'],
                    'mt': r['mt_full_verse'], 'k': r['kind']} for r in recs], ensure_ascii=False)
tpl = (args.template or Path(__file__).with_name('pg_hexapla_hebrew_review_template.html')).read_text(encoding='utf-8')
vn = VOLNAME[args.vol]
page = (tpl.replace('__DATA__', data).replace('PG 15', vn).replace('pg15-hebrew-review', f'{tag.lower()}-hebrew-review')
        .replace('PG015_hebrew_review_decisions.tsv', f'{tag}_hebrew_review_decisions.tsv'))
(out_dir / f'{tag}_hebrew_review.html').write_text(page, encoding='utf-8')
cnt = collections.Counter(r['kind'] for r in recs)
n_rows = sum(1 for o in items if o['kind_src'] == 'row')
(out_dir / 'README.txt').write_text(f"""{vn} - Hebrew column of Montfaucon's Hexapla: transcription check
=====================================================================

Source: J.-P. Migne, Patrologia Graeca 16 (Origen, Hexapla, ed. B. de Montfaucon, repr. Paris 1857),
Internet Archive scan {IA[args.vol]} (PDF page numbers below refer to it).

{len(recs):,} items: {n_rows:,} verse rows of the Hebrew column ("To Hebraikon") of the Hexapla tables (verse number
read), and {len(recs) - n_rows:,} single lines of the column that belong to no verse row; their verse is taken from the
row above them - check it.

Files
  {tag}_hebrew_review.html   open in a browser (Firefox, Chrome); the images in snips/ must stay beside it
  {tag}_hebrew_review.xlsx   the same list as a spreadsheet (fill in "status", "transcription", "note")
  {tag}_hebrew_review.tsv    the same list as plain text (UTF-8)
  snips/                     cut-outs of the scan, one per item

What to do
  Transcribe exactly what Montfaucon prints: consonants only, his spelling and word division,
  a printed hyphen as maqaf (U+05BE), without the verse number. Mark illegible letters with [?].
  If the verse reference is wrong, correct it in "ref" (or say so in "note").
  The proposed text is NOT read from the scan. It comes from the Westminster Leningrad Codex
  (consonants; Open Scriptures Hebrew Bible, CC BY 4.0) and must be corrected wherever the print differs.
  In the Psalms the reference follows the Hebrew (MT) numbering; Montfaucon numbers them as the Septuagint.
    proposal          the words of the verse that the OCR found in this row
    full verse: trim  the whole verse; delete what Montfaucon does not print
    line: ...         a line without a verse number; the verse is that of the row above
    no reference      the verse could not be identified; transcribe from the image
    no image          no cut-out; see the PDF page
  If a row is not Hebrew text (a note, Latin, a stray line), mark it "not Hebrew".

Returning the work
  In the HTML page: "export (TSV)" saves {tag}_hebrew_review_decisions.tsv - send that file back.
  Or send back the filled-in spreadsheet.
  Decisions in the HTML page are kept in that browser only; export regularly.

Contact: clement315 (PG_OCR project, https://github.com/clement315/Patrologiae-Graecae-Patris-Migne)
""", encoding='utf-8')
print(f'{tag}: {len(recs)} items ({n_rows} verse rows), kinds {dict(cnt)}')
