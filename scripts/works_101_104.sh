#!/usr/bin/env bash
# =====================================================================
#  PG OCR - PG 101-104: split into works (works tables of pg_works.py 1.63) and
#  rebuild the column concordance                              (works_101_104.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/works_101_104.sh
#    VOLS="103" bash /mnt/e/PG_OCR/scripts/works_101_104.sh      only some volumes
#
#  For each volume: works (output/PGxxx/works/, one folder per work, coverage.txt), then
#  columns with new scan slices (the column numbers change, so img/ is made again).
#  All four volumes get corrected Migne column numbers (repeated leaves of the scans dropped,
#  anchors read from the running heads), so their columns files change too.
# =====================================================================
set -uo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
S="$ROOT/scripts"
VOLS="${VOLS:-101 102 103 104}"
LOG="$ROOT/work/works_101_104_$(date +%Y%m%d_%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1
failed=()
for v in $VOLS; do
    tag=$(printf 'PG%03d' "$v")
    printf '\n\033[1;36m===== %s  works + columns  (%s) =====\033[0m\n' "$tag" "$(date '+%H:%M')"
    bash "$S/pg_ocr.sh" "$v" works || { failed+=("$v"); echo "ERROR in $tag (works)"; continue; }
    bash "$S/pg_ocr.sh" "$v" columns || { failed+=("$v"); echo "ERROR in $tag (columns)"; continue; }
    cut -f1,3,4,6 "$ROOT/output/$tag/works/works.tsv"
done
printf '\n===== finished (%s) =====\n' "$(date '+%H:%M')"
[ ${#failed[@]} -eq 0 ] && echo "all volumes done" || echo "failed: ${failed[*]}"
echo "log: $LOG"
