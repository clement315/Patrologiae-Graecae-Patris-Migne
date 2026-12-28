#!/usr/bin/env bash
# =====================================================================
#  PG OCR - PG 141-150: split into works (works tables of pg_works.py 1.79) and
#  rebuild the column concordance                              (works_141_150.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/works_141_150.sh
#    VOLS="143 150" bash /mnt/e/PG_OCR/scripts/works_141_150.sh      only some volumes
#
#  For each volume: works (output/PGxxx/works/, one folder per work, coverage.txt), then
#  columns with new scan slices (the column numbers change, so img/ is made again).
#  Repeated leaves found by comparing the page texts are dropped and the Migne columns are
#  anchored on the IA running heads (SCAN_FIXES), so the columns files change too.
#  No new OCR: only works and columns are rebuilt.
# =====================================================================
set -uo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
S="$ROOT/scripts"
VOLS="${VOLS:-141 142 143 144 145 146 147 148 149 150}"
LOG="$ROOT/work/works_141_150_$(date +%Y%m%d_%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1
failed=()
for v in $VOLS; do
    tag=$(printf 'PG%03d' "$v")
    printf '\n\033[1;36m===== %s  works + columns  (%s) =====\033[0m\n' "$tag" "$(date '+%H:%M')"
    bash "$S/pg_ocr.sh" "$v" works || { failed+=("$v"); echo "ERROR in $tag (works)"; continue; }
    # leaves of the second scan that fill gaps of the main scan 
    leaves=$(grep -oE "leaf:[0-9][0-9,]*" "$ROOT/output/$tag/works/coverage.txt" 2>/dev/null | head -1)
    if [ -n "$leaves" ]; then
        echo "$tag: adding second-scan $leaves"
        src=(SOURCE=alt)
        if [ "$v" = 149 ]; then      # the second copy has no jp2 images, so its PDF is used
            alt="$ROOT/data/pdf/PG149_35hopfgoog.pdf"
            [ -s "$alt" ] || { curl -L --fail --retry 3 -o "$alt.part" \
                "https://archive.org/download/patrologiaecurs35hopfgoog/patrologiaecurs35hopfgoog.pdf" && mv "$alt.part" "$alt"; }
            src=(SOURCE=pdf2 ALT_PDF="$alt")
        fi
        env "${src[@]}" RUN=v5 NOTIFY=0 bash "$S/pg_ocr.sh" "$v" "$leaves" \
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
