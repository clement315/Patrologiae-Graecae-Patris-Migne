#!/usr/bin/env bash
# =====================================================================
#  PG OCR - PG 121-130                                  (batch_121_130.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/batch_121_130.sh
#    VOLS="128 129 130" bash /mnt/e/PG_OCR/scripts/batch_121_130.sh     only some volumes
#
#  For each volume: full run (check, pdf, v4, v5, merge, report), works, columns;
#  then, if the page check (works/coverage.txt) names leaves of the second
#  scan that fill gaps of the main scan, they are recognised, merged and
#  the works are built again.
#
#  Scans (archive.org): main scan a Google copy (title page TOMUS line checked), second scan
#  PatrologiaGraeca Vol. 1NN, except PG 127 (PatrologiaGraeca has no Vol. 127: second scan the
#  microfilm copy bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1864_127).
#    PG 121   patrologiaecurs15migngoog     Georgius Cedrenus I
#    PG 122   patrologiaecurs55migngoog     Cedrenus II, Scylitzes, Psellus
#    PG 123   patrologiaecurs13hopfgoog     Theophylact I
#    PG 124   patrologiaecurs49hopfgoog     Theophylact II
#    PG 125   patrologiaecurs120migngoog    Theophylact III
#    PG 126   patrologiaecurs56hopfgoog     Theophylact IV
#    PG 127   patrologiaecurs146migngoog    Nicephorus Bryennius, Manasses and others
#    PG 128   patrologiaecurs261unkngoog    Euthymius Zigabenus I (Psalms)
#    PG 129   patrologiaecurs31migngoog     Euthymius Zigabenus II (Gospels)
#    PG 130   patrologicursus113migngoog    Euthymius Zigabenus III (Panoplia)
#  Spare Google copies: 121 patrologicursus31migngoog; 122 patrologiaecurs61migngoog,
#  patrologicursus58migngoog; 123 patrologicursus03migngoog; 125 patrologicursus42migngoog;
#  128 patrologicursus69migngoog, patrologiaecurs246unkngoog; 129 patrologicursus62migngoog.
#  The works tables are provisional (one file per volume, pg_works.py 1.71) until they are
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
VOLS="${VOLS:-121 122 123 124 125 126 127 128 129 130}"
LOG="$ROOT/work/batch_121_130_$(date +%Y%m%d_%H%M%S).log"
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
bash "$S/notify.sh" "PG OCR: batch 121-130" "failed: ${failed[*]:-none}" 2>/dev/null || true
