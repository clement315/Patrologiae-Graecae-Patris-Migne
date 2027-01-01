# Check of the Migne column numbers (1 January 2027)

The column numbers `[col. N]` of the texts had been counted from page to page and set right where a
running head could be read. Where the scans repeat or lack leaves, the count drifted in some volumes.
For this check the numbers printed at the head of the pages were read from the page images again and the
whole count was fitted to them.

| | |
|---|---|
| Volumes with corrected numbers | 80 |
| Pages corrected | 13,159 |
| Repeated pages found and left out | 323 (most in PG 92, 88, 85, 86.1, 140) |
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
- In several volumes the limits of the works in `works.tsv` had been set with the old numbers. The
  text there is complete and its columns are right, but a work can begin some columns before or after the
  file limit (for example PG 69 Leviticus at col. 539, PG 79 Nilus' Epistulae III at col. 365, PG 93 Hesychius).
- Still open: single pages in front matter and indices without a legible head.

# 栏号核对（2027 年 1 月 1 日）

依各页页眉所印栏号重新核对全部栏号：80 卷共改正 13,159 页，另删去扫描中重复的 323 页，次序错乱处依印本复原。
逐段新旧对照见 `corrected_pages.tsv`；`scripts/pg_colmap.tsv` 为页码与栏号对照，重跑 `pg_works.py` 1.83 可得相同结果。
栏图文件名只是编号，可能仍含旧栏号。
