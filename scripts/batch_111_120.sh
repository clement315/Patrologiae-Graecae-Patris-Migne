#!/usr/bin/env bash
# =====================================================================
#  PG OCR - PG 111-120                                  (batch_111_120.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/batch_111_120.sh
#    VOLS="118 119 120" bash /mnt/e/PG_OCR/scripts/batch_111_120.sh     only some volumes
#
#  For each volume: full run (check, pdf, v4, v5, merge, report), works, columns;
#  then, if the page check (works/coverage.txt) names leaves of the second
#  scan that fill gaps of the main scan, they are recognised, merged and
#  the works are built again.
#
#  Scans (archive.org):
#    PG 111   main PatrologiaGraeca Vol. 111 (no Google copy found); second scan the microfilm copy
#             bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1863_111
#    PG 112   main patrologiaecurs82migngoog (Google); second scan PatrologiaGraeca Vol. 112
#    PG 113   main PatrologiaGraeca Vol. 113 (no Google copy found); second scan the microfilm copy
#             bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1864_113
#    PG 114   main patrologiaecurs125migngoog (Google); second scan PatrologiaGraeca Vol. 114
#    PG 115   main patrologiaecurs49migngoog (Google); second scan PatrologiaGraeca Vol. 115
#    PG 116   main patrologicursus06migngoog (Google); second scan PatrologiaGraeca Vol. 116
#    PG 117   main the microfilm copy bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1864_117
#             (PatrologiaGraeca has no Vol. 117, no Google copy found; IA OCR has no Greek), no second scan
#    PG 118   main patrologiaecurs14migngoog (Google); second scan PatrologiaGraeca Vol. 118
#    PG 119   main patrologiaecurs50hopfgoog (Google); second scan PatrologiaGraeca Vol. 119
#    PG 120   main patrologicursus17migngoog (Google); second scan PatrologiaGraeca Vol. 120
#  Other Google copies (spares): PG 112 patrologicursus61migngoog, 114 patrologicursus00migngoog,
#  115 patrologicursus09migngoog, 118 patrologicursus21migngoog, 119 patrologicursus33migngoog,
#  patrologiaecurs106migngoog.  PG 117's microfilm PDF is about 450 MB.
#  The works tables are provisional (one file per volume, pg_works.py 1.69) until they are
#  split from the running heads and the DCO column tables after the OCR, as for PG 1-7 and 97-104.
#  Columns (output/PGxxx/columns/): img/ holds one Greek scan slice per Migne column
#  (about 0.5-1 GB per volume, kept on this disk only).
#
#  Finished volumes leave work/PGxxx/batch.done and are skipped when the
#  script runs again; a volume that stopped is resumed (--from v5 when its
#  first run is complete).  One volume failing does not stop the others.
# =====================================================================
set -uo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
S="$ROOT/scripts"
VOLS="${VOLS:-111 112 113 114 115 116 117 118 119 120}"
LOG="$ROOT/work/batch_111_120_$(date +%Y%m%d_%H%M%S).log"
mkdir -p "$ROOT/work"
exec > >(tee -a "$LOG") 2>&1
failed=()

for v in $VOLS; do
    tag=$(printf 'PG%03d' "$v")
    mark="$ROOT/work/$tag/batch.done"
    if [ -f "$mark" ]; then echo "$tag already done ($(cat "$mark")) - skipped"; continue; fi
    printf '\n\033[1;36m===== %s  (%s) =====\033[0m\n' "$tag" "$(date '+%H:%M')"
    from=()
    [ -s "$ROOT/output/$tag/v4/summary.json" ] && from=(--from v5)
    if ! bash "$S/run_pg_volume.sh" "$v" --yes "${from[@]}"; then
        failed+=("$v"); echo "ERROR in $tag (OCR) - run this script again later, it resumes"; continue
    fi
    if ! bash "$S/pg_ocr.sh" "$v" works; then
        failed+=("$v"); echo "ERROR in $tag (works)"; continue
    fi
    # leaves of the second scan that fill gaps of the main scan
    leaves=$(grep -oE "leaf:[0-9][0-9,]*" "$ROOT/output/$tag/works/coverage.txt" 2>/dev/null | head -1)
    if [ -n "$leaves" ]; then
        echo "$tag: adding second-scan $leaves"
        SOURCE=alt RUN=v5 NOTIFY=0 bash "$S/pg_ocr.sh" "$v" "$leaves" \
          && bash "$S/pg_ocr.sh" "$v" merge v4,v5 \
          && bash "$S/pg_ocr.sh" "$v" works \
          || { failed+=("$v"); echo "ERROR in $tag (gap leaves)"; continue; }
    fi
    # column concordance: Greek scan slice, Greek text line by line, Migne's letters A-D
    if ! bash "$S/pg_ocr.sh" "$v" columns; then
        failed+=("$v"); echo "ERROR in $tag (columns)"; continue
    fi
    date '+%Y-%m-%d %H:%M' > "$mark"
done

echo
echo "finished $(date '+%Y-%m-%d %H:%M'); failed: ${failed[*]:-none}"
echo "log: $LOG"
bash "$S/notify.sh" "PG OCR: batch 111-120" "failed: ${failed[*]:-none}" 2>/dev/null || true
