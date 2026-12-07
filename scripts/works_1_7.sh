#!/usr/bin/env bash
# =====================================================================
#  PG OCR - PG 1-7: split into works (works tables of pg_works.py 1.66) and
#  rebuild the column concordance                              (works_1_7.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/works_1_7.sh
#    VOLS="7" bash /mnt/e/PG_OCR/scripts/works_1_7.sh      only some volumes
#
#  For each volume: works (output/PGxxx/works/, one folder per work, coverage.txt), then
#  columns with new scan slices (the column numbers change, so img/ is made again).
#  All seven volumes get corrected Migne column numbers (repeated leaves of the scans dropped,
#  anchors read from the running heads), so their columns files change too.
# =====================================================================
set -uo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
S="$ROOT/scripts"
VOLS="${VOLS:-1 2 3 4 5 6 7}"
LOG="$ROOT/work/works_1_7_$(date +%Y%m%d_%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1
failed=()
for v in $VOLS; do
    tag=$(printf 'PG%03d' "$v")
    printf '\n\033[1;36m===== %s  works + columns  (%s) =====\033[0m\n' "$tag" "$(date '+%H:%M')"
    bash "$S/pg_ocr.sh" "$v" works || { failed+=("$v"); echo "ERROR in $tag (works)"; continue; }
    # leaves of the second scan that fill gaps of the main scan (PG 2: pp. 415-416 of the second scan)
    leaves=$(grep -oE "leaf:[0-9][0-9,]*" "$ROOT/output/$tag/works/coverage.txt" 2>/dev/null | head -1)
    if [ -n "$leaves" ]; then
        echo "$tag: adding second-scan $leaves"
        SOURCE=alt RUN=v5 NOTIFY=0 bash "$S/pg_ocr.sh" "$v" "$leaves" \
          && bash "$S/pg_ocr.sh" "$v" merge v4,v5 \
          && bash "$S/pg_ocr.sh" "$v" works \
          || { failed+=("$v"); echo "ERROR in $tag (gap leaves)"; continue; }
    fi
    bash "$S/pg_ocr.sh" "$v" columns || { failed+=("$v"); echo "ERROR in $tag (columns)"; continue; }
    cut -f1,3,4,6 "$ROOT/output/$tag/works/works.tsv"
done
printf '\n===== finished (%s) =====\n' "$(date '+%H:%M')"
[ ${#failed[@]} -eq 0 ] && echo "all volumes done" || echo "failed: ${failed[*]}"
echo "log: $LOG"
