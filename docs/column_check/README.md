# Check of the Migne column numbers (1 January 2027)

The column numbers `[col. N]` of the texts had been counted from page to page and set right where a
running head could be read. Where the scans repeat or lack leaves, the count drifted in some volumes.
For this check the numbers printed at the head of the pages were read from the page images again and the
whole count was fitted to them.

| | |
|---|---|
| Volumes with corrected numbers | 80 |
| Pages corrected | 13,164 |
| Repeated pages found and left out | 322 (most in PG 92, 88, 85, 86.1, 140) |
| Volumes in which passages were put back into the order of the print | 25 |

- `corrected_pages.tsv`: every stretch of pages with its old and new left column.
- `scripts/pg_colmap.tsv`: PDF page -> left column, and the page a repeated page is a copy of. `scripts/pg_works.py`
  1.83 reads this file, so a new run gives the same numbers.

## What was compared

- 284 sample pages (two of nearly every volume), whose printed numbers were read by eye: all agree.
- Words broken at the foot of a page go on at the head of the next page wherever pages changed their place.
- The text is unchanged except for the repeated pages that were left out.
- PG 82 was split again with `pg_works.py` 1.83: same column marks, ranges and line numbers in all 17 works.

## Things to know

- PG 107, pp. 9-39 (Basil's Exhortations) has Roman column numbers (XXI-LX), PG 87.2 ends with cols. 2792a-2792h and
  PG 36 has cols. 1255*-1256****; they are given as printed.
- The print itself is not always regular: in PG 25 there are no cols. 421-428, and cols. 449-456 come twice
  (pp. 522-525 and 526-529). PG 94, p. 777/778 and similar places follow the print.
- Canon 1 of the council of 879 (PG 137, cols. 1083-1086) now stands in its place before canon 2; the end of
  Oecumenius on James and the beginning of 1 Peter (PG 119, cols. 507-512) are in the right order again.
- The limits of the works that had been set with the old numbers were set again on 2 January 2027, see below.
- Still open: single pages in front matter and indices without a legible head.

## The last 17 volumes (2 January 2027)

PG 10, 16.3 (prose), 18, 19, 23, 24 and 151–161 were checked in the same way before their upload: 5,938 pages
corrected, 180 repeated pages left out (the numbers above do not include them).
`second_scan_leaves.tsv` lists the leaves of the second scans that were added where the main scan lacks a page, and
the pages on which the second-scan run had used a wrong leaf (`leaf_before`, `leaf_used`; empty = none).

`scripts/pg_works.py` 1.84 gives these volumes with the columns of `scripts/pg_colmap.tsv`.

## Limits of the works (2 January 2027)

Where a work began some columns before or after the limit of its file, and where a page stood in two works, the limit was
set again by the printed titles, the end of the work before it and the first words (`pg_works.py` 1.85).

| | |
|---|---|
| `work_limits.tsv` | 316 works in 65 volumes whose pages, columns or first lines changed, old and new |
| `work_limits_open.tsv` | 293 works in 81 volumes that still begin in the middle of a sentence |

- Moved by whole pages, for example: PG 6 Hermias 1169, PG 69 Glaphyra on Leviticus 539, Numbers 589, Deuteronomy 643,
  PG 79 Nilus' Epistulae II-IV, PG 93 Hesychius, PG 113 Constantine Porphyrogenitus, PG 132 De rebus Armeniae 1237.
- PG 28: on 19 pages the lines on one side of a title (mostly the last lines of the work before it) were in no work; they
  were put back from `PG028_text.txt`. The Sermo ad Antiochum ducem (cols. 589-598) is a work of its own.
- Lines that were in no work were also put back in PG 19, 31, 86.1, 93, 113, 114, 120, 135 and 147.
- PG 50 (pp. 226-421) and PG 63 (pp. 27-245): the marks `[col. N]` and the column ranges were one too high (on a few pages one
  too low); put right on 204 pages from `scripts/pg_colmap.tsv`, which had the right numbers.
- PG 61: the homilies on 1 Corinthians from the 35th on carried a number one too low; the files were renamed.
- Six files without a text of their own were removed: PG 93 Vita Joannis Eleemosynarii (repeated pages 816-826, now marked as
  copies in `scripts/pg_colmap.tsv`), PG 111 Vita Gregorii Nazianzeni, PG 114 3 January, PG 115 2 August, PG 120 Dialogus de
  Deo, PG 139 Joannes Citri. No Greek of theirs was found on the pages. 2,846 works remain.
- Left out on purpose: titles and prefaces of editors, and lines of Latin notes read as Greek (PG 37, 50, 87.3, 113, 156, 161).
- **Still open** (`work_limits_open.tsv`): where a title stands inside a column, the page had been cut at one height across
  both columns, so some lines of a work stand at the end of the work before it or the other way round. Nothing is lost; for
  the exact place see `PGxxx_text.txt`. Most are in PG 66, 105, 115, 116, 141 and 150.

# 栏号核对（2027 年 1 月 1 日）

依各页页眉所印栏号重新核对全部栏号：80 卷共改正 13,164 页，另删去扫描中重复的 322 页，次序错乱处依印本复原。
逐段新旧对照见 `corrected_pages.tsv`；`scripts/pg_colmap.tsv` 为页码与栏号对照，重跑 `pg_works.py` 1.83 可得相同结果。
栏图文件名只是编号，可能仍含旧栏号。

2027 年 1 月 2 日又核对最后 17 卷（PG 10、16.3 散文部分、18、19、23、24、151–161）：改正 5,938 页，删去重复 180 页；主扫描所缺而由第二套扫描补入、以及第二套扫描叶码更正的页，见 `second_scan_leaves.tsv`。

## 作品起讫（2027 年 1 月 2 日）

按旧栏号划分而起讫有误、或同一页同时见于前后两篇的作品，已依印本标题、前篇结尾与本篇首句重新划定（`pg_works.py` 1.85）：
65 卷 316 条，新旧对照见 `work_limits.tsv`。PG 28 有 19 页未归入任何作品的几行（多为前篇末尾）已补回；PG 61《哥林多前书讲道》第 35 篇以后篇号改正；
PG 50（扫描 226–421 页）与 PG 63（27–245 页）正文中的栏标多数高一栏，已改正；
六个没有自己正文的文件删去，现共 2,846 篇。另有 81 卷 293 篇仍从句中开始（标题在栏中间，切分时差几行，文字并未丢失），
列于 `work_limits_open.tsv`，尚待改正。
