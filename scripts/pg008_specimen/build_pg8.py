import re, json, sys, difflib, csv
sys.path.insert(0, '.')
from decisions import FRONT, MAIN, REASON_FRONT
src = open('print/pg008_migne.tex', encoding='utf-8').read()
tex = src.split('\n')
# --- preamble: monochrome, english, footer, [lat.] marker
pre_end = tex.index('\\begin{document}')
pre = '\n'.join(tex[:pre_end])
pre = pre.replace('\\definecolor{rubric}{HTML}{8B261D}', '\\definecolor{rubric}{HTML}{000000}')
pre = pre.replace('\\definecolor{inkcolor}{HTML}{231F1B}', '\\definecolor{inkcolor}{HTML}{000000}')
pre = pre.replace('\\definecolor{rulegray}{HTML}{B8B0A4}', '\\definecolor{rulegray}{HTML}{8C8C8C}')
pre = pre.replace('\\setotherlanguage{latin}', '\\setotherlanguage{latin}\n\\setotherlanguage{english}')
n = 0
FOOT = '\\fancyfoot[C]{\\small\\textlatin{Editio Digitalis Open-Access (CC BY 4.0) \\textperiodcentered{} specimen, OCR not proofread \\textperiodcentered{} p.~\\thepage}}'
pre, n = re.subn(r'(?m)^\\fancyfoot\[C\].*$', lambda _: FOOT, pre)
assert n == 1
pre += '\n\\newcommand{\\pglat}{{\\color{rulegray}\\footnotesize\\textlatin{[lat.]}}}\n\\fancypagestyle{plain}{\\fancyhf{}\\fancyfoot[C]{\\small\\textlatin{Editio Digitalis Open-Access (CC BY 4.0) \\textperiodcentered{} \\thepage}}\\renewcommand{\\headrulewidth}{0pt}}\n'
body = tex[pre_end + 1:]
out = []; log = []; col = None; fidx = 0; pending_drop = None
LINE = re.compile(r'\\(pgline|pgparagraph|pgturnover)\{(.*)\}$')
used_main = set()
def edit(orig, kept):
    """kept text with [lat.] where the removed words were"""
    a, b = orig.split(), kept.split()
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    res = []
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == 'equal': res += a[a1:a2]
        elif op == 'delete': res.append('\\pglat{}')
        else: res += b[b1:b2] + (['\\pglat{}'] if op == 'replace' else [])
    return ' '.join(res)
i = 0
while i < len(body):
    l = body[i]
    m = re.match(r'\\renewcommand\{\\currentpgcol\}\{PG 8, col\. (\d+)\}', l)
    if m: col = int(m.group(1))
    m = LINE.match(l)
    if m:
        kind, content = m.group(1), m.group(2)
        sec = re.match(r'(\\pgsec\{\w\})', content)
        secs = sec.group(1) if sec else ''
        text = re.sub(r'\\pgsec\{\w\}', '', content).strip()
        dec = 'keep'
        if col < 49:
            fidx += 1
            if fidx in FRONT: dec = FRONT[fidx]
        elif (col, text) in MAIN:
            dec = MAIN[(col, text)]; used_main.add((col, text))
        if dec is None:
            log.append((col, 'line removed', text, ''))
            # one marker for a run of removed lines; keep a section letter
            if out and out[-1].endswith('\\pglat{}}') and not secs:
                i += 1; continue
            out.append(f'\\pgline{{{secs}\\pglat{{}}}}')
            i += 1; continue
        if dec != 'keep':
            new = edit(text, dec)
            log.append((col, 'part of line removed', text, dec))
            out.append(f'\\{kind}{{{secs}{new}}}')
            i += 1; continue
    out.append(l)
    i += 1
assert used_main == set(MAIN), set(MAIN) - used_main
assert fidx == 433, fidx
doc = out[:]
# front matter after \begin{document}
fm = open('frontmatter.tex', encoding='utf-8').read()
res = pre + '\n\\begin{document}\n' + fm + '\n'.join(doc) + '\n'
open('build/PG008_Clemens_Alexandrinus_I_Print.tex', 'w', encoding='utf-8').write(res)
with open('build/PG008_latin_removed.tsv', 'w', encoding='utf-8', newline='') as fh:
    w = csv.writer(fh, delimiter='\t', lineterminator='\n')
    w.writerow(['migne_col', 'action', 'ocr_line_as_read', 'kept'])
    for r in log: w.writerow(r)
print(len(log), 'edits;', sum(1 for r in log if r[1] == 'line removed'), 'lines removed')
