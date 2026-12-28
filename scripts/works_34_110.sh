#!/usr/bin/env bash
# =====================================================================
#  PG OCR - PG 34, 39-43, 65, 66, 105-110: split into works (works tables of
#  pg_works.py 1.80) and rebuild the column concordance        (works_34_110.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/works_34_110.sh
#    VOLS="65 106" bash /mnt/e/PG_OCR/scripts/works_34_110.sh        only some volumes
#
#  For each volume: read the leaves missing in the main scan from the second scan (only the
#  volumes listed in leaves_of; skipped when they have been read already), merge, works
#  (output/PGxxx/works/, one folder per work, coverage.txt), then columns with new slices.
#  PG 2, 116, 122, 129, 137, 140, 146, 147, 149 are here too: their added leaves stood at the
#  end of the page order and were in no work; 1.80 puts them in their place.
#  OCR (GPU) only for the added leaves; everything else is works and columns.
# =====================================================================
set -uo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
S="$ROOT/scripts"
VOLS="${VOLS:-34 39 40 41 42 43 65 66 105 106 107 108 109 110 2 116 122 129 137 140 146 147 149}"
LOG="$ROOT/work/works_34_110_$(date +%Y%m%d_%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1

leaves_of() {      # leaves of the second scan that fill gaps of the main scan
    case "$1" in
        65) echo 20 ;;
        106) echo 13,43,56,64,69,81,82,111,112,113,116,117,118,125,126,130,159,166,167,168,169,171,172,187,188,199,209,215,219,225,226,236,248,281,282,285,304,322,325,326,336,337,342,345,352,363,364,375,376,383,384,388,397,402,405,409,410,451,453,455,490,492,493,495,511,514,521,522,561,613,614,621,625,632,641,652,660,663,681,682,686,689,690,694,700,712,714,717,719 ;;
        108) echo 242,407,481,497,501,529,531,535,547,557,569,571,577,581 ;;
        109) echo 531 ;;
        116) echo 624,628 ;;
        149) echo 180,181,278,279 ;;
        *) ;;
    esac
}

missing_leaves() {      # those of "$2" that the second-scan run of volume "$1" has not read yet
    local f="$ROOT/output/$(printf 'PG%03d' "$1")/v5/$(printf 'PG%03d' "$1")_lines.tsv" l out=""
    for l in ${2//,/ }; do
        grep -qP "^$((10000 + l))\t" "$f" 2>/dev/null || out="$out,$l"
    done
    echo "${out#,}"
}

add_leaves() {      # OCR of the missing leaves and merge
    local v="$1" todo src=(SOURCE=alt) alt
    todo=$(missing_leaves "$v" "$(leaves_of "$v")")
    [ -n "$todo" ] || return 0
    echo "PG $v: adding second-scan leaves $todo"
    if [ "$v" = 149 ]; then      # the second copy has no jp2 images, so its PDF is used
        alt="$ROOT/data/pdf/PG149_35hopfgoog.pdf"
        [ -s "$alt" ] || { curl -L --fail --retry 3 -o "$alt.part" \
            "https://archive.org/download/patrologiaecurs35hopfgoog/patrologiaecurs35hopfgoog.pdf" && mv "$alt.part" "$alt"; } || return 1
        src=(SOURCE=pdf2 ALT_PDF="$alt")
    fi
    env "${src[@]}" RUN=v5 NOTIFY=0 bash "$S/pg_ocr.sh" "$v" "leaf:$todo" && bash "$S/pg_ocr.sh" "$v" merge v4,v5
}

failed=()
for v in $VOLS; do
    tag=$(printf 'PG%03d' "$v")
    printf '\n\033[1;36m===== %s  works + columns  (%s) =====\033[0m\n' "$tag" "$(date '+%H:%M')"
    add_leaves "$v" || { failed+=("$v"); echo "ERROR in $tag (added leaves)"; continue; }
    bash "$S/pg_ocr.sh" "$v" works || { failed+=("$v"); echo "ERROR in $tag (works)"; continue; }
    bash "$S/pg_ocr.sh" "$v" columns || { failed+=("$v"); echo "ERROR in $tag (columns)"; continue; }
    cut -f1,3,4,6 "$ROOT/output/$tag/works/works.tsv"
done
printf '\n===== finished (%s) =====\n' "$(date '+%H:%M')"
[ ${#failed[@]} -eq 0 ] && echo "all volumes done" || echo "failed: ${failed[*]}"
echo "log: $LOG"
