#!/usr/bin/env bash
# =====================================================================
#  PG OCR - the Hexapla, PG 15 and PG 16 (three parts)      (batch_hexapla.sh)
#
#  Usage (inside Ubuntu / WSL):
#    TEST=1 bash /mnt/e/PG_OCR/scripts/batch_hexapla.sh     only the pages of the trial run
#                                                           (work/PGxxx/trial_sample/pages.txt), with previews
#    bash /mnt/e/PG_OCR/scripts/batch_hexapla.sh            whole volumes
#    VOLS="161" bash /mnt/e/PG_OCR/scripts/batch_hexapla.sh  only some volumes
#
#  For each volume (15, 161 = PG 16.1, 162 = PG 16.2, 163 = PG 16.3): pg_ocr.sh N hexapla
#    layout  tesseract (Latin, Hebrew) finds the headings, tables, verse numbers and columns
#    ocr     kraken (our Greek model) reads every Greek column
#    text    cells (version x verse) linked to Field through Itkin's field-hexapla
#            (E:\PG_OCR\field-hexapla-main\field-hexapla-main)
#  First run installs tesseract-ocr with Latin and Hebrew (asks for the Ubuntu password once).
#  Results: output/PGxxx/hexapla/  (PGxxx_hexapla.md/.tsv/.jsonl, PGxxx_field_diff.tsv,
#  PGxxx_hebrew.tsv, report.txt, prose_pages.txt, img/ = scan slices, kept on this disk only).
#  Pages without the Hexapla layout (Montfaucon's prefaces, chapters printed from a codex,
#  Daniel, the Philosophumena in PG 16.3) are listed in prose_pages.txt for the normal pipeline.
#  A volume that stopped is resumed; finished volumes leave work/PGxxx/hexapla.done.
# =====================================================================
set -uo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
S="$ROOT/scripts"
VOLS="${VOLS:-15 161 162 163}"
LOG="$ROOT/work/batch_hexapla_$(date +%Y%m%d_%H%M%S).log"
mkdir -p "$ROOT/work"
exec > >(tee -a "$LOG") 2>&1
failed=()
for v in $VOLS; do
    tag=$(printf 'PG%03d' "$v")
    pages=all
    if [ -n "${TEST:-}" ]; then
        f="$ROOT/work/$tag/trial_sample/pages.txt"
        [ -s "$f" ] || { echo "$tag: no trial page list ($f) - run trial_hexapla.sh first"; failed+=("$v"); continue; }
        pages=$(tail -n +2 "$f" | paste -sd, -)
        export PREVIEWS=1
    else
        mark="$ROOT/work/$tag/hexapla.done"
        if [ -f "$mark" ]; then echo "$tag already done ($(cat "$mark")) - skipped"; continue; fi
    fi
    printf '\n\033[1;36m===== %s  hexapla  (%s, pages %s) =====\033[0m\n' "$tag" "$(date '+%H:%M')" "$pages"
    if bash "$S/pg_ocr.sh" "$v" hexapla "$pages"; then
        [ -z "${TEST:-}" ] && date '+%Y-%m-%d %H:%M' > "$ROOT/work/$tag/hexapla.done"
    else
        failed+=("$v"); echo "ERROR in $tag - run this script again later, it resumes"
    fi
done
printf '\n===== finished (%s) =====\n' "$(date '+%H:%M')"
[ ${#failed[@]} -eq 0 ] && echo "all volumes done" || echo "failed: ${failed[*]}"
echo "log: $LOG"
