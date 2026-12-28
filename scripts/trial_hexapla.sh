#!/usr/bin/env bash
# =====================================================================
#  PG OCR - trial run on the Hexapla volumes PG 15 and 16    (trial_hexapla.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/trial_hexapla.sh
#    VOLS="15" bash /mnt/e/PG_OCR/scripts/trial_hexapla.sh        only some volumes
#    STEP=40 bash /mnt/e/PG_OCR/scripts/trial_hexapla.sh          denser sample (default every 60th page)
#
#  PG 16 is bound in three parts; they run under internal numbers 161, 162, 163.
#  Scans: IA gr_vol series (Google copies) patrologiae_cursus_completus_gr_vol_015, _016a, _016b, _016c.
#
#  For each volume: download the PDF (data/pdf/PGxxx.pdf), pick sample pages (every STEP-th page
#  plus the following page, so that a running text can be checked across a page turn), recognise
#  them with the normal pipeline into the result folder "trial", and keep for comparison:
#    work/PGxxx/trial_sample/pages.txt          the sampled PDF pages
#    work/PGxxx/trial_sample/textlayer/NNNN.txt the PDF's own text layer (Google OCR) of each page
#    work/PGxxx/trial_sample/img/NNNN.jpg       the page image (150 dpi)
#  and the usual output/PGxxx/trial/ (text, ALTO) and work/PGxxx/trial/previews/.
#  Nothing is uploaded; the full volumes are not recognised.
# =====================================================================
set -uo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
S="$ROOT/scripts"
VOLS="${VOLS:-15 161 162 163}"
STEP="${STEP:-60}"
LOG="$ROOT/work/trial_hexapla_$(date +%Y%m%d_%H%M%S).log"
mkdir -p "$ROOT/work" "$ROOT/data/pdf"
exec > >(tee -a "$LOG") 2>&1
# shellcheck disable=SC1091
source "$HOME/kraken-env/bin/activate"

url_of() {
    case "$1" in
        15)  echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_015/patrologiae_cursus_completus_gr_vol_015.pdf" ;;
        161) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_016a/patrologiae_cursus_completus_gr_vol_016a.pdf" ;;
        162) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_016b/patrologiae_cursus_completus_gr_vol_016b.pdf" ;;
        163) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_016c/patrologiae_cursus_completus_gr_vol_016c.pdf" ;;
    esac
}

failed=()
for v in $VOLS; do
    tag=$(printf 'PG%03d' "$v")
    pdf="$ROOT/data/pdf/$tag.pdf"
    [ "$v" = 161 ] && pdf="$ROOT/data/pdf/PG016_1.pdf"   # PG161.pdf is the real PG 161
    printf '\n\033[1;36m===== %s  (%s) =====\033[0m\n' "$tag" "$(date '+%H:%M')"
    if [ ! -s "$pdf" ]; then
        echo "downloading $(url_of "$v")"
        curl -L --fail --retry 3 -o "$pdf.part" "$(url_of "$v")" && mv "$pdf.part" "$pdf" \
            || { failed+=("$v"); echo "ERROR: download of $tag failed - run again later"; continue; }
    fi
    out="$ROOT/work/$tag/trial_sample"
    mkdir -p "$out/textlayer" "$out/img"
    pages=$(python - "$pdf" "$STEP" "$out" <<'PY'
import sys, fitz
pdf, step, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
doc = fitz.open(pdf); n = doc.page_count
pages = sorted({p for s in range(12, n - 5, step) for p in (s, s + 1)} | {n // 2, n // 2 + 1})
for p in pages:
    pg = doc[p - 1]
    open(f"{out}/textlayer/{p:04d}.txt", "w", encoding="utf-8").write(pg.get_text())
    pg.get_pixmap(dpi=150).save(f"{out}/img/{p:04d}.jpg")
open(f"{out}/pages.txt", "w").write(f"pdf_pages\t{n}\n" + "\n".join(map(str, pages)) + "\n")
print(",".join(map(str, pages)))
PY
)
    [ -n "$pages" ] || { failed+=("$v"); echo "ERROR: could not read $pdf"; continue; }
    echo "$tag sample pages: $pages"
    RUN=trial NOTIFY=0 PDF_FILE="$pdf" bash "$S/pg_ocr.sh" "$v" "$pages" \
        || { failed+=("$v"); echo "ERROR in $tag (recognition)"; continue; }
done

printf '\n===== trial finished (%s) =====\n' "$(date '+%H:%M')"
[ ${#failed[@]} -eq 0 ] && echo "all volumes done" || echo "failed: ${failed[*]} - run the script again"
echo "log: $LOG"
