#!/usr/bin/env bash
# =====================================================================
#  PG OCR - PG 81-90: split into works (works tables of pg_works.py 1.57) and
#  rebuild the column concordance                              (works_81_90.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/works_81_90.sh
#    VOLS="89 90" bash /mnt/e/PG_OCR/scripts/works_81_90.sh      only some volumes
#
#  For each volume: works (output/PGxxx/works/, one folder per work, coverage.txt), then
#  columns without new scan slices (NO_IMAGES=1: the img/ folders already made are kept).
#  Volumes 84, 862, 873, 89, 90 get corrected Migne column numbers (anchors read from the
#  running heads), so their columns files change too.
# =====================================================================
set -uo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
S="$ROOT/scripts"
VOLS="${VOLS:-81 82 83 84 85 861 862 871 872 873 88 89 90}"
LOG="$ROOT/work/works_81_90_$(date +%Y%m%d_%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1
failed=()
for v in $VOLS; do
    tag=$(printf 'PG%03d' "$v")
    printf '\n\033[1;36m===== %s  works + columns  (%s) =====\033[0m\n' "$tag" "$(date '+%H:%M')"
    bash "$S/pg_ocr.sh" "$v" works || { failed+=("$v"); echo "ERROR in $tag (works)"; continue; }
    NO_IMAGES=1 bash "$S/pg_ocr.sh" "$v" columns || { failed+=("$v"); echo "ERROR in $tag (columns)"; continue; }
    cut -f1,3,4,6 "$ROOT/output/$tag/works/works.tsv"
done
printf '\n===== finished (%s) =====\n' "$(date '+%H:%M')"
[ ${#failed[@]} -eq 0 ] && echo "all volumes done" || echo "failed: ${failed[*]}"
echo "log: $LOG"
