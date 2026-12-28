import json, collections, re, csv, os
import sys
RV = sys.argv[1] if len(sys.argv) > 1 else 'rv'
cs = [json.loads(l) for l in open(f'{RV}/PG015_hexapla_reviewed.jsonl', encoding='utf-8')]
n_excl = sum(1 for c in cs if c.get('exclude'))
cs = [c for c in cs if not c.get('exclude') and c['text'].strip()]
HCHK = {r['id']: r for r in csv.DictReader(open(f'{RV}/PG015_hebrew_checked.tsv', encoding='utf-8'), delimiter='\t')}
import collections
_W = json.load(open('wlc_cons_all.json', encoding='utf-8'))
_O = {'Gen': 'Genesis', 'Exod': 'Exodus', 'Lev': 'Leviticus', 'Num': 'Numbers', 'Deut': 'Deuteronomy', 'Josh': 'Joshua', 'Judg': 'Judges', 'Ruth': 'Ruth', '1Sam': 'I Samuel'}
VMAX = collections.Counter()
for _k in _W:
    _b, _c, _v = _k.split('.')
    if _b in _O: VMAX[(_O[_b], int(_c))] = max(VMAX[(_O[_b], int(_c))], int(_v))
VMAX = dict(VMAX)
_SUB = {'4': '1', '9': '2', '5': '3', '6': '5', '8': '3', '7': '1', '3': '2'}
def VC(v):
    s_ = str(v); o_ = set(int(s_[:i] + _SUB[ch] + s_[i + 1:]) for i, ch in enumerate(s_) if ch in _SUB)
    if len(s_) == 2: o_.add(int(s_[1]))
    return o_

heb = json.load(open('rows.json'))
ORDER = ['Genesis','Exodus','Leviticus','Numbers','Deuteronomy','Joshua','Judges','Ruth','I Samuel','II Kings']
# reading order, carry the book
cs.sort(key=lambda c: (c['page'], c['region'], c['y'] or 0))
book = None
reg_book = {}; reg_ch = collections.defaultdict(collections.Counter)
page_fb = collections.defaultdict(collections.Counter)
for c in cs:
    f = c.get('field')
    if f: page_fb[c['page']][f['book']] += 1
lay = {}
for l in open('work/PG015/hexapla/layout.jsonl'):
    r = json.loads(l); lay[r['page']] = r['kind']
def partner(p):
    # Montfaucon prints the Hebrew / transliteration / Aquila page, then facing it Symmachus / LXX / Theodotion
    if lay.get(p) == 'hebaq' and lay.get(p + 1) == 'soth': return p + 1
    if lay.get(p) == 'soth' and lay.get(p - 1) == 'hebaq': return p - 1
    return None
for c in cs:
    fb = page_fb.get(c['page'], collections.Counter()) + page_fb.get(partner(c['page']), collections.Counter())
    b = fb.most_common(1)[0][0] if fb else c['book_head']
    if b and b in ORDER and (book is None or ORDER.index(b) >= ORDER.index(book)):
        book = b
    c['_book'] = book
    reg_book[(c['page'], c['region'])] = book
    if c['chapter_migne']: reg_ch[(c['page'], c['region'])][c['chapter_migne']] += 1
VER = {'Hebr-gr': 'translit', 'Ἀ': 'aquila', 'Σ': 'symmachus', 'Ο΄': 'lxx', 'Θ': 'theodotion'}
# chapter: Field's chapter where the cell is linked; otherwise from the linked cells around it in the
# same column (a verse number lower than the last one starts the next chapter); else the region's majority
by_crop = collections.defaultdict(list)
for c in cs: by_crop[(c['page'], c['region'], c['crop'])].append(c)
reg_fch = collections.defaultdict(collections.Counter)
for c in cs:
    f = c.get('field')
    if f and f['book'] == c['_book']: reg_fch[(c['page'], c['region'])][int(f['key'].split(':')[0])] += 1
GFIX = [0]
for k, lst in by_crop.items():
    lst.sort(key=lambda c: c['y'] or 0)
    known = [None] * len(lst)
    for i, c in enumerate(lst):
        f = c.get('field')
        if f and f['book'] == c['_book']: known[i] = int(f['key'].split(':')[0])
    rk = (k[0], k[1])
    pk = (partner(k[0]), k[1])
    base = reg_fch[rk].most_common(1)[0][0] if reg_fch.get(rk) else (reg_fch[pk].most_common(1)[0][0] if reg_fch.get(pk) else None)
    # verse numbers that cannot exist in the chapter: misread digits; take the reading that fits between its neighbours
    pch = next((x for x in known if x), None) or base or (lst[0].get('chapter_migne') if lst else None)
    mxv = VMAX.get((lst[0]['_book'], pch), 999) + 3 if lst else 999
    for i, c in enumerate(lst):
        v = c['verse']
        if v is None or v <= mxv: continue
        pv = next((lst[j]['verse'] for j in range(i - 1, -1, -1) if lst[j]['verse'] and lst[j]['verse'] <= mxv), 0)
        nv = next((lst[j]['verse'] for j in range(i + 1, len(lst)) if lst[j]['verse'] and lst[j]['verse'] <= mxv), mxv)
        ok_ = sorted(x for x in VC(v) if 1 <= x <= mxv)
        fit = [x for x in ok_ if pv <= x <= nv + 1] or ok_
        if fit:
            c['verse'] = min(fit, key=lambda x: abs(x - (pv + 1))); c['_vguess'] = True; GFIX[0] += 1
    # forward pass
    ch = None; lastv = None
    for i, c in enumerate(lst):
        v = c['verse']
        if known[i]: ch = known[i]
        elif ch is not None and v is not None and lastv is not None and v < lastv - 3: ch += 1
        c['_ch'] = ch
        if v is not None: lastv = v
    # cells before the first known one
    first = next((i for i, x in enumerate(known) if x), None)
    if first is not None:
        ch = known[first]; nextv = lst[first]['verse']
        for i in range(first - 1, -1, -1):
            v = lst[i]['verse']
            if v is not None and nextv is not None and v > nextv + 3: ch -= 1
            lst[i]['_ch'] = ch
            if v is not None: nextv = v
    for c in lst:
        if c.get('_ch') is None: c['_ch'] = base or c['chapter_migne']
table = collections.OrderedDict()
def slot(b, ch, v):
    k = (b, ch, v)
    if k not in table:
        table[k] = {'hebrew': [], 'translit': [], 'aquila': [], 'symmachus': [], 'lxx': [], 'theodotion': [], 'cols': set(), 'pages': set()}
    return table[k]
from split import split_cell, ref_words
# one unit per (column sequence) cell; a cell without a verse number continues the one above it
units = []
unplaced = 0
for k, lst in by_crop.items():
    seq = []
    for c in lst:
        col = VER[c['version']]
        t = ((c.get('siglum') + ' ') if c.get('siglum') else '') + c['text']
        unc = ((c['conf'] or 1) < 0.8 and not any('id' in r for r in c.get('review', []))) or any(r.get('verse_guess') for r in c.get('review', [])) or bool(c.get('_vguess'))
        if c['verse'] is None:
            if seq: seq[-1]['text'] += ' ' + t; seq[-1]['unc'] |= unc; continue
            unplaced += 1; continue
        if not (c['_book'] and c['_ch']): unplaced += 1; continue
        seq.append({'book': c['_book'], 'ch': c['_ch'], 'v': int(c['verse']), 'col': col, 'text': t, 'unc': unc,
                    'cols': {f"{c['migne_col']}{c['quarter'].replace('≈','')}"}, 'page': c['page']})
    for i, u in enumerate(seq):
        nxt = seq[i + 1] if i + 1 < len(seq) else None
        if u['col'] == 'translit':
            units.append(u); continue
        if nxt and nxt['ch'] == u['ch'] and nxt['v'] > u['v'] + 1:
            verses = list(range(u['v'], min(nxt['v'], u['v'] + 10)))
        elif nxt is None or nxt['ch'] != u['ch']:
            verses = list(range(u['v'], u['v'] + 6))
        else:
            verses = [u['v']]
        parts = split_cell(u['text'].split(), u['book'], u['ch'], verses, u['col']) if len(verses) > 1 else None
        if parts:
            for v, w in parts:
                units.append(dict(u, v=v, text=' '.join(w), split=True))
        else:
            units.append(u)
n_split = sum(1 for u in units if u.get('split'))
for u in units:
    s = slot(u['book'], u['ch'], u['v'])
    s[u['col']].append(u['text'] + (' ⟦?⟧' if u['unc'] else '') + (' ⟦÷⟧' if u.get('split') else ''))
    s['cols'] |= u['cols']; s['pages'].add(u['page'])
print('units', len(units), 'from split cells', n_split)
# Hebrew. 1) the verse rows of the Hebrew column resolved by the table pass (PG015_hebrew.tsv);
# 2) where that pass found no rows (no verse number resolved on the page), every line tesseract read in the
# Hebrew column, given the verse of the row it stands in: the nearest Greek cell starting at or above it,
# in the same region or on the facing page.
DIS = []; HSLOT = []; hunpl = 0; HFIX = [0]
hp = 0; hl = 0; extra = []; hdrop = 0; agree = collections.Counter()
def parse_ref(r):
    m = re.match(r'(.+?) (\d+):(\d+)$', r or '')
    return (m.group(1), int(m.group(2)), int(m.group(3))) if m else (None, None, None)
def heb_text(h, o):
    if h['status'] in ('ok', 'unclear') and h['hebrew']:
        return h['hebrew'] + (' ⟦?⟧' if h['status'] == 'unclear' else '')
    return re.sub(r'\s*\d+\s*', ' ', o['ocr']).strip() + ' ⟦u⟧'     # not checked
reg_cells = collections.defaultdict(list)
for c in cs: reg_cells[(c['page'], c['region'])].append(c)
have_rows = set()
for o in heb:
    k = (o['pdf_page'], o['region'])
    if not o['printed_verse']: continue
    pool = [c for c in reg_cells.get(k, []) if c.get('field')] or reg_cells.get((partner(k[0]), k[1])) or reg_cells.get(k)
    if not pool: continue
    y = (o['ys'] or [0])[0]; v = int(o['printed_verse'])
    cand = [c for c in pool if c['verse'] == v] or pool
    c = min(cand, key=lambda c: abs((c['y'] or 0) - y))
    if not (c['_book'] and c['_ch']): continue
    have_rows.add(k)
    h = HCHK[str(o['id'])]
    rb, rc, rv_ = parse_ref(h['ref_checked'])
    agree[(rb, rc, rv_) == (c['_book'], c['_ch'], v)] += 1
    DIS.append((o['id'], h['ref_list'], (rb, rc, rv_), (c['_book'], c['_ch'], v)))
    if h['status'] == 'nothebrew': hdrop += 1; continue
    key = (c['_book'], c['_ch'], v)          # the row stands beside these Greek cells; MT word matching misplaces short excerpts
    if v > VMAX.get((c['_book'], c['_ch']), 999) + 3:    # misread verse number of the Hebrew row
        _np = [x for x in reg_cells.get(k, []) if x['verse'] and abs((x['y'] or 0) - y) < 200 and x['verse'] in VC(v)]
        if _np:
            near = min(_np, key=lambda x: abs((x['y'] or 0) - y))
            key = (c['_book'], c['_ch'], near['verse']); HFIX[0] += 1
        elif (_n2 := [x for x in reg_cells.get(k, []) if x['verse'] and x['verse'] <= VMAX.get((c['_book'], c['_ch']), 999) + 3 and abs((x['y'] or 0) - y) < 40]):
            key = (c['_book'], c['_ch'], min(_n2, key=lambda x: abs((x['y'] or 0) - y))['verse']); HFIX[0] += 1
        elif rb == c['_book'] and rc is not None and abs(rc - c['_ch']) <= 1:
            key = (rb, rc, rv_); HFIX[0] += 1
        else:
            ok_ = [x for x in VC(v) if x <= VMAX.get((c['_book'], c['_ch']), 999) + 3]
            if len(ok_) == 1: key = (c['_book'], c['_ch'], ok_[0]); HFIX[0] += 1
    HSLOT.append(key)
    s = slot(*key)
    s['hebrew'].append(heb_text(h, o)); s['pages'].add(o['pdf_page']); hp += 1
for o in heb:
    if o['printed_verse'] or o.get('ref_from') == 'position': continue
    h = HCHK[str(o['id'])]
    rb, rc, rv_ = parse_ref(h['ref_checked'])
    if h['status'] == 'nothebrew' or not h['hebrew']: continue
    if not rb:      # no reference: the verse of the Greek row it stands beside
        p, reg = o['pdf_page'], o['region']; y = (o['ys'] or [0])[0]
        pool = [c for c in (reg_cells.get((p, reg), []) + reg_cells.get((partner(p), reg), [])) if c['verse'] is not None and c['_ch']]
        if not pool: hunpl += 1; continue
        above = [c for c in pool if (c['y'] or 0) <= y + 20]
        c = max(above, key=lambda c: c['y'] or 0) if above else min(pool, key=lambda c: c['y'] or 0)
        rb, rc, rv_ = c['_book'], c['_ch'], c['verse']
    HSLOT.append((rb, rc, rv_))
    s = slot(rb, rc, rv_); s['hebrew'].append(heb_text(h, o) + ' ⟦~⟧'); s['pages'].add(o['pdf_page']); hp += 1
for o in heb:
    if o['printed_verse'] or o.get('ref_from') != 'position': continue
    h = HCHK[str(o['id'])]
    if h['status'] == 'nothebrew': hdrop += 1; continue
    rb, rc, rv_ = parse_ref(h['ref_checked'])
    if h['ref_checked'] != h['ref_list']: agree['position: verse corrected by checker'] += 1
    if not rb:
        rb, rc, rv_ = o['book'], o['chapter'], o['verse']
    HSLOT.append((rb, rc, rv_))
    s = slot(rb, rc, rv_)
    s['hebrew'].append(heb_text(h, o) + ' ⟦~⟧'); s['pages'].add(o['pdf_page']); hl += 1
print('hebrew: placement of verse rows agrees with the checked reference', dict(agree), '; not Hebrew dropped', hdrop, '; Greek cells excluded', n_excl)

print('hebrew rows placed', hp, 'of', len(heb), '; lines placed by position', hl)
keys = sorted(table, key=lambda k: (ORDER.index(k[0]), k[1], k[2]))
print(len(keys), 'verses; unplaced cells', unplaced)
os.makedirs(f'{RV}/six', exist_ok=True)
F = ['hebrew', 'translit', 'aquila', 'symmachus', 'lxx', 'theodotion']
with open(f'{RV}/six/PG015_hexapla_six_columns.tsv', 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh, delimiter='\t', lineterminator='\n')
    w.writerow(['book', 'chapter_montfaucon', 'verse', 'migne_cols', 'pdf_pages', 'hebrew', 'transliteration', 'aquila', 'symmachus', 'lxx', 'theodotion'])
    for k in keys:
        s = table[k]
        w.writerow(list(k) + [' '.join(sorted(s['cols'])), ' '.join(map(str, sorted(s['pages'])))] + [' '.join(s[f]).replace('\t', ' ') for f in F])
json.dump({'|'.join(map(str, k)): {f: table[k][f] for f in F} | {'cols': sorted(table[k]['cols']), 'pages': sorted(table[k]['pages'])} for k in keys}, open(f'{RV}/six/_data.json', 'w'), ensure_ascii=False)
cov = collections.Counter(f for k in keys for f in F if table[k][f])
print(cov)

import pickle; pickle.dump(DIS, open(f'{RV}/_dis.pkl','wb'))

F2 = ['translit', 'aquila', 'symmachus', 'lxx', 'theodotion']
hs = set(HSLOT)
print('hebrew verses', len(hs), 'with Greek in the same verse', sum(1 for k in hs if any(table[k][f] for f in F2)))

print('checked Hebrew rows without any place', hunpl, '; Hebrew verse numbers corrected', HFIX[0], '; Greek verse numbers corrected in the table', GFIX[0])
