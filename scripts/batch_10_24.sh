#!/usr/bin/env bash
# =====================================================================
#  PG OCR - PG 10, 18, 19, 23, 24 and 16.3                               (batch_10_24.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/batch_10_24.sh
#    VOLS="23 24" bash /mnt/e/PG_OCR/scripts/batch_10_24.sh     only some volumes
#
#  For each volume: full run (check, pdf, v4, v5, merge, report), works, columns;
#  then, if the page check (works/coverage.txt) names leaves of the second
#  scan that fill gaps of the main scan, they are recognised, merged and
#  the works are built again.
#
#  Scans (archive.org), title pages checked: main scan patrologiae_cursus_completus_gr_vol_0NN
#  (PG 10: ..._010_1), second scan PatrologiaGraeca Vol. 0NN.
#  163 = PG 16.3: only the pages without the Hexapla layout (prefaces, the Philosophumena, index;
#  list of pg_hexapla.py), main scan ..._016c (already in data/pdf/), second scan pt3patrologiaecur16mign.
#  The Hexapla tables of PG 15-16 are finished (output/PG015, PG161-PG163, hexapla/).
#  Start this script when batch_151_161.sh has finished: only one OCR run at a time.
#  The works tables are provisional (one file per volume, pg_works.py 1.82) until they are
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
VOLS="${VOLS:-10 18 19 23 24 163}"
LOG="$ROOT/work/batch_10_24_$(date +%Y%m%d_%H%M%S).log"
mkdir -p "$ROOT/work"
if pgrep -af 'batch_151_161.sh' >/dev/null 2>&1; then
    echo "batch_151_161.sh is still running - start this script when it has finished"; exit 1
fi
exec > >(tee -a "$LOG") 2>&1
failed=()

for v in $VOLS; do
    tag=$(printf 'PG%03d' "$v")
    mark="$ROOT/work/$tag/batch.done"
    if [ -f "$mark" ]; then echo "$tag already done ($(cat "$mark")) - skipped"; continue; fi
    printf '\n\033[1;36m===== %s  (%s) =====\033[0m\n' "$tag" "$(date '+%H:%M')"
    from=()
    [ -s "$ROOT/output/$tag/v4/summary.json" ] && from=(--from v5)
    pages=()
    [ "$v" = 163 ] && pages=(--pages "1-11,209-211,335-523,525-595" --alt-pages "333-525")
    if ! bash "$S/run_pg_volume.sh" "$v" --yes "${from[@]}" "${pages[@]}"; then
        failed+=("$v"); echo "ERROR in $tag (OCR) - run this script again later, it resumes"; continue
    fi
    if ! bash "$S/pg_ocr.sh" "$v" works; then
        failed+=("$v"); echo "ERROR in $tag (works)"; continue
    fi
    # leaves of the second scan that fill gaps of the main scan
    leaves=$(grep -oE "leaf:[0-9][0-9,]*" "$ROOT/output/$tag/works/coverage.txt" 2>/dev/null | head -1)
    [ "$v" = 163 ] && leaves=""      # the pages not read are the Hexapla tables, not gaps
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
bash "$S/notify.sh" "PG OCR: batch 10-24" "failed: ${failed[*]:-none}" 2>/dev/null || true
