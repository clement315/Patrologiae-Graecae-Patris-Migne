# Handoff: how to continue this project (written 2026-12-13)

Read this first, then `docs/NOTES.md` (chronological decisions) and the top of each script.
This file is for a Claude (or person) who writes and checks scripts **without access to the
run machine**. The owner (clement315) runs everything there and brings the results back.

## 1. The working loop

| Step | Where | What |
|---|---|---|
| 1 | here | Change scripts in `scripts/`, commit as clement315 (see §6), push to `main`. |
| 2 | run machine | `bash /mnt/e/PG_OCR/scripts/sync_scripts.sh` (pulls `main` into `~/pg-repo`, copies changed scripts to `E:\PG_OCR\scripts\`, old versions to `scripts/old/sync_<date>/`). |
| 3 | run machine | Run the batch / works / columns script you named, e.g. `bash /mnt/e/PG_OCR/scripts/batch_105_110.sh`. |
| 4 | run machine | `bash /mnt/e/PG_OCR/scripts/report_bundle.sh 105 106 …` (add `HEADS=1` for the IA running-head OCR, `NOTEXT=1` to leave the page texts out) → `E:\PG_OCR\work\report_<vols>_<date>.tar.gz`, sent to you. |
| 5 | here | Check the bundle (§5), fix scripts, or prepare the upload of `texts/PGxxx/` (§7). |

Always end your answer with the exact WSL command(s) to run. You cannot delete files on the
run machine; anything that must remove old output (e.g. `columns/`) is done by the scripts.
Only one side changes scripts at a time; pull before you edit.

## 2. Run machine

- Windows laptop, RTX 4050 (6 GB), WSL2 Ubuntu 24.04, env `~/kraken-env` (kraken 7, CUDA torch,
  ultralytics, PyMuPDF). Root `E:\PG_OCR` = `/mnt/e/PG_OCR`.
- `models/rec/run_20261025_233839/best_0.9885.safetensors` (recognition; test CER 0.96 % on the
  Calfa ground truth with our own seed-42 split, see NOTES), `models/REG-YOLOv12s.pt` (Calfa layout).
- `data/pdf/PGxxx.pdf` main scans, `data/alt/PGxxx/` second-scan leaves, `data/ia/<item>/` IA OCR
  (running heads), `data/dco/` DCO column tables (also in this repo: `docs/dco/`).
- `output/PGxxx/{v4,v5,best,works,columns}`, `work/PGxxx/` (logs, crops, `batch.done`).
- **The laptop sleeps or restarts at night.** Runs then stop mid-page with no error in the log.
  Running the same command again resumes (finished volumes are skipped via `work/PGxxx/batch.done`).

## 3. Pipeline per volume

1. `run_pg_volume.sh N --yes`: download PDF → v4 (main scan: layout, kraken) → v5 (second scan,
   leaf by leaf from IA) → `merge v4,v5` (word level) → `best/` + `run_report.txt`.
2. `pg_ocr.sh N works`: `pg_works.py` — page order, repeated leaves dropped, Migne columns from
   running heads + anchors, split into works → `works/` (`works.tsv`, `coverage.txt`, `pagecols.tsv`, one folder per work).
3. If `coverage.txt` names `leaf:…` of the second scan for gaps: `SOURCE=alt RUN=v5 pg_ocr.sh N leaf:…`, merge, works again (the batch scripts do this).
4. `pg_ocr.sh N columns`: `pg_columns.py` column concordance (`columns/`, deletes and rebuilds the folder).

Configuration lives in three places: `pg_ocr.sh` (`default_url`, `alt_item`), `pg_structure.py`
(`MAIN_ITEMS`), `pg_works.py` (`WORKS` tables, `SCAN_FIXES` with `drop` / `cols` anchors /
`in_order`). Bump `VERSION` in `pg_works.py` and keep the previous file in `scripts/old/`.

Scans: Google copies `patrologiae_cursus_completus_gr_vol_0NN` exist only up to PG 99; later
volumes: IA advancedsearch `title:(patrologiae) AND volume:N`, verify `TOMUS …` in the item's
`_djvu.txt`. Second scan: IA item `PatrologiaGraeca` ("Patrologia Graeca Vol. 0NN"; PG 41, 43,
44, 46–50 under two-digit names; no Vol. 107, 117, 127). For PG 111–120 the microfilm copies
`bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1863_111` / `_1864_112`…`_1864_130` (Greek series, 1863–64; the `_1852_` items are Series latina) are
PG too; their IA OCR has no Greek. archive.org is **not** reachable from cloud
shells; use a browser.

## 4. Status (2027-01-02)

| State | Volumes |
|---|---|
| Uploaded to `texts/` (159 volumes, 2,846 works) | 1–14, 17–161 (86, 87 in parts) and the prose of 16.3 |
| Hexapla tables uploaded, partly corrected (`scripts/pg_hexapla_publish.py`); open: 2,503 held review items and the Hebrew column of PG 16, six-column arrangement of PG 16 | 15, 16.1–16.3 |

All volumes of the series are read (PG 15 and 16.1–16.3: the Hexapla as tables). Column numbers of all volumes were checked against the page heads on
2027-01-01 and 2027-01-02 (`docs/column_check/`, `scripts/pg_colmap.tsv`, pg_works 1.83 and 1.84). The limits of the
works that were set with the old numbers were put right in pg_works 1.85 (`docs/column_check/work_limits.tsv`). Next step: the
293 works that still begin in the middle of a sentence (`docs/column_check/work_limits_open.tsv`; `docs/NOTES.md`, last section). The last 17 volumes (PG 10, 16.3, 18, 19, 23, 24, 151–161) were finished outside the run machine: its `output/`
still has the state before the leaves of `docs/column_check/second_scan_leaves.tsv` were added or put right.

Known problems to settle in the works split:
- PG 41: provisional columns ~+37 too high before p. 473 (IA head p. 473 = col. 907); Google heads read badly → anchors needed.
- PG 43: resync −13 at p. 702/703 (index); 30 repeated leaves already dropped.
- PG 34: resync −9 at p. 562/563 (index?).
- PG 105 (PatrologiaGraeca scan only): resync −30 at p. 534/535 — probably a repeated block not detected (find by thumbnails as for PG 97–104).
- PG 107 (one scan only): −35 at p. 341/342 (repeated block?), +8 at p. 506/507 (~4 leaves missing; other copy `patrologiaecurs21migngoog` is PDF only → `SOURCE=pdf2`).
- PG 108: +21 at p. 671/672 (Latin Anastasius without Greek heads, or missing leaves — check DCO).
- PG 106/108/110: many repeated/misordered leaves in the Google copies (88/29/69 dropped; spot checks confirmed).

## 5. Checking a result bundle

- `run_report.txt`: pages, lines, mean confidence, duplicates per run. Low-confidence pages are usually Latin indices read as Greek.
- `works/coverage.txt`: dropped leaves, gaps, column re-synchronisations (`+` missing pages, `−` extra pages). Every re-sync needs an explanation or an anchor.
- `works/pagecols.tsv` vs IA running heads (`ia_<item>/searchtext.txt.gz` + `pageindex.json.gz`, leaf n = PDF page n): find where the columns drift.
- DCO column table (`docs/dco/dco_titles.tsv`: volume, first column, title; **the title stands before its column number on the DCO page**): name works and set their limits; check each work's first page in the Greek text. DCO counts Latin monita/prolegomena, so a work's Greek may start a few columns later.

## 6. Commit rules

- Author and committer **clement315 `<246753311+clement315@users.noreply.github.com>`**, no
  co-author or tool trailers (owner's rule).
- Commit messages in the style of the history (`Add PG …: uncorrected OCR split into N works …; READMEs: X volumes, Y works`).

## 7. Upload layout (`texts/PGxxx/`)

`PGxxx_text.txt` (from `best/` or `v4/`, minus every `$0=… $8=<page>` segment whose page is listed
as dropped or left out in `coverage.txt`), `summary.json`, `coverage.txt`, `works.tsv`,
`works/<slug>.md`, `columns/PGxxx_columns.{md,tsv}` and `PGxxx_lines.jsonl` (no images).
README row: works; PDF pages = distinct pages left in the text (or pages processed − dropped for
one-scan volumes); lines = non-header lines of the uploaded text; mean line confidence from
`summary.json`. Update the volume/work totals (EN + DE) and the column-concordance volume list;
add a section to `docs/NOTES.md`.

## 8. Plan after the OCR (agreed 2026-12-13)

Goal: an open lemmatised + POS-tagged PG corpus (larger and better documented than Calfa's
~6 M tokens, LREC 2026, Zenodo 19915273), data paper in *Journal of Open Humanities Data*.

1. Evaluation: CER/WER of raw OCR on PG 9 (reviewed transcription) and on Calfa's **official** test split (our model was trained on their GT with our own split — check for leakage); 1–2 hand-corrected pages per volume.
2. OCR error detection/correction after OCR with GrεBerta (`bowphs/GreBerta`), separate script `pg_lm_check.py`; never overwrite the OCR output.
3. Gold standard for lemma/POS: ~5–10 k tokens (PG 9 + samples from PG 41, 65, 99, 108 …).
4. Compare taggers (GreTa/GrεBerta fine-tuned on UD, OdyCy, Stanza grc) on the gold standard; tag everything with the best.
5. Release CoNLL-U with volume/column/work per token on Hugging Face + Zenodo DOI; paper.
