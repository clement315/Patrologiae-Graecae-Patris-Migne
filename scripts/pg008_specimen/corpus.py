import re, json, sys, zipfile, os
tex = open('build/PG008_Clemens_Alexandrinus_I_Print.tex', encoding='utf-8').read().split('\n')
start = tex.index('\\pagenumbering{arabic}')
cols = []; col = None
for l in tex[start:]:
    m = re.match(r'\\renewcommand\{\\currentpgcol\}\{PG 8, col\. (\d+)\}', l)
    if m:
        col = int(m.group(1)); cols.append({"pg_volume": 8, "pg_column": col, "rows": []}); continue
    m = re.match(r'\\(pgline|pgparagraph|pgturnover)\{(.*)\}$', l)
    if m and cols:
        c = m.group(2)
        s = re.match(r'\\pgsec\{(\w)\}', c)
        t = re.sub(r'\\pgsec\{\w\}', '', c).replace('\\pglat{}', ' ')
        t = re.sub(r'\s+', ' ', t).strip()
        if not t: continue
        rows = cols[-1]["rows"]
        rows.append({"line_idx": len(rows) + 1, "section": s.group(1) if s else None, "text": t,
                     **({"turnover": True} if m.group(1) == 'pgturnover' else {})})
assert all('\\' not in r['text'] for c in cols for r in c['rows']), [r['text'] for c in cols for r in c['rows'] if '\\' in r['text']][:5]
os.makedirs('release', exist_ok=True)
txt = ''.join(f"PG 8, col. {c['pg_column']}\n" + ''.join(r['text'] + '\n' for r in c['rows']) + '\n' for c in cols)
jl = ''.join(json.dumps(c, ensure_ascii=False) + '\n' for c in cols)
readme = """# PG 08 Greek text

Specimen version 0.9.0. Clement of Alexandria, volume I (PG 8, cols. 13-1381).

Source edition: J.-P. Migne, Patrologiae Graecae cursus completus, tomus VIII (Paris, 1857).
Digital transcription: PG_OCR project (kraken OCR of the Internet Archive scan
patrologiae_cursus_completus_gr_vol_008_clemens_alexandrinus_1, two scans merged word by word).
This text records the spelling and physical line divisions of the Migne edition. It has NOT been
proofread line by line (estimated word error rate about 3% without accents, 4-5% with accents).
Latin of Migne read as Greek by the OCR has been removed (list: PG008_latin_removed.tsv in the repository).
The JSONL file holds one record per printed column (section = Migne's letter A-D where it begins;
turnover = a word set at the line end in the print). In the TXT file, headings identify the printed columns.

Attribution: PG_OCR project, PG 08 Greek text, specimen version 0.9.0, from Migne's Patrologia Graeca VIII.
The project's transcription and editorial contributions are offered under Creative Commons Attribution 4.0 International.
License: https://creativecommons.org/licenses/by/4.0/
"""
with zipfile.ZipFile('release/PG008_Greek_Text_CCBY4.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for name, data in [('README.md', readme), ('PG008_Greek_Text.txt', txt), ('PG008_Greek_Text.jsonl', jl)]:
        zi = zipfile.ZipInfo(name, date_time=(2026, 12, 2, 12, 0, 0)); zi.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(zi, data)
print(len(cols), 'columns', sum(len(c['rows']) for c in cols), 'lines')
