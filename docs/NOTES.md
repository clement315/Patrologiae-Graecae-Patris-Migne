# Development notes (October 2026)

Chronological notes on decisions, test runs and errors found while building the pipeline on PG 94.

## Environment (development machine: RTX 4050 Laptop, 6 GB)
- Windows: `E:\PG_OCR` (uv + Python 3.11, CPU torch, ultralytics, Calfa layout model `models\REG-YOLOv12s.pt`)
- WSL2 Ubuntu 24.04: `~/kraken-env` (kraken 7.x, CUDA torch, + ultralytics, PyMuPDF).
- Scripts in `E:\PG_OCR\scripts\`: `prepare_gt.py`, **`pg_train.sh`**, **`pg_ocr.sh` + `pg_ocr_volume.py` (v2.6) + `pg_merge.py` (2.2)**, **`notify.sh`** (Windows toast from WSL; both main scripts notify at the end, `NOTIFY=0` to switch off).

## Training (pg_train.sh)
- `bash /mnt/e/PG_OCR/scripts/pg_train.sh` (prepare → train → test), `--status`, `--resume`, `--new`, `--test`; watchdog (NaN / no learning) with one lr-3e-4 retry.
- **run_20261025_224654 (bf16-mixed): FAILED.**
- **run_20261025_233839 (batch 8, 32-true, warmup 1000, clip 1.0, lr 1e-3): current model** `best_0.9885.safetensors`. **Test CER 0.96 %, WER 4.66 %** (paper 1.05 % / 4.69 %).

## Volume recognition pipeline (pg_ocr.sh / pg_ocr_volume.py)
- `bash /mnt/e/PG_OCR/scripts/pg_ocr.sh 94 420-431` (or `all`). Resumable; finished stages are skipped.
- Steps: page image → ~3300 px gray → Calfa YOLO → Greek boxes → crop (pad x 4 / y 12) → nlbin binarisation → pad to ≥ 1800 px height → `kraken segment -bl ocr` → PageXML → text.
- Greek-box rule: reject if wider than 60 % of page or (conf < 0.6 AND ≥ 80 % inside a stronger Latin box); otherwise keep.
- Line rules: conf < 0.60 → `_suspect.tsv`; in a full-width Latin band and conf < 0.85 → suspect; **v2.5:** inside a Latin-column/footnote detection and conf < 0.85 → suspect ("in Latin/notes region").
- Titles are NOT read yet.

### Test results on PG 94 pp. 420–431 (tag v4 = v2.2)
- 23 columns, 0 failures, 415 lines, mean line conf 0.974.
- Remaining problems: italic Greek (scripture quotations), thin light print, paragraph-initial letter loss ('Ἐπὶ' → 'πὶ'), superscript footnote letters, stray ']', titles.

## Full run PG 94 pp. 414–634 (v4, script v2.4) – error analysis (2026-10-26)
- 221 pages, 409 columns, 0 OCR failures, 7,964 lines, 357,327 chars, mean line conf 0.967; 134 lines set aside.
- Lines < 0.80: 146; < 0.85: 253; < 0.90: 531 (these were still in the text).
- **Main error source = the scan, not the model.** The PDF (`patrologicursus53migngoog`) is 1-bit JBIG2 at 600 dpi. On ~23 columns (pp. 470–500 even pages, 444, 533, 615, 625) Google's threshold was too dark: strokes are 2× normal (median horizontal ink run ≥ 8 px at 3300 px page height, normal 5–7) and letter counters are filled. Erosion / thresholds cannot recover them. Stroke width separates bad from good columns almost perfectly.
- **Fix: second scan.** IA item `PatrologiaGraeca` has an independent Google scan of every volume ("Patrologia Graeca Vol. 094", other library copy, greyscale ~2380×3530, per-leaf JPG via `<prefix>_jp2.tar/<prefix>_jp2%2F<prefix>_NNNN.jp2&ext=jpg`). P. 533 is perfectly legible there. Leaf offsets vary (+62 … +100; the alt scan contains some pages twice) → pages are mapped by matching OCR words against the item's `_hocr_searchtext.txt.gz` + `_hocr_pageindex.json.gz` (PDF p. 522 = alt leaf 612, p. 533 = leaf 623).
- Other errors found:
  - **Duplicate scan:** PDF pp. 483–484 repeat pp. 481–482 → text appeared twice.
  - **Latin footnotes read as Greek:** p. 444 c2, ~31 lines.
  - The 4 "fragmented" columns (p467_c1, p548_c2, p588_c1, p606_c1) were false alarms (short paragraph ends).
  - Remaining model errors: italic scripture quotations, chapter headings (ΚΕΦ.), paragraph initials, accents/breathings (~1–2 % CER on clean pages).

## Script v2.5 (pg_ocr_volume.py) + pg_merge.py 1.0
- `SOURCE=alt RUN=v5 bash pg_ocr.sh 94 <pages>`: page images from the IA alt scan (cached in data/alt/PG094/, page map in work/PG094/v5/altmap.json; needs v4 lines as reference).
- Stroke width per column recorded (`stroke` in layout.jsonl); summary lists `columns_heavy_ink` (≥ 8 px).
- Duplicate pages (word Jaccard > 0.6 with one of the 3 previous pages) skipped → `duplicate_pages_skipped`.
- Fragment check only for columns with ≥ 5 lines.
- Lines with conf < 0.80 are marked `⟦?⟧` in the reading text.
- `bash pg_ocr.sh 94 merge v4,v5` → output/PG094/best (per page the run with higher mean conf; merge_report.tsv).

## Alt-scan test v5 (37 pages, 2026-10-26) and v2.6
- Over-inked pages fixed: p533 0.785 → 0.986, p494 0.839 → 0.983, p488/490/492/498 ~0.88 → 0.98; stroke 4–6 px on all alt columns. Overall merged lines < 0.80: 146 → 92.
- On clean pages the alt scan is not better (p499 v4 better, p539 v5 better; 30–40 of ~45 lines differ by 1–2 chars) → the two scans are complementary: combine word by word.
- Bugs found: (1) nested Greek boxes read twice (a weak box spanning a whole column pair contains the real ones): v4 pp. 444, 461, 466, 542, 557; v5 p. 491. (2) alt page map interpolated p625 → leaf 715 (= p615) because only requested pages were matched; p625 then dropped as duplicate.
- v2.6: drop_nested() (layout and text stage); page map from all reference pages, gaps interpolated from direct neighbours, stale alt pages redone; PGxxx_words.jsonl with word confidences; STAGES=text option.
- pg_merge 2.0: base run per page, lines paired by similarity, differing words chosen by kraken word confidence; known + detected duplicate pages skipped.

## Full v5 run + merge (2026-10-26, 13:00)
- v5 (alt scan, 414–634): 7,739 lines, mean conf 0.9815, 74 set aside, 0 heavy-ink columns; duplicates p483=p481, p484=p482 detected.
- v4 re-texted with 2.6: 7,765 lines (nested-box duplicates and p444 Latin notes removed).
- Both scans miss some lines (segmenter skips a line at column top/bottom; e.g. p521, p540, p487) → merge adds lines only the other run has (34 lines).
- pg_merge 2.2: global line alignment (trigram similarity), word choice by frequency-in-volume (rare form ≤ 2 occurrences vs frequent similar form; grave/acute left to confidence) else kraken word confidence. Sample check: ~88 % of 1:1 disagreements decided correctly by confidence alone; frequency rule fixes ~230 more.
- Merged: 218 pages, 7,779 lines, mean conf 0.985, lines < 0.80: 37, < 0.90: 89 (v4 alone: 146 / 531). Random sample of 30 lines: ~7 errors in ~1,400 chars (≈ 0.5 % CER). Remaining: footnote call letters read as letters (stray 'τ'), lost paragraph initials (λεύσεται for Ἐλεύσεται), ἑ/ἐ, italics.

## pg_structure.py (`bash pg_ocr.sh 94 structure`)
- Migne columns from the IA OCR running heads of the main item (patrologicursus53migngoog), fitted as left col = 2·e + c (e = page index without duplicate scans): PDF p.412 = col. 789/790, p.414 = 793, p.482 = 929, p.485 = 931, p.522 = 1005, p.633 = 1227/1228. Book from "LIB. III." in the heads (smoothed).
- Greek title boxes (MainText_Title on the Greek side, not inside a column) cropped from the base run's page image and OCR'd with kraken (work/PG094/titles/). Headings "ΚΕΦΑΛ. ΙΔʹ [ΚΗʹ]." parsed (Greek numerals), checked against the sequence; inferred numbers reported.
- Outputs output/PG094/structured/: PG094_structured.md (books, chapters, paragraphs, [col. N] markers, ⟦?⟧), PG094_chapters.tsv, chapters/chNNN.txt, structure_report.txt.
- **Expositio fidei starts at PDF p.412 (col. 789, ΚΕΦΑΛ. Αʹ), not 414 → pp. 412–413 still to OCR (v4 + v5, then merge).** v5 layout: 93 Greek title blocks + 6 inside columns ≈ 100 chapters.

## pg_structure.py 2.0 (2026-10-26 13:45)
- v1 failed: our model reads bold capitals badly ("ΚΕΦΑΛ. ΙΕʹ [ΚΘʹ]" → "ΚΕβΑΑ. ΙΕ."), so only 18 chapters were found.
- v2: heading candidates = Greek title blocks (+ weak blocks where the IA OCR expects headings, + in-column subject lines matched to IA subjects). Evidence for numbers: our OCR numeral, ABBYY headings in the IA OCR of both scans (alt item reads "ΚΕΦΑΛ. ΚΒ' [ΛϚ']. Περὶ πάθους…" well), Latin "CAP. XXI" in the main item. Books split where a heading reads 1 and the running head shows the next book; chapter numbers per book by dynamic programming (+1 per heading, skipped number costs 1.2, agreeing readings add score). Subject lines: our OCR (conf ≥ 0.9) else IA.
- Result on PG 94 Expositio: 98 of 100 chapters, books I 13(+1 missing) / II 30 / III 28(+1 missing) / IV 27 – matches Migne (14/30/29/27). Missing headings: I.4 (≈p416) and III.13 (≈p535, the DP puts the gap one chapter early → III.11–12 labels may be off by one). 69 numbers read, 29 inferred.

## PG 94 (John of Damascus vol. 1)
- Scan: archive.org `patrologicursus53migngoog` (839 leaves); Expositio fidei ≈ PDF pages 414–634. Alt scan: `PatrologiaGraeca` / "Patrologia Graeca Vol. 094" (957 leaves).
- Critical edition: Kotter, Die Schriften des Johannes von Damaskos.

## Zenodo ground truth (record 20008699)
- Use v2 only (266 pages with text, 11,058 lines; 34 layout-only). NFC unifies oxia/tonos. Footnote call numbers omitted in labels.
- Split (seed 42): train 212 / val 24 / test 30 pages.

## Works tables of PG 81-90 (pg_works.py 1.57, 2026-12-03)
- Built from the running heads of the IA OCR (main item; Latin heads often read as Greek letters, e.g. ΟΒΑΤΙΟ = ORATIO) and the Greek titles in the same OCR; a work that starts mid-page shares that page with the one before (`"cut": True`).
- Column anchors added from the printed column numbers in the heads where the column count had drifted: PG 84, 86.2, 87.3, 89, 90 (`SCAN_FIXES[...]["cols"]`).
- **Reference for later volumes:** Documenta Catholica Omnia gives, for each PG volume, a "Rerum conspectus pro columnis ordinatus" (works with their first column), e.g.
  `https://www.documentacatholicaomnia.eu/1815-1875,_Migne,_PG_Volumen_098_Rerum_Conspectus_Pro_Columnis_Ordinatus,_MGR.html`
  (change the volume number). Use it to name the works and check their column limits before the split; the page numbers still come from `works/pagecols.tsv`. In December 2026 the site's TLS certificate had expired, so it could not be read automatically; save the page locally (e.g. `E:\PG_OCR\data\dco\PG098.html`) if needed.

## Works tables of PG 97-100 (pg_works.py 1.62, 2026-12-05)
- Works named and limited by the Documenta Catholica Omnia column tables (saved locally in `E:\PG_OCR\data\dco\`); the column of each work's start was turned into a PDF page with the corrected page columns, and the Greek start checked in the OCR text.
- The PatrologiaGraeca scans of these volumes repeat single leaves (pairs at distance 2) and whole blocks of 10-20 leaves (e.g. PG 98 pp. 76-85 = 66-75, pp. 308-325 = 288-305; PG 100 pp. 50-59 = 40-49). The OCR's page comparison found only some of them. The others were found by comparing small page images (correlation of 60x90 thumbnails over the previous 30 pages), the first Greek lines and the running-head numbers, and are dropped in `SCAN_FIXES[...]["drop"]` (97: 122, 98: 62, 99: 2, 100: 45 pages). After that one column offset fits the running heads through each volume; anchors every ~120 pages.
- PG 99: about 4 columns (c. 1325-1328) are missing in the scan before p. 665 (anchor 665: 1329). The Parva catechesis (cols. 506-687) is printed in Latin only; its pages, where the layout model took Latin for Greek, are left out of the works.
- Pieces printed in Latin only are not works here (e.g. Vita Germani, Epistola ad Armenios and Vita Tarasii in PG 98; Theophanes' Oratio de exsilio Nicephori in PG 100).

## Works tables of PG 101-104 (pg_works.py 1.63, 2026-12-05)
- Same method as PG 97-100 (DCO column tables, repeated leaves found by page images and text, anchors from the running heads). Repeated leaves dropped: 101: 15, 102: 32, 103: 59, 104: 80.
- In these scans a repeated leaf sometimes stands where a leaf is missing, so after dropping it the columns jump. Columns missing in the scan: PG 102 cols. 147-148 and 155-156, about 2 columns before p. 335 and about 4 before p. 395; PG 103 about 2 columns before p. 161 (pp. 486-487 carry no column numbers); PG 104 cols. 123-126 and 187-190 (Bibliotheca, codd. 250-251), about 4 columns before p. 140 and 2 before p. 203. A second scan of these volumes would be needed to fill them.
- The Amphilochia (PG 101) and the Bibliotheca (PG 103-104) are split into several files by groups of quaestiones / codices.
- PG 103: p. 486 (Greek, cod. 223) and p. 498 both come out as cols. 879-880; the column numbers around pp. 486-498 may be off by one page.
- PG 104: anchor 9: 9 added (pg_works.py 1.64); before it pp. 9-11 were numbered from the front matter.

## PG 1-7 (pg_works.py 1.66, 2026-12-07)
- Scans: PG 1 PatrologiaGraeca (main; the Google series has no PG 1) with a Google/Harvard copy of S. Clementis I opera omnia (1857) as second scan; PG 2-6 Google copies (main) with PatrologiaGraeca as second scan, merged word by word; PG 7 Google copy of the whole volume only (PatrologiaGraeca has it only in two parts).
- Works named and limited by the DCO column tables of PG 1-6 (`E:\PG_OCR\data\dco\`; in these pages a work's title stands before its column number). No DCO table for PG 7: the five books of Adversus haereses limited from the running heads and Massuet's prefaces. Where DCO starts a work earlier than our file (e.g. Barnabas 727 / 735, Hermas 892 / 899), DCO counts Latin monita or Latin-only parts before the Greek.
- Repeated leaves dropped: PG 1 69 (PatrologiaGraeca scan, blocks as in PG 97-104), PG 2 22, PG 4 2, PG 7 4.
- Columns missing: PG 2 cols. 779-782 (end of Barnabas) filled from leaves 415-416 of the second scan; PG 2 cols. 1151-1154 (end of the Testaments) missing in both scans; PG 4 cols. 539-542 (Latin notes) missing.
- Not taken as works: Latin prefaces, dissertations and indexes; the Syriac Epistulae ad virgines and Rufinus' Latin Recognitiones (PG 1). PG 7 has little Greek (about 7,700 lines): Adversus haereses survives mainly in the old Latin version.
- Column tables of PG 2, 4, 5 each number one column twice in the front matter (cols. 21 / 25, Latin prefaces before the first work); no work is affected.

## PG 111-120: scans (pg_works.py 1.69, 2026-12-14)
- Google copies checked by the TOMUS line of their `_djvu.txt` (Google `volume` metadata is unreliable; Series latina copies with the same numbers excluded).
- Main scans: 111 PatrologiaGraeca Vol. 111; 112 patrologiaecurs82migngoog; 113 PatrologiaGraeca Vol. 113; 114 patrologiaecurs125migngoog; 115 patrologiaecurs49migngoog; 116 patrologicursus06migngoog; 117 microfilm copy `bim_..._1864_117` (PatrologiaGraeca has no Vol. 117; no Google copy found); 118 patrologiaecurs14migngoog; 119 patrologiaecurs50hopfgoog; 120 patrologicursus17migngoog.
- Second scans: PatrologiaGraeca for 112, 114-116, 118-120; microfilm copies `bim_..._1863_111` and `bim_..._1864_113` for 111 and 113 (as for PG 11, 13, 14, 17); none for 117.
- Spare Google copies: 112 patrologicursus61migngoog, 114 patrologicursus00migngoog, 115 patrologicursus09migngoog, 118 patrologicursus21migngoog, 119 patrologicursus33migngoog and patrologiaecurs106migngoog.
- Works tables provisional (one file per volume) until the split from the DCO column tables (`docs/dco/`).

## PG 111-120: works split (pg_works.py 1.70, 2026-12-18)
- OCR of all ten volumes finished 2026-12-18 (batch_111_120.sh, no failures). Mean line confidence 0.946 (PG 117, microfilm) to 0.981. The microfilm second scans of PG 111 and 113 could not be matched (their IA OCR has no Greek), so these two volumes rest on the main scan alone.
- Repeated leaves not caught by the page check were found by comparing the OCR text of each page with the 40 pages before it (word-trigram overlap > 0.4): PG 113 three blocks (pp. 248-255, 418-427, 496-505), PG 115 pp. 249-261, 329-332, 369-370, PG 119 three blocks (pp. 515-522, 543-550, 595-604), PG 112, 114, 118, 120 smaller ones. The later copy is dropped (SCAN_FIXES "drop", "in_order").
- Column anchors (SCAN_FIXES "cols"): first page of each stretch where the IA running heads (local searchtext heads and IA `_page_numbers.json`) agree on the column offset. The `leafNum` of `_page_numbers.json` is the PDF page minus one for patrologiaecurs125migngoog (PG 114) and patrologiaecurs50hopfgoog (PG 119), equal to the PDF page for the others. Before this, the fitted columns were off by up to 35 columns in the first half of PG 114, 116, 118 and 120.
- PG 113 (PatrologiaGraeca scan) has few readable IA heads: anchors pp. 52 (col. 99), 435 (813), 486 (915), 554 (1011) only; its work limits are provisional and are checked against the Greek titles after the run.
- Works from the DCO column tables; Latin prefaces, notices, Latin-only works (Eutychius' Annales, Moses Bar-Cepha, Valesius' notes, the Suidas indices, Bye's commentary on Demetrius) and indices not taken. Symeon Metaphrastes' Vitae (PG 114-116) are split one per DCO entry and named by month and day (the DCO tables give no saints' names).

## PG 121-130: scans (pg_works.py 1.71, 2026-12-14)
- A Google copy for every volume, checked by the TOMUS line and author on the title page of its `_djvu.txt` (several are Garnier reprints of the 1880s-90s, same columns): 121 patrologiaecurs15migngoog, 122 patrologiaecurs55migngoog, 123 patrologiaecurs13hopfgoog, 124 patrologiaecurs49hopfgoog, 125 patrologiaecurs120migngoog, 126 patrologiaecurs56hopfgoog, 127 patrologiaecurs146migngoog, 128 patrologiaecurs261unkngoog, 129 patrologiaecurs31migngoog, 130 patrologicursus113migngoog.
- Second scans: PatrologiaGraeca Vol. 121-126, 128-130; PG 127 (not in PatrologiaGraeca) the microfilm copy `bim_..._1864_127`.
- Series latina copies with the same numbers (e.g. patrologiaecurs04unkngoog, 193unkngoog, 188unkngoog, 29goog, 06migngoog, 162unkngoog, 03unkngoog) are not used.
- Works tables provisional (one file per volume).

## PG 121-130: works split (pg_works.py 1.73, 2026-12-22)
- OCR checked 2026-12-22: mean line confidence 0.944 (PG 129) to 0.981. PG 127 rests on the main scan alone (microfilm second scan unmatched).
- Repeated leaves: besides the second copies the page check drops itself, the page-text comparison found PG 121 pp. 40, 42, 613-615, PG 124 pp. 21, 25-26, PG 126 pp. 612-620, PG 127 pp. 558-567, PG 128 pp. 404-413, 634-643, PG 130 pp. 129-138, 417-426; PG 129 pp. 401-410 repeat pp. 391-400 and pp. 433-434 repeat pp. 431-432 (checked on the text). All go to SCAN_FIXES "drop".
- Column anchors from the IA running heads and `_page_numbers.json` (leafNum = PDF page - 1 for PG 124, 126, 127, 130; = PDF page for the others; PG 128 has no `_page_numbers.json`). In a stretch between two agreeing runs of heads, single heads that fit between the two offsets are used too (PG 122 pp. 266-311). PG 129: two anchors set from the text (p. 413 = col. 765, start of the Mark commentary; p. 458 = col. 853, start of Luke).
- Pages missing in the Google copies (column offset jumps): PG 122 about 11 leaves between pp. 255 and 728 (Allatius' diatriba and Psellus); PG 129 about 15 leaves (one near p. 560, about 14 between pp. 589 and 675, in the John commentary). The PatrologiaGraeca second scan did not fill these.
- Works from the DCO column tables (95 works). Cedrenus (PG 121-122) and the long commentaries (Theophylact, Euthymius' Psalter and Panoplia) are one work per book of Scripture or per treatise; Psellus (PG 122) one work per DCO entry, small neighbouring pieces joined. Left out: Latin prefaces and notices (de Rubeis, Montanus, Finetti, Bongiovanni, Allatius' diatriba, the notes of Bosquet and Sieben, Fabrot's glossary), indices.
- 1.75: anchors added at the first page of the first work (before the first running-head anchor the column count started from 0) and in PG 122 pp. 441-446 (garbled heads); works_121_130.sh run again for these volumes.
- 1.76: seven text pages had been dropped together with their repeat (123 p572; 124 p17-18; 128 p395, 403, 623; 130 p121: the page and its later copy were both in the drop list); now only the later copy is dropped. Every work's first page is also an anchor now. All ten volumes run again.
- Work starts were checked on the first lines of the start pages; most are right to the page, some start one page late or early where a work begins low on a page (these carry "cut").

## PG 111-120: upload (2026-12-18)
- works_111_120.sh run and checked on 2026-12-18. Work columns now agree with the DCO tables to within a column or two (PG 113 Theodosius, De expugnatione Cretae, starts at col. 1009 against 993 in the DCO table: few running heads there).
- Works with fewer than 20 Greek lines are left out of `works/` and `works.tsv` (their text stays in `PGxxx_text.txt`): PG 111 Theodorus Daphnopates, PG 113 Vita S. Niconis, PG 115 vita_apr_01 and vita_aug_17_b, PG 116 vita_dec_21, PG 117 Excerpta ex historiis Arabum, PG 120 Nicetas, Contra Latinos and John the Deacon, De oeconomia (Latin only or Greek lost in the scan).
- READMEs: 99 volumes, 1989 works.

## PG 131-140: scans (pg_works.py 1.72, 2026-12-22)
- Candidates from IA advancedsearch `title:(patrologiae) AND volume:N`, checked by the TOMUS line and author on the first pages of the `_djvu.txt` (the `...mign` items and several Google copies with the same numbers are Series latina).
- Main scans: 131 PatrologiaGraeca Vol. 131 (no Google copy of the Greek series found); 132 patrologiaecurs97migngoog (Theophanes Cerameus); 133 patrologiaecurs22hopfgoog; 134 patrologiaecurs100migngoog; 135 patrologiaecurs26migngoog; 136 patrologicursus76migngoog; 137 patrologiaecurs01hopfgoog; 138 patrologiaecurs114migngoog; 139 patrologiaecurs63migngoog; 140 patrologiaecurs90migngoog.
- Second scans: PatrologiaGraeca Vol. 133-135, 137-140; PatrologiaGraeca lacks 132 and 136: 132 the microfilm copy `bim_..._1864_132`, 136 the Google copy patrologiaecurs26hopfgoog; 131 the microfilm copy `bim_..._1864_131`. The microfilm copies are expected not to match (no Greek in their IA OCR), as for PG 111, 113, 127.
- Works tables provisional (one file per volume).

## PG 131-140: works split (pg_works.py 1.77, 2026-12-26)
- OCR checked 2026-12-26: mean line confidence 0.953 (PG 133) to 0.980; PG 140 0.953.
- Repeated leaves by page-text comparison (as for 121-130), now also a "lag fill": a page next to a dropped page with the same distance is dropped too when it still overlaps its partner (weak OCR on one copy; PG 132 pp. 315, 318-320 repeat pp. 305-310). Every dropped page was checked to have a kept partner (overlap 0.22-0.9 against about 0.01 for unrelated pages). Large repeats: PG 137 pp. 571-600, PG 139 pp. 184-193, 218-227, 252-270 (two further copies of pp. 242-251), PG 140 pp. 590-619 and 660-679 (the Acropolita Annales are bound twice in parts).
- Column anchors from the IA running heads and `_page_numbers.json` (leafNum = PDF page - 1 for PG 133 and 137; PG 131 has only the heads of its own IA text, PG 135 no `_page_numbers.json`). An anchor at every work's first page. PG 136 p. 407 = col. 765 set from the text (title of Antonius Melissa, Sermo I).
- Pages missing in the scans (offset jumps): a few leaves in PG 132, 135, 137; PG 139 about 15 leaves in Nicetas Choniates, PG 140 several (Acropolita, Addenda).
- Works from the DCO column tables (93 works). Long histories are one work each (Alexias, Cinnamus, Zonaras I-XV and XVI-XVIII, Nicetas Choniates, Acropolita); Balsamon (137) one work per council; Eustathius (135-136) one per DCO entry. Left out: Latin prefaces and notices, Du Cange's and Possinus' notes and glossaries, Andronicus Comnenus' Dialogus contra Judaeos and Pantaleo (Latin only in PG), the Latin part of Nicetas' Thesaurus (PG 139), indices.
- Work starts checked on the first lines of the start pages (PG 135 Laudatio funebris Manuelis moved to p. 505, PG 136 Melissa to p. 407). Where a work begins low on a page the page goes to the new work.

## PG 121-140: upload (2026-12-28)
- works_121_130.sh and works_131_140.sh run on 2026-12-28 (all volumes done). The columns of the work starts agree with the DCO tables except where NOTES gives another reading.
- 94 + 93 works. PG 127 Nicolaus III, Decreta synodalia, has no Greek lines and is not in `works/`. PG 127 Nicetas in Gregorium Nazianzenum is almost only Latin (97 Greek lines).
- The text pages that 1.73 had dropped by mistake (123 p. 572; 124 pp. 17-18; 128 pp. 395, 403, 623; 130 p. 121) are in the uploaded text.
- READMEs: 119 volumes, 2176 works.

## PG 15-16: Hexapla tables uploaded (2026-12-28)
- texts/PG015, PG016_1-PG016_3 made by pg_hexapla_publish.py from output/PG015, PG161-PG163 (hexapla/reviewed/, six_columns/): 26,325 cells, 10,464 changed in the review of 2-4 December, 461 left out of the tables.
- Column numbers were misread on 202 pages (2400 as 2100 or 9400, 301 as 1); they are set right by a path of page offsets, checked on 12 pages of the scan. The local files under output/ keep the misread numbers.
- Still open: 2,503 held items, the Hebrew column and the six-column arrangement of PG 16.

## PG 15: rows of the six columns put into their verses (pg_hexapla_place_fix.py, 2026-12-29)
- pg_hexapla_six_reviewed.py places a Hebrew row by the verse number read beside it and ignores the reference in the note of the check. Compared with the Westminster Leningrad Codex, 475 of about 2,230 rows stood under a wrong verse (15 read as 5, 13 as 15, 25 as 95; pages given to a wrong chapter, e.g. pp. 241-242 Exodus 32 for 29, pp. 525-526 Joshua 20 for Judges 1). 22 rows had no place at all.
- Moved: 475 Hebrew rows, 140 Greek cells beside them (only where the Septuagint of Swete, the Field link or the Hebrew agrees with the new verse); added: 22 rows. No word was lost. The list is texts/PG015/PG015_placement_corrections.tsv; pg_hexapla_publish.py applies it again after every new upload, so keep the file.
- Verse numbers are Montfaucon's: they differ from the Hebrew Bible in Gen 32, Exod 7-8, 21-22, Lev 5-6, Num 17, Deut 13, 23, 29, Josh 4-5, 1 Sam 21.
- pg_hexapla_publish.py emptied every row without a column number in the readable files (280 rows, e.g. Gen 2:25); set right.
- PG 16: use the same comparison before the six columns are arranged.

## PG 10, 18, 19, 23, 24 and 16.3: scans (pg_works.py 1.82, 2026-12-28)
- Main scans patrologiae_cursus_completus_gr_vol_010_1, _018, _019, _023, _024 (title pages seen: right volume, Greek series); second scans PatrologiaGraeca Vol. 010, 018, 019, 023, 024. PG 10 has a further copy, ..._010_2. The DCO title list has no PG 18: its works table must come from the Elenchus and the running heads.
- PG 16.3 (internal number 163): only the pages without Hexapla tables are read (Philosophumena, pp. 335-523, prefaces, index); second scan pt3patrologiaecur16mign (Toronto).
- Internal number 161 (PG 16.1) is also the real PG 161: data/pdf/PG161.pdf was the scan of PG 16.1 and batch_151_161.sh would have read it again as PG 161. It is now data/pdf/PG016_1.pdf, and pg_ocr.sh and trial_hexapla.sh use that name. In output/PG161 the folders hexapla/, hexapla_v12/ and trial/ belong to PG 16.1, everything else to PG 161.
- Works tables provisional (one file per volume).

## PG 34, 39-43, 65, 66, 105-110 and 149: upload (2026-12-28)
- works_34_110.sh run on 2026-12-28; the columns of every page agree with the planned ones and the text runs on across the added leaves that were read. 218 new works; READMEs: 143 volumes, 2508 works.
- Uploaded again with the leaves of the second scan in their works: PG 2, 116, 122, 129, 137, 140, 146, 147 (numbers of works unchanged; PG 116 has two leaves more). PG 116 vita_dec_21 and PG 147 Planudes, Syllogismi have fewer than 20 Greek lines and are not in `works/`.
- PG 105: Nicetas' Oratio XX, In laudem S. Gregorii Theologi (cols. 441-486), is printed in Latin only; what the run put there (p. 220, cols. 439-440) is the end of Oratio XIX. Corrected in the texts and in pg_works.py 1.81; 32 works.

## PG 34, 39-43, 65, 66, 105-110: works split (pg_works.py 1.80, 2026-12-28)
- Columns read from the running heads of the main scan and, separately, of the second scan (105 and 107 have none); where both exist they agree over nearly the whole volume. Pages were dropped as repeats on the evidence of the heads, not of the text alone: 34 p. 164 and 42 pp. 445-446, 449-451 looked like copies and are not.
- Repeated leaves: 42 (4), 43 (38), 65 (about 30), 107 (11), 108 (30), 109 (6), 110 (70); 34, 39, 40, 41, 66, 105 none. PG 106 is the worst scan so far: many pages photographed twice and out of order, about 85 leaves missing.
- Leaves missing in the main scan and read from the second scan: 65 (1), 106 (85), 108 (14), 109 (1). PG 65 pp. 19-20 carried the text of other leaves. PG 107 has no second scan with images: cols. 61-64, 331-334, 589-592, 653-656, 737-738, 759-760, 791-794, 907-910, 933-934, 1107-1110 stay missing.
- Not in the works (Latin only in PG): Macarius' Apophthegmata (34), Didymus De Spiritu Sancto (39), Orsiesius and most of Antonius and Isaias (40), Petavius' dissertations (42), Heinsius' notes (43), Atticus, Diadochus' Capita centum and Marcus Diaconus' Vita Porphyrii (65), Nicephorus' Vita Antonii Cauleae (106), Joseph's Laudatio Bartholomaei (105). Theodorus Mopsuestenus' fragments on the smaller epistles are one work.
- Differences from the DCO table, read on the pages: PG 106 Geometres De malo at col. 847 (DCO 817), De quatuor fluminibus at col. 1055 (DCO 1035). PG 39 pp. 228 and 391, PG 65 p. 435 and PG 66 p. 326 have Greek that the layout step did not find; they have no lines in either run.
- Error found in 1.70-1.79: with `in_order` the leaves added from the second scan stood at the end of the page order and so were in no work (PG 2, 116, 122, 129, 137, 140, 146, 147, 149). They now have their place in SCAN_FIXES `order`. PG 116 also gains leaves 624 and 628 (cols. 1195-1196, 1203-1204); the Miracula Demetrii begin on leaf 628, not on p. 603.
- Checked by running 1.80 on the finished OCR of all these volumes (placeholder text for the leaves still to be read): every page has the planned column; 206 works.

## PG 141-148 and 150: upload (2026-12-28)
- works_141_150.sh run on 2026-12-28. The columns of the work starts agree with the planned tables. 114 works; PG 147 Planudes, Syllogismi has only 14 Greek lines and is not in `works/`.
- PG 149 not uploaded yet: its two gaps (pp. 172/173 and 258/259) are filled from patrologiaecurs35hopfgoog, which has no `_jp2` archive, only `_tif.zip` and the PDF; the run stopped there, so the columns are still those of the provisional run. The script now reads these four leaves from the PDF (SOURCE=pdf2).
- READMEs: 128 volumes, 2290 works.

## PG 141-150: scans (pg_works.py 1.74, 2026-12-26)
- Candidates from IA advancedsearch, checked by the TOMUS line and authors in the `_djvu.txt`. The Greek series title page reads "... AD CONCILII FLORENTINI TEMPORA"; the `...mign` items, patrologiaecurs03goog, 214unkngoog, 232unkngoog, 123unkngoog and the 1853/1854 microfilm copies are Series latina.
- Main scans: 141 patrologiaecurs45hopfgoog; 142 microfilm _1865_142; 143 patrologiaecurs59migngoog; 144 microfilm _1865_144; 145 PatrologiaGraeca Vol. 145; 146 patrologiaecurs40hopfgoog; 147 patrologiaecurs04hopfgoog; 148 patrologiaecurs16hopfgoog; 149 patrologiaecurs77migngoog; 150 PatrologiaGraeca Vol. 150.
- Second scans: PatrologiaGraeca Vol. 143, 146, 147; 148 patrologicursus35migngoog; 149 patrologiaecurs35hopfgoog; 141, 145, 150 the 1865 microfilm copies (expected not to match); 142 and 144 none.
- PG 142 and 144 are the first volumes read from microfilm images alone besides PG 117.
- Works tables provisional (one file per volume).

## PG 141-150: works split (pg_works.py 1.79, 2026-12-28)
- OCR checked 2026-12-28: mean line confidence 0.938 for the microfilm volumes 142 and 144, 0.960 to 0.985 for the others.
- Repeated leaves by page-text comparison and by the running heads: where the column numbers go back, the pages were compared by eye on their heads. This gave repeats that the text comparison had missed: 141 pp. 607-612, 142 pp. 634-635, 143 pp. 591-592, 605-606, 663-664, 144 pp. 678-679 (a copy bound before its place), 148 pp. 309-310 and 671-674, 149 pp. 275-276 and 333, 150 pp. 157-160.
- Column anchors from the IA running heads and `_page_numbers.json` (leafNum = PDF page - 1 for PG 141, 147, 148). PG 142, 144, 145, 148 and 150 have heads that the IA text spreads over one line or misreads; there a number is used only when it agrees with at least three neighbouring pages. An anchor at every work's first page and wherever the columns jump.
- Pages missing in the scans (column jumps): 141 cols. 127-130, 165-168, 1263-1266; 145 cols. 1057-1058, 1139-1142; 146 cols. 323-326; 147 cols. 1159-1162; 148 cols. 721-724; 149 about cols. 47-50, 131-134, 339-342, 515-518.
- Works from the DCO column tables (128 works). Long histories are one work each and per volume (Pachymeres, Nicephorus Callistus, Gregoras). Left out: Latin prefaces and notices, de Rubeis' notes on Georgius Cyprius (142), Possinus' observations (143, 144), Bandurius' notes (147), the Latin-only pieces (Veccus' letter to pope John, Theoleptus' Canticum, Palamas' declamations cols. 961-988), indices.
- Differences from the DCO table, read on the pages: PG 147 the sermon on Mary Magdalene begins at col. 539 (DCO 559); PG 149 cols. 729-878 are Caryophyllus' Refutatio Nili with the text of Nilus; PG 149 cols. 883-986 Meliteniota's Sermones; PG 150 cols. 1347-1372 are Palamas' Prosopopoeiae (not a separate entry in DCO); PG 143 Ephraemius begins at col. 19.

## PG 151-161: downloads before the OCR (pg_fetch.py 1.0, 2026-12-30)
- On 2026-12-30 the network of the run machine failed at 15:07: PG 156 v5 stopped at p. 363 of 540 (merge skipped, but batch.done was written), PG 157-161 had no PDF.
- batch_151_161.sh now downloads everything first (pg_fetch.py: main PDF, its IA OCR in data/ia/, OCR, file list and all page images of the second scan in data/alt/) and starts the OCR only when it is complete; the OCR needs no network. A lost connection is waited for; size and MD5 of the PDFs and the JPEG ends are checked. FETCH_ONLY=1 stops after the downloads.
- A volume whose second scan was matched but not merged (work/PGxxx/v5/altmap.json without output/PGxxx/best/merge_report.tsv) is no longer marked as done; an old mark is renamed batch.done.incomplete.
- pg_ocr_volume.py 3.8.2: leaves listed in data/alt/PGxxx/leaves_missing.json are skipped.
- The second scan of PG 159 (patrologicursus44migngoog) has no jp2 archive on archive.org, only a PDF (731 pages, as many as its OCR). pg_fetch.py 1.1 takes the PDF (data/alt/PG159/second_scan.pdf), pg_ocr_volume.py 3.8.3 draws the leaves from it.
- First run of the downloads 2026-12-30 19:56-22:47: PG 156, 157, 158, 160, 161 complete.
- pg_fetch.py works for other volumes too: python3 pg_fetch.py 10 18 19 23 24 163.

## PG 151-161: scans (pg_works.py 1.78, 2026-12-28)
- Candidates from IA advancedsearch, checked by the TOMUS line and authors in the `_djvu.txt` ("AD CONCILII FLORENTINI TEMPORA"; from PG 105 on the title page reads "Series graeca posterior"). patrologiaecurs251unkngoog, 175unkngoog, 137migngoog, 237unkngoog, the `...mign` items and the 1853-1855 microfilm copies are Series latina.
- Main scans: 151 PatrologiaGraeca Vol. 151; 152 microfilm _1866_152; 153 patrologiaecurs36hopfgoog; 154 microfilm _1866_154; 155 PatrologiaGraeca Vol. 155; 156 patrologiaecurs95migngoog; 157 patrologicursus98migngoog; 158 microfilm _1866_158; 159 patrologiaecurs86migngoog; 160 patrologiaecurs121migngoog; 161 microfilm _1866_161.
- Second scans: PatrologiaGraeca Vol. 156, 157, 160; 153 patrologiaecurs269unkngoog (Cantacuzenus; its TOMUS line is unreadable); 159 patrologicursus44migngoog; 151 _1865_151 and 155 _1866_155 microfilm (expected not to match); 152, 154, 158, 161 none.
- Works tables provisional (one file per volume).

## Column numbers checked against the page heads (pg_works.py 1.83, 2027-01-01)
- Found while choosing sample pages: in 18 volumes the sample's column number differed from the printed one. Cause: `fit_columns_ordered` started with a wrong offset or missed a re-synchronisation (repeated leaf = -4, missing leaf = +4 columns per leaf).
- The heads of the pages were read again from the page images (digits only, both corners) and fitted with changes allowed only between leaves; doubtful places were read by eye. Result: `scripts/pg_colmap.tsv` (volume, PDF page, left column, copy of page). `pg_works.py` 1.83 uses it after its own count, leaves the copies out and sorts the pages by column (not where the print uses numbers twice: PG 25 cols. 449-456).
- 13,164 pages in 80 volumes corrected; 322 repeated pages left out (PG 92 133, 88 46, 85 34, 86.1 18, 140 17, 82 12, 83 12). Of two copies the one with more well-read text is kept.
- Files changed: works/*.md (marks, `(PG v, N)` in the headings, order), works.tsv, columns/*, coverage.txt (last section), text.txt of the volumes with repeated pages. Image names keep the old number.
- PG 47-63: Greek and Latin on facing pages have the same numbers, left column = PDF page + c. PG 60 was +2 up to p. 388 and from p. 606, PG 63 wrong by -6 to +4 over most of the volume, PG 50 -2 from p. 225, PG 56 +2 before p. 98 and +22 on pp. 285-293.
- PG 106 pp. 109-144 really alternates between two sequences (leaves bound in the wrong order); checked by eye, right as it was. PG 108 unchanged.
- PG 122: seven columns of leaves from the second scan were missing in columns.md (not in the .tsv/.jsonl); added.
- PG 119: pages of Jacobi 233-262, I Petri 262-296.
- PG 140, Constitutio Cypria (put right 2027-01-02): p. 871 had been left out as a copy of p. 862, but it is cols. 1547-1548, bound after the repeated leaf pp. 869-870 and found nowhere else; it stands again between p. 861 and p. 862. Pp. 862-865 are cols. 1549-1556 (had been 1547-1554). Read from the page heads.
- (Settled in 1.85, see the last section.) Works whose limits were set with the old column numbers begin some columns too early or too late, e.g. PG 68 book IX (col. 587), PG 69 Leviticus 539, Numeri 589, Deuteronomium 643, Psalmi 717, PG 79 Epistulae II 203, III 365, IV 545, PG 93 Hesychius 1339, 1391, 1467, 1479, Leontius 1613, 1669. To be settled with the DCO table on the corrected columns (the DCO table itself is 3-4 columns low in PG 45 and in PG 113 De legationibus).

## PG 10, 16.3 (prose), 18, 19, 23, 24 and 151-161: columns, works split and upload (pg_works.py 1.84, 2027-01-02)
- Upload of the last 17 volumes; 343 new works; READMEs: 159 volumes and the prose of PG 16.3, 2,851 works. Mean line confidence 0.953-0.984; microfilm copies 158 (0.916) and 161 (0.925).
- Columns: the heads of all pages were read from the page images and the first count compared with them; 5,938 pages in the 17 volumes corrected, 180 repeated pages left out (157 60, 160 33, 23 20, 151 16, 10 14, 16.3 12, 156 10, 155 8, 24 7). Result in `scripts/pg_colmap.tsv`; the order of the pages follows the columns.
- Leaves of the second scan: 143 leaves with Greek text that the main scans lack were read and put in their place (157 93, 156 24, 159 12, 160 8, 10 4, 16.3 2). On 58 pages the second-scan run had read another leaf (the text of another column stood on the page or was mixed into it); they were read again from the right leaf, and 13 pages without a right leaf keep the main scan only. List: `docs/column_check/second_scan_leaves.tsv`. These pages were read outside the run machine with the same scripts and the same model (pg_ocr_volume.py 3.8.3, best_0.9885).
- Check: for every page the text of the second scan was compared with the text of all main-scan pages nearby, and at every change of the count the last line of a page with the first line of the next one. This found two pages without a printed number that had been placed wrongly (156 p. 369 = col. 759, leaf 398 = col. 761; 159 pp. 281-283).
- Not in the scans: 151 cols. 347-348, 381-382, 385-386, 389-390, 441-444, 471-474, 477-478, 485-486, 493-494, 549-550, 557-558, 573-574, 1327-1330; 154 cols. 163-166; 158 cols. 139-142; 16.3 cols. 3057-3058 (missing in both scans). Homilies 38 and 39 of Palamas and the encomium by Philotheus therefore begin after their printed beginning. A few leaves without Greek were not added (157 index, 159 Leunclavius, 156 cols. 633-634).
- Works table from the Elenchus and the heads of the pages, compared with a list of contents of the whole Patrologia. New in 1.84: `"start"` gives the opening words of a work that begins in mid-page where the layout shows no title; coverage.txt lists the repeated pages and the columns without a page.
- Not in the works: Latin prefaces, notices, notes and indices, also where they quote much Greek (18 cols. 795-1064 Allatius on the Hexaemeron; 157 cols. 123-428 Gretser and Goar on Codinus; 155 cols. 11-24 and the Greek index of Symeon, cols. 977 ff.; 23 Montfaucon's preliminaries). They are in `PGxxx_text.txt` and `columns/` with the lines that were recognised as Greek.
- PG 18 pp. 300-311 (cols. 585-608, Alexander, De anima et corpore) are Syriac and are left out. PG 161 pp. 66-72 (Apostolius on Bessarion) have Roman column numbers, CXXVII-CXL.
- PG 19: what stood under Hipparchus up to col. 1138 is from col. 1135 on the anonymous introduction to Aratus. PG 152: cols. 227-282 of Calecas' Adversus errores Graecorum are printed in Greek (a work of its own here). PG 156: the letter to Andreas Asanes on dreams stands in the notes, cols. 87-92; the Canon deprecatorius (cols. 107-110) is Latin only. PG 10: the Greek parts of the Acta Archelai are cols. 1433-1450 and 1525-1528.
- Known gaps: where a work begins in the last lines of a page under a large title, the layout step often missed these two or three lines (160 cols. 743 and 811, 154 col. 837, 10 col. 829).
- The run machine still has the earlier state of these volumes in `output/` and `work/`.

## Limits of the works set again (pg_works.py 1.85, 2027-01-02)
- All limits between neighbouring works were compared with the page text: the same lines in two works, lines in no work, the last words of a work and the first words of the next. 316 works in 65 volumes changed (`docs/column_check/work_limits.tsv`); the text of the lines is unchanged.
- Causes: limits taken from the old column numbers; `"cut"` without a gap in the layout kept the whole page in both works (about 140 pages); in PG 28 the page ranges did not overlap, so on 19 pages the lines on one side of a title were in no work.
- In the table a work that begins at the top of a page has no `"cut"`; one that begins in mid-page has `"cut"` and `"start"` (its first line as the OCR has it). PG 28 de_virginitate had the pages [13, 79] in the table; now [133, 148].
- The files were made from `PGxxx_text.txt` and the old files, not by a new run of `pg_works.py`; headings and column marks of the unchanged parts are as they were. A new run should give the same limits, but it was not made.
- PG 50 pp. 226-421 and PG 63 pp. 27-245: the marks `[col. N]` were one too high (on single pages one too low, or both columns out of step) because the corrections of 1.83 had been added to marks that did not stand on the left column of the old count; 204 pages put right, all pages of PG 47-63 checked (left column odd, right column + 1, equal to `pg_colmap.tsv`).
- `works.tsv`: the number of units was counted again in 11 volumes (82, 83, 85, 86.1, 88, 91, 92, 97, 122, 146).
- PG 93 pp. 816-826 are copies of pp. 796-810 (second scan) and are left out. PG 113: the beginning of Malchus (col. 755) was not recognised by the layout step; the work begins with col. 757. PG 50: col. 527 (beginning of In S. Babylam) is missing in the text.
- Open: 293 works in 81 volumes still begin in the middle of a sentence, a few lines too early or too late (`docs/column_check/work_limits_open.tsv`). Cause: the title stands inside one column and the page was cut at one height across both.

## General index added (2027-01-02)
- `docs/index/PG_Indices_ed3_2027.pdf`: Patrologiæ Græcæ Indices, 3rd edition (Latin – Chinese), added unchanged as supplied by the owner; described in `docs/index/README.md`. Its entries were not compared with `texts/PGxxx/works.tsv`.
- `*.pdf` is in `.gitignore`: a new edition has to be added with `git add -f`.
