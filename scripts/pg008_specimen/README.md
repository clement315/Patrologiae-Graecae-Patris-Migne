# PG 8 specimen edition 0.9.0

Builds `texts/PG008/PG008_Clemens_Alexandrinus_I_Print.pdf` and `PG008_Greek_Text_CCBY4.zip` from the
book-proof TeX of the PG 8 pipeline (`revised_work/PG_008`, `build_pg08_book_proof.py`, run of 24 Nov 2026)
and its column images (`print/scans/`, not in this repository).

- `decisions.py`: the Latin of Migne read as Greek by the OCR, decided line by line against the column
  images (front matter by line number in reading order, main text by column and line).
- `build_pg8.py`: monochrome page style, CC BY footer, `[lat.]` marks, editorial notes (`frontmatter.tex`);
  writes the TeX and `PG008_latin_removed.tsv`. Compile with XeLaTeX twice (Gentium Plus).
- `corpus.py`: TXT and column-indexed JSONL from the same TeX, zipped with a README.
