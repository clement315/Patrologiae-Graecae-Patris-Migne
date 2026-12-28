#!/usr/bin/env bash
# =====================================================================
#  PG OCR - PG 151-161                                  (batch_151_161.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/batch_151_161.sh
#    VOLS="159 160 161" bash /mnt/e/PG_OCR/scripts/batch_151_161.sh     only some volumes
#
#  For each volume: full run (check, pdf, v4, v5, merge, report), works, columns;
#  then, if the page check (works/coverage.txt) names leaves of the second
#  scan that fill gaps of the main scan, they are recognised, merged and
#  the works are built again.
#
#  Scans (archive.org): main scan a Google copy of the Greek series where one was found (title page
#  TOMUS line and authors checked), second scan PatrologiaGraeca Vol. 1NN.  Exceptions:
#    PG 151, 155  main PatrologiaGraeca Vol. 151 / 155 (no Google copy found); second scan the microfilm copy _1865_151 / _1866_155
#    PG 152, 154, 158, 161  main the microfilm copy bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_NNN
#             (no Google copy of the Greek series, not in PatrologiaGraeca); no second scan
#    PG 153   main patrologiaecurs36hopfgoog, second patrologiaecurs269unkngoog (not in PatrologiaGraeca)
#    PG 159   main patrologiaecurs86migngoog, second patrologicursus44migngoog (not in PatrologiaGraeca)
#    PG 156 patrologiaecurs95migngoog   157 patrologicursus98migngoog   160 patrologiaecurs121migngoog
#  The 1853/1854 microfilm copies with the same numbers, patrologiaecurs251unkngoog, 175unkngoog,
#  137migngoog, 237unkngoog and the ...mign items are Series latina (Innocent III).
#  The microfilm second scans usually cannot be matched (their IA OCR has no Greek); the volume then
#  rests on the main scan alone.  PG 152, 154, 158 and 161 are read from microfilm images: expect lower confidence.
#  Spare Google copy: 157 patrologiaecurs08hopfgoog.
#  The works tables are provisional (one file per volume, pg_works.py 1.78) until they are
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
VOLS="${VOLS:-151 152 153 154 155 156 157 158 159 160 161}"
LOG="$ROOT/work/batch_151_161_$(date +%Y%m%d_%H%M%S).log"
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
bash "$S/notify.sh" "PG OCR: batch 151-161" "failed: ${failed[*]:-none}" 2>/dev/null || true
