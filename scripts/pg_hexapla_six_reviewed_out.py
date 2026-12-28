import csv, json, collections, html, sys
RV = sys.argv[1] if len(sys.argv) > 1 else 'rv'
R = list(csv.DictReader(open(f'{RV}/six/PG015_hexapla_six_columns.tsv', encoding='utf-8'), delimiter='\t'))
F = [('hebrew', 'Hebrew'), ('transliteration', 'Transliteration'), ('aquila', 'Aquila'),
     ('symmachus', 'Symmachus'), ('lxx', 'LXX (Ο΄)'), ('theodotion', 'Theodotion')]
by = collections.OrderedDict()
for r in R: by.setdefault(r['book'], []).append(r)
def cell(t): return t.replace('|', '¦').strip()
for b, rows in by.items():
    out = [f"# {b} — Origen's Hexapla, ed. Montfaucon (PG 15)\n",
           "Six columns as in the Hexapla: Hebrew, Hebrew in Greek letters, Aquila, Symmachus, the Seventy, Theodotion. "
           "OCR of Migne, PG 15, checked and corrected (3 December 2026). Greek: the words listed for review were checked and corrected, the other words are uncorrected OCR; Hebrew: transcribed from the scan, consonants only). ⟦?⟧ = uncertain cell, verse number guessed, or partly illegible Hebrew; ⟦u⟧ = Hebrew not yet checked (OCR); ⟦~⟧ = Hebrew line whose verse was not printed: placed by the checker's verse or by its position beside the Greek columns; ⟦÷⟧ = text cut from a cell that ran over several verses (cut at the verse boundaries of the Septuagint or of Field's readings – check). "
           "Chapters and verses are Montfaucon's; `col.` = Migne columns of the facing pages.\n"]
    ch = None
    for r in rows:
        if r['chapter_montfaucon'] != ch:
            ch = r['chapter_montfaucon']
            out.append(f"\n## {b} {ch}\n\n| v. | " + " | ".join(h for _, h in F) + " | col. |\n|---|" + "---|" * len(F) + "---|")
        out.append(f"| {r['verse']} | " + " | ".join(cell(r[k]) for k, _ in F) + f" | {r['migne_cols']} |")
    open(f"{RV}/six/{b.replace(' ', '_')}.md", 'w', encoding='utf-8').write('\n'.join(out) + '\n')
data = json.dumps([[r['book'], r['chapter_montfaucon'], r['verse'], r['migne_cols']] + [r[k] for k, _ in F] for r in R], ensure_ascii=False)
page = open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'pg_hexapla_six_reviewed_template.html'), encoding='utf-8').read().replace('__DATA__', data)
open(f'{RV}/six/PG015_hexapla_six_columns.html', 'w', encoding='utf-8').write(page)
print({b: len(v) for b, v in by.items()})
