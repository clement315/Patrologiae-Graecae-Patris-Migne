"""Apply the returned review decisions (PG 15, PG 16 parts 161/162/163) (Greek word list and Hebrew column) to the Hexapla cells.

Inputs  (hexapla dir): PG015_hexapla.jsonl, review/PG015_review.tsv, PG015_review_decisions.tsv,
                       hebrew_review/PG015_hebrew_review.tsv, PG015_hebrew_review_decisions.tsv
Outputs (hexapla dir): PG015_hexapla_reviewed.jsonl   cells with corrected text; the OCR text kept in "text_ocr"
                       PG015_review_applied.tsv        one line per decision: what was done
                       PG015_hebrew_checked.tsv        the Hebrew rows with the checked transcription
The OCR files are not changed.
"""
import csv, json, re, sys, collections, difflib
from pathlib import Path

hx = Path(sys.argv[1] if len(sys.argv) > 1 else 'output/PG015/hexapla')
V = sys.argv[2] if len(sys.argv) > 2 else '015'          # volume tag: 015, 161, 162, 163
P = f'PG{V}'
DEC = sys.argv[3] if len(sys.argv) > 3 else None         # decisions file; default <hexapla dir>/PG<V>_review_decisions.tsv
# "ok" decisions held back (not counted as checked) until they are checked again: keep the OCR, no review mark
HOLD = set(x for x in __import__('os').environ.get('HOLD_OK', '').split(',') if x)
PUNCT = ".,;:·'’ʹ´`΄()[]«»!?—–-\"·⁝"


def rd(p):
    return list(csv.DictReader(open(p, encoding='utf-8-sig'), delimiter='\t'))


cs = [json.loads(l) for l in open(hx / f'{P}_hexapla.jsonl', encoding='utf-8') if l.strip()]
for i, c in enumerate(cs):
    c['cell_no'] = i
    c['text_ocr'] = c['text']
    c['review'] = []
idx = collections.defaultdict(list)
for i, c in enumerate(cs):
    idx[(c['page'], c['text'].replace('\t', ' ').replace('\n', ' '))].append(i)

items = {r['id']: r for r in rd(hx / 'review' / f'{P}_review.tsv')}
dec = rd(DEC) if DEC else rd(hx / f'{P}_review_decisions.tsv')
if dec and 'volume' in dec[0]:
    dec = [d for d in dec if d['volume'] == P]
HELD = []

# cell-level notes that mean "this is not a cell of the Hexapla table"
NOT_TABLE = re.compile(r"not a (Hexapla )?table cell|^Latin|Latin, not Greek|Latin line|image noise|^OCR noise|"
                       r"column heading|mixed Latin|Latin editorial note|not Greek", re.I)
VNUM = re.compile(r'(?:(?<=\s)|^)(\d{1,3})\.(?=\s|$)')

log = []


def L(d, cell, action, before='', after=''):
    log.append([d['id'], items[d['id']]['priority'], d['pdf_page'], d['migne_col'], d['quarter'], d['version'],
                d['verse'], cell if cell is not None else '', d['status'], action, before, after, d['note']])


def replace_word(c, word, new):
    """replace one whitespace token whose core is `word`; token positions stay fixed (c['_toks'])"""
    if '_toks' not in c:
        c['_toks'] = c['text'].split(' ')
        c['_done'] = set()
    toks = c['_toks']
    for k, t in enumerate(toks):
        if k in c['_done']:
            continue
        core = t.strip(PUNCT)
        if core != word and t.strip(PUNCT.replace('ʹ', '').replace("'", '')) == word:
            core = word
        if core == word:
            a = t.find(core)
            tail = t[a + len(core):]
            if new and tail and new[-1] in PUNCT and tail.startswith(new[-1]):
                tail = tail[1:]                     # "Vacat." for "Τμσαι." : no double full stop
            toks[k] = t[:a] + new + tail if new else ''
            c['_done'].add(k)
            c['text'] = re.sub(r'\s+', ' ', ' '.join(toks)).strip()
            return k
    # the same word already corrected by another item of the list
    for r in c['review']:
        if r.get('from') == word:
            return -1
    return None


extra_cells = []
CASEFIX = []
for d in dec:
    it = items[d['id']]
    pr = it['priority']
    st = d['status']
    corr = d['correction'].strip()
    if pr == '7':
        L(d, None, 'prose region: not applied (no cell)')
        continue
    m = idx[(int(it['pdf_page']), it['ocr_cell'])]
    if len(m) > 1:
        m = [i for i in m if str(cs[i]['quarter']) == it['quarter'] and str(cs[i]['verse'] or '') == it['verse']]
    c = cs[m[0]]
    if st == 'ok' and ('p' + pr + 'nonote' in HOLD and not d['note'].strip()):
        HELD.append(d)
        L(d, c['cell_no'], 'held: ok to be checked again (OCR kept, not counted as checked)')
        continue
    if st == 'ok' or not st:
        L(d, c['cell_no'], 'confirmed' if st else 'no decision')
        continue
    if st == 'skip':
        if pr in ('5', '6') and NOT_TABLE.search(d['note']) or 'not a Hexapla table cell' in d['note'] \
                or (pr == '3' and NOT_TABLE.search(d['note']) and len(c['text'].split()) <= 3):
            c['exclude'] = d['note']
            L(d, c['cell_no'], 'cell excluded from the six columns')
        else:
            c['review'].append({'id': d['id'], 'flag': d['note'] or 'skipped'})
            L(d, c['cell_no'], 'left as OCR (skipped)')
        continue
    # ---- verse number
    if pr == '6':
        if corr.isdigit():
            old = c['verse']
            c['verse'] = int(corr); c['verse_from'] = 'review'
            c['review'].append({'id': d['id'], 'verse': int(corr)})
            L(d, c['cell_no'], 'verse number set', old, corr)
        else:
            L(d, c['cell_no'], 'verse correction not a number: not applied', '', corr)
        continue
    # ---- whole cell read again
    if pr == '5':
        if NOT_TABLE.search(d['note']) and not re.search(r'[α-ωά-ώἀ-ᾯ]', corr.lower()):
            c['exclude'] = d['note'] or corr
            L(d, c['cell_no'], 'cell excluded (heading / not Greek)', c['text'], corr)
            continue
        parts = VNUM.split(corr)
        # parts: [lead, n1, t1, n2, t2, ...]
        segs = [(None, parts[0].strip())] + [(int(parts[k]), parts[k + 1].strip()) for k in range(1, len(parts) - 1, 2)]
        if segs[0][1] == '' and len(segs) > 1 and (c['verse'] is None or segs[1][0] == c['verse']):
            if c['verse'] != segs[1][0]:
                c['verse'] = segs[1][0]; c['verse_from'] = 'review'
            segs = [(None, segs[1][1])] + segs[2:]
        before = c['text']
        c['text'] = segs[0][1]
        c.pop('_toks', None); c.pop('_done', None)
        c['review'].append({'id': d['id'], 'cell': True})
        if not c['text']:
            c['exclude'] = 'only a verse number'
        for n, t in segs[1:]:
            if not t:
                continue
            e = {k: v for k, v in c.items() if k not in ('review', 'exclude', '_toks', '_done')}
            e.update(text=t, text_ocr='', verse=n, verse_from='review', cell_no=f"{c['cell_no']}+{n}",
                     review=[{'id': d['id'], 'split_from': c['cell_no']}], y=(c['y'] or 0) + 0.01 * n, conf=None)
            extra_cells.append((c['cell_no'], e))
        L(d, c['cell_no'], 'cell text replaced' + (f' (+{len([s for s in segs[1:] if s[1]])} verses split off)' if len(segs) > 1 else ''), before, corr)
        continue
    # ---- one word
    w = d['word']
    if st == 'fix' and corr == w:
        L(d, c['cell_no'], 'confirmed (correction = OCR)')
        continue
    new = corr
    mm = re.search(r'([^\s\-]+)-([^\s\-]+)', d['note'])
    if not new.endswith('-') and d['note'].startswith('divided') and mm and new == mm.group(1) + mm.group(2):
        sm = difflib.SequenceMatcher(None, w.lower(), mm.group(1).lower())
        end = max((b.a + b.size for b in sm.get_matching_blocks() if b.size), default=len(w))
        rest = w[end:] if len(w) - end >= 2 else ''
        if rest and difflib.SequenceMatcher(None, rest.lower(), mm.group(2).lower()).ratio() < 0.5:
            new = new + ' ' + rest
    if new.endswith('-'):          # word divided at the line end in the print
        stem = new[:-1]
        tokpos = [t for t in c['text'].split(' ') if t.strip(PUNCT) == w]
        second = mm.group(2) if mm and mm.group(1) == stem else ''
        # where the stem ends in the OCR word: what follows was read into the same token
        sm = difflib.SequenceMatcher(None, w.lower(), stem.lower())
        end = max((b.a + b.size for b in sm.get_matching_blocks() if b.size), default=len(w))
        rest = w[end:] if len(w) - end >= 2 else ''
        if rest and second and difflib.SequenceMatcher(None, rest.lower(), second.lower()).ratio() >= 0.5:
            rest = ''                                    # the rest is the misread second half
        if tokpos and tokpos[0].endswith('-'):
            new = stem                                   # the cell keeps the hyphen after the word
        elif second:
            new = stem + second                          # "divided Δα-υίδ"
        elif it['suggestion'] and it['suggestion'].lower().startswith(stem.lower()):
            new = stem[0] + it['suggestion'][1:]
        else:
            new = stem + '-'
            c['review'].append({'id': d['id'], 'flag': 'divided word, second half not given'})
        if rest:
            new = new + ' ' + rest                       # the next word, read into the same token
    # Field's suggestion is lower case; Montfaucon's capital is kept when the OCR read the same capital letter
    if st in ('sugg', 'fix') and new and w[:1].isupper() and new[:1].islower():
        import unicodedata as _u
        base = lambda ch: _u.normalize('NFD', ch)[0].lower()
        if base(w[0]) == base(new[0]):
            new = new[0].upper() + new[1:]
            CASEFIX.append(d['id'])
    if re.search(r'heading', d['note'], re.I) or re.fullmatch(r'(Ο΄|ΑΚΥΛΑΣ|ΣΥΜΜΑΧΟΣ|ΘΕΟΔΟΤΙΩΝ|ΕΒΡΑΪΚΟΝ)\.?', new):
        new = ''                                         # a column heading read into the cell: dropped
    elif re.fullmatch(r'\d{1,3}(\s*(et|-|,)\s*\d{1,3})*\.?', new):
        vnum = int(re.match(r'\d+', new).group())
        first = c['text'].split(' ')[0].strip(PUNCT.replace('ʹ', '')) == w.strip(PUNCT.replace('ʹ', ''))
        if c['verse'] is None or (first and c['verse'] != vnum):
            L(d, c['cell_no'], 'verse number set', c['verse'], vnum)
            c['verse'] = vnum; c['verse_from'] = 'review'
        new = ''                                         # a verse number read as a word: dropped
    elif re.fullmatch(r'\d{1,3}-\d{1,3}', new):
        c['review'].append({'id': d['id'], 'flag': f'verses {new}'})
        L(d, c['cell_no'], 'verse range: not applied', w, new)
        continue
    k = replace_word(c, w, new)
    if k == -1:
        L(d, c['cell_no'], 'already corrected by another item', w, new)
    elif k is None:
        c['review'].append({'id': d['id'], 'flag': f'word {w} not found'})
        L(d, c['cell_no'], 'word not found in cell: not applied', w, new)
    else:
        c['review'].append({'id': d['id'], 'tok': k, 'from': w, 'to': new})
        L(d, c['cell_no'], 'word corrected', w, new)

# a word printed over two lines/tokens: the correction of one half gives the whole word -> drop the other half
import unicodedata
def _b(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(ch for ch in s if not unicodedata.combining(ch)).strip(PUNCT)
n_join = 0
for c in cs:
    if '_toks' not in c:
        continue
    orig = c['text_ocr'].split(' ')
    toks = c['_toks']
    for r in c['review']:
        if 'tok' not in r or not r.get('to'):
            continue
        k = r['tok']; new = _b(r['to']); old = _b(r['from'])
        if not toks[k]:
            continue
        for j, side in ((k + 1, 'next'), (k - 1, 'prev')):
            if not (0 <= j < len(orig)) or not toks[j]:
                continue
            nb = _b(orig[j])
            if len(nb) < 2:
                continue
            if side == 'next':
                ok = new.endswith(nb) and not old.endswith(nb) and len(new) >= len(old) + len(nb) - 1
            else:
                ok = new.startswith(nb) and not old.startswith(nb) and len(new) >= len(old) + len(nb) - 1
            if ok and (j not in c['_done'] or _b(toks[j]) == new):
                L({'id': r['id'], 'pdf_page': c['page'], 'migne_col': c['migne_col'], 'quarter': c['quarter'],
                   'version': c['version'], 'verse': c['verse'], 'status': 'fix', 'note': ''},
                  c['cell_no'], 'other half of a divided word removed', toks[j], '')
                toks[j] = ''
                n_join += 1
    c['text'] = re.sub(r'\s+', ' ', ' '.join(toks)).strip()
print('divided words joined', n_join, '; capitals kept', len(CASEFIX))

# verse numbers that cannot exist (beyond the end of the chapter): misread digits (1 read as 4, 2 as 9 ...)
WLC = json.load(open(Path(__file__).with_name('wlc_cons_all.json') if Path(__file__).with_name('wlc_cons_all.json').exists()
                     else hx.parent.parent.parent / 'data' / 'wlc_cons_all.json', encoding='utf-8'))
OSIS = {'Genesis': 'Gen', 'Exodus': 'Exod', 'Leviticus': 'Lev', 'Numbers': 'Num', 'Deuteronomy': 'Deut',
        'Joshua': 'Josh', 'Judges': 'Judg', 'Ruth': 'Ruth', 'I Samuel': '1Sam', 'II Samuel': '2Sam',
        'I Kings': '1Kgs', 'II Kings': '2Kgs', 'I Chronicles': '1Chr', 'II Chronicles': '2Chr', 'Ezra': 'Ezra',
        'Nehemiah': 'Neh', 'Esther': 'Esth', 'Job': 'Job', 'Psalms': 'Ps', 'Proverbs': 'Prov', 'Ecclesiastes': 'Eccl',
        'Song of Songs': 'Song', 'Isaiah': 'Isa', 'Jeremiah': 'Jer', 'Lamentations': 'Lam', 'Ezekiel': 'Ezek',
        'Daniel': 'Dan', 'Hosea': 'Hos', 'Joel': 'Joel', 'Amos': 'Amos', 'Obadiah': 'Obad', 'Jonah': 'Jonah',
        'Micah': 'Mic', 'Nahum': 'Nah', 'Habakkuk': 'Hab', 'Zephaniah': 'Zeph', 'Haggai': 'Hag',
        'Zechariah': 'Zech', 'Malachi': 'Mal'}
vmax = collections.Counter()
for k in WLC:
    b_, c_, v_ = k.split('.')
    vmax[(b_, int(c_))] = max(vmax[(b_, int(c_))], int(v_))
SUB = {'4': '1', '9': '2', '5': '3', '6': '5', '8': '3', '7': '1', '3': '2'}
def cands(v):
    s_ = str(v); out = set()
    for i, ch in enumerate(s_):
        if ch in SUB:
            out.add(int(s_[:i] + SUB[ch] + s_[i + 1:]))
    if len(s_) == 2: out.add(int(s_[1]))            # a stray first digit
    return out
seq = collections.defaultdict(list)
for c in cs:
    seq[(c['page'], c['region'], c.get('crop'))].append(c)
n_vfix = n_vbad = 0
for c in cs:
    f = c.get('field')
    if not c['verse'] or c.get('exclude'):
        continue
    if f and f['book'] in OSIS:
        b_, ch_ = OSIS[f['book']], int(f['key'].split(':')[0])
    elif c.get('book_head') in OSIS and c.get('chapter_migne'):
        b_, ch_ = OSIS[c['book_head']], int(c['chapter_migne'])
    else:
        continue
    m = vmax.get((b_, ch_))
    if b_ == 'Ps' and m:
        m = max(vmax.get((b_, ch_ + d_), 0) for d_ in (-1, 0, 1))
    if not m or int(c['verse']) <= m + 3:
        continue
    fv = int(re.match(r'\d+', f['key'].split(':')[1]).group()) if f and re.match(r'\d+', f['key'].split(':')[1]) else None
    ok = [x for x in cands(int(c['verse'])) if 1 <= x <= m + 3]
    new = None
    if fv and ok:
        best = min(ok, key=lambda x: abs(x - fv))
        new = best if abs(best - fv) <= 2 else fv
    elif fv:
        new = fv
    elif len(ok) == 1:
        new = ok[0]
    if new:
        log.append(['', '', c['page'], c['migne_col'], c['quarter'], c['version'], c['verse'], c['cell_no'], 'auto',
                    'impossible verse number corrected', c['verse'], new, f"chapter has {m} verses" + (f"; Field {fv}" if fv else '')])
        c['review'].append({'verse_auto': new, 'from': c['verse'], 'verse_guess': not fv})
        c['verse'] = new; c['verse_from'] = 'range check'
        n_vfix += 1
    else:
        c['review'].append({'flag': f"verse {c['verse']} beyond the chapter ({m})"})
        n_vbad += 1
print('impossible verse numbers corrected', n_vfix, '; left (flagged)', n_vbad)

# insert split-off cells after their cell
by = collections.defaultdict(list)
for n, e in extra_cells:
    by[n].append(e)
out = []
for c in cs:
    out.append(c)
    out += by.get(c['cell_no'], [])
with open(hx / f'{P}_hexapla_reviewed.jsonl', 'w', encoding='utf-8') as fh:
    for c in out:
        c.pop('_toks', None); c.pop('_done', None)
        fh.write(json.dumps(c, ensure_ascii=False) + '\n')
with open(hx / f'{P}_review_applied.tsv', 'w', encoding='utf-8', newline='') as fh:
    wr = csv.writer(fh, delimiter='\t', lineterminator='\n')
    wr.writerow(['id', 'priority', 'pdf_page', 'migne_col', 'quarter', 'version', 'verse', 'cell_no', 'status',
                 'action', 'before', 'after', 'reviewer_note'])
    for r in log:
        wr.writerow([str(x).replace('\t', ' ').replace('\n', ' ') for x in r])
print('greek:', collections.Counter(r[9].split(' (')[0] for r in log).most_common())
print('cells changed', sum(1 for c in cs if c['text'] != c['text_ocr']), 'excluded', sum(1 for c in cs if c.get('exclude')),
      'split-off cells', len(extra_cells))

# the held "ok" items: a list to check again
if HELD:
    with open(hx / f'{P}_review_held.tsv', 'w', encoding='utf-8', newline='') as fh:
        wr = csv.writer(fh, delimiter='\t', lineterminator='\n')
        cols = ['id', 'priority', 'category', 'pdf_page', 'migne_col', 'quarter', 'version', 'verse', 'word', 'suggestion',
                'ocr_cell', 'field_reading', 'snip']
        wr.writerow(cols + ['status', 'correction', 'note'])
        for d in HELD:
            wr.writerow([items[d['id']][k].replace('\t', ' ') for k in cols] + ['', '', ''])
    print('held ok items', len(HELD), collections.Counter(items[d['id']]['priority'] for d in HELD))

# ---------------- Hebrew
H = rd(hx / 'hebrew_review' / f'{P}_hebrew_review.tsv')
hdp = hx / f'{P}_hebrew_review_decisions.tsv'
HD = {r['id']: r for r in rd(hdp)} if hdp.exists() else {}
hc = collections.Counter()
with open(hx / f'{P}_hebrew_checked.tsv', 'w', encoding='utf-8', newline='') as fh:
    wr = csv.writer(fh, delimiter='\t', lineterminator='\n')
    wr.writerow(['id', 'pdf_page', 'migne_col', 'quarter', 'ref_list', 'ref_checked', 'status', 'hebrew', 'ocr', 'note'])
    for h in H:
        d = HD.get(h['id'], {})
        st = d.get('status', '')
        ref = d.get('ref') or h['ref']
        heb = d.get('transcription', '').strip()
        hc[st or 'no decision'] += 1
        wr.writerow([h['id'], h['pdf_page'], h['migne_col'], h['quarter'], h['ref'], ref, st or 'unchecked', heb,
                     h['ocr_tesseract'], d.get('note', '')])
extra_ids = [k for k in HD if int(k) > len(H)]
print('hebrew:', dict(hc), '; rows in the decisions file beyond the list (ignored):', len(extra_ids))
