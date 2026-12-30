#!/usr/bin/env bash
# =====================================================================
#  PG OCR - recognise one Patrologia Graeca volume        (pg_ocr.sh)
#
#  Usage (inside Ubuntu / WSL):
#    bash /mnt/e/PG_OCR/scripts/pg_ocr.sh 94 500-511     test on 12 pages
#    bash /mnt/e/PG_OCR/scripts/pg_ocr.sh 94 all         whole volume
#
#  Second scan (Internet Archive item "PatrologiaGraeca": another library copy,
#  greyscale; readable where our PDF is over-inked):
#    SOURCE=alt RUN=v5 bash pg_ocr.sh 94 470-500      needs the normal run (v4) first
#    bash pg_ocr.sh 94 merge v4,v5                    best version of every page
#                                                     -> output/PG094/best/
#    bash pg_ocr.sh 94 works                          split into works, page check, chapters
#                                                     -> output/PG094/works/
#    bash pg_ocr.sh 94 columns                        column concordance: Greek scan slice, Greek text
#                                                     line by line and Migne's letters A-D for every
#                                                     column -> output/PG094/columns/  (NO_IMAGES=1: text only)
#    SOURCE=alt RUN=v5 bash pg_ocr.sh 94 leaf:487,488 add leaves missing from the main scan
#    PDF_FILE=/mnt/e/PG_OCR/data/pdf/<other copy>.pdf RUN=patch bash pg_ocr.sh 95 map:20955=487,...
#                                                     pages missing in both scans, from another copy
#    bash pg_ocr.sh 95 merge v4,v5+patch              merge, adding those pages
#    SOURCE=pdf2 ALT_PDF=/mnt/e/PG_OCR/data/pdf/<other copy>.pdf RUN=v6 bash pg_ocr.sh 95 10-825
#                                                     second scan from a local PDF (e.g. Google Books);
#                                                     pages matched through its text layer
#    bash pg_ocr.sh 161 hexapla [pages]               PG 15-16 (161-163 = parts of PG 16): the Hexapla
#                                                     tables cell by cell, linked to Field (Itkin's
#                                                     field-hexapla) -> output/PGxxx/hexapla/
#    bash pg_ocr.sh 94 structure                      (older: one work only)
#  Optional:
#    RUN=v6 ...      name of the result folder (default v4)
#    STAGES=text ... only rebuild the text files from finished OCR (seconds)
#    REDO_WIDE=1 ... pages where an older version rejected Greek set across the full page width:
#                    lay them out and recognise them again (bash run_pg_volume.sh N --redo-wide)
#    REDO_SMALL=1 .. PG 47-64: pages where text in small type was taken for footnotes (before 3.8):
#                    lay them out and recognise them again (REDO=small bash redo_wide.sh N)
#    MODEL=/mnt/e/PG_OCR/models/rec/run_xxx/best_0.9885.safetensors bash pg_ocr.sh 94 all
#    PDF_URL=https://archive.org/download/<id>/<id>.pdf bash pg_ocr.sh 95 1-20
#
#  First run installs two extra packages (ultralytics, PyMuPDF) into the
#  kraken environment and downloads the volume PDF into data/pdf/.
#  Re-running continues where it stopped.
# =====================================================================
set -euo pipefail

main() {
    export PATH="$HOME/.local/bin:$PATH:/usr/lib/wsl/lib"
    ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
    VOL="${1:-}"; PAGES="${2:-}"
    [ -n "$VOL" ] && [ -n "$PAGES" ] || die "usage: bash pg_ocr.sh <volume> <pages|all>   e.g.  bash pg_ocr.sh 94 500-511"
    TAG="$(printf 'PG%03d' "$VOL")"
    RUN="${RUN:-v4}"
    SOURCE="${SOURCE:-pdf}"
    PDF="${PDF_FILE:-$ROOT/data/pdf/$TAG.pdf}"      # PDF_FILE: another copy (pages map:id=page)
    START_TS=$(date +%s)

    # shellcheck disable=SC1091
    source "$HOME/kraken-env/bin/activate"

    if [ "$PAGES" = "merge" ]; then            # combine finished runs, no GPU needed
        python "$ROOT/scripts/pg_merge.py" --vol "$VOL" --tags "${3:-v4,v5}" --root "$ROOT"
        echo "reading text: $ROOT/output/$TAG/best/${TAG}_reading.txt"
        echo "which run each page came from: $ROOT/output/$TAG/best/merge_report.tsv"
        return 0
    fi

    if [ "$PAGES" = "works" ]; then            # split into works, check page order/gaps, structure each
        MODEL="${MODEL:-$(ls -1t "$ROOT"/models/rec/run_*/best_*.safetensors 2>/dev/null | grep -v '_failed' | head -n1 || true)}"
        PYTHONUNBUFFERED=1 python "$ROOT/scripts/pg_works.py" --vol "$VOL" --root "$ROOT" --model "$MODEL" \
            --text-tag "${3:-best}" ${ONLY:+--only "$ONLY"}
        echo "works:          $ROOT/output/$TAG/works/   (one folder per work)"
        echo "page check:     $ROOT/output/$TAG/works/coverage.txt"
        return 0
    fi

    if [ "$PAGES" = "columns" ]; then          # column concordance: scan slices, Greek per column, A-D
        PYTHONUNBUFFERED=1 python "$ROOT/scripts/pg_columns.py" --vol "$VOL" --root "$ROOT" \
            --text-tag "${3:-best}" ${NO_IMAGES:+--no-images}
        echo "columns:        $ROOT/output/$TAG/columns/${TAG}_columns.md   (+ .tsv, _lines.jsonl, img/)"
        return 0
    fi

    if [ "$PAGES" = "hexapla" ]; then          # PG 15-16: the Hexapla tables cell by cell, linked to Field
        if ! command -v tesseract >/dev/null 2>&1 || ! tesseract --list-langs 2>/dev/null | grep -qx lat \
           || ! tesseract --list-langs 2>/dev/null | grep -qx heb; then
            echo "tesseract (Latin and Hebrew) is needed for the Hexapla layout (asks for your Ubuntu password once):"
            sudo apt-get install -y tesseract-ocr tesseract-ocr-lat tesseract-ocr-heb
        fi
        if [ "$VOL" = 161 ] && [ -z "${PDF_FILE:-}" ]; then   # PG 16.1, not PG 161 (Bessarion), whose scan is PG161.pdf
            PDF="$ROOT/data/pdf/PG016_1.pdf"
            PDF_URL="${PDF_URL:-https://archive.org/download/patrologiae_cursus_completus_gr_vol_016a/patrologiae_cursus_completus_gr_vol_016a.pdf}"
        fi
        if [ ! -s "$PDF" ]; then
            local url="${PDF_URL:-$(default_url "$VOL")}"
            [ -n "$url" ] || die "no download address known for PG $VOL"
            curl -L --fail --retry 3 -o "$PDF.part" "$url" && mv "$PDF.part" "$PDF"
        fi
        MODEL="${MODEL:-$(ls -1t "$ROOT"/models/rec/run_*/best_*.safetensors 2>/dev/null | grep -v '_failed' | head -n1 || true)}"
        PYTHONUNBUFFERED=1 python "$ROOT/scripts/pg_hexapla.py" --vol "$VOL" --root "$ROOT" --pdf "$PDF" --model "$MODEL" \
            --pages "${3:-all}" ${STAGES:+--stages "$STAGES"} ${JOBS:+--jobs "$JOBS"} ${PREVIEWS:+--previews} \
            ${NO_IMAGES:+--no-images}
        echo "Hexapla:        $ROOT/output/$TAG/hexapla/${TAG}_hexapla.md   (+ .tsv, .jsonl, _field_diff.tsv, img/)"
        echo "report:         $ROOT/output/$TAG/hexapla/report.txt"
        echo "prose pages:    $ROOT/output/$TAG/hexapla/prose_pages.txt   (run these with the normal pipeline)"
        return 0
    fi

    if [ "$PAGES" = "structure" ]; then        # chapters, books, Migne columns -> output/PGxxx/structured
        MODEL="${MODEL:-$(ls -1t "$ROOT"/models/rec/run_*/best_*.safetensors 2>/dev/null | grep -v '_failed' | head -n1 || true)}"
        PYTHONUNBUFFERED=1 python "$ROOT/scripts/pg_structure.py" --vol "$VOL" --root "$ROOT" --model "$MODEL" \
            --text-tag "${3:-best}" ${WORK_TITLE:+--work-title "$WORK_TITLE"}
        echo "structured text: $ROOT/output/$TAG/structured/${TAG}_structured.md"
        echo "chapter list:    $ROOT/output/$TAG/structured/${TAG}_chapters.tsv"
        echo "check report:    $ROOT/output/$TAG/structured/structure_report.txt"
        return 0
    fi

    trap 'notify_end $?' EXIT      # Windows notification when the run ends (NOTIFY=0 to switch off)
    export PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True"

    step "1/4  Checks and extra packages"
    if pgrep -af 'kraken-env/bin/ketos .* train' >/dev/null 2>&1; then
        die "a training is running - wait until it has finished (both need the GPU)"
    fi
    if ! python -c "import ultralytics, fitz" >/dev/null 2>&1; then
        echo "installing ultralytics + PyMuPDF into the kraken environment ..."
        uv pip install --python "$HOME/kraken-env/bin/python" ultralytics pymupdf
    fi
    if ! python -c "import cv2" >/dev/null 2>&1; then
        echo "OpenCV needs two system libraries (asks for your Ubuntu password once):"
        sudo apt-get install -y libgl1 libglib2.0-0
    fi
    python -c "import ultralytics, pymupdf, cv2; print('ultralytics', ultralytics.__version__, '| PyMuPDF', pymupdf.VersionBind)"

    MODEL="${MODEL:-$(ls -1t "$ROOT"/models/rec/run_*/best_*.safetensors 2>/dev/null | grep -v '_failed' | head -n1 || true)}"
    [ -n "$MODEL" ] && [ -f "$MODEL" ] || die "no recognition model found - train one first (pg_train.sh)"
    echo "recognition model: $MODEL"
    [ -f "$ROOT/models/REG-YOLOv12s.pt" ] || die "layout model $ROOT/models/REG-YOLOv12s.pt missing"
    echo "image source: $SOURCE   result folder: $RUN"
    if [ "$SOURCE" != "pdf" ] && [ "$RUN" = "v4" ]; then
        die "SOURCE=$SOURCE needs its own result folder, e.g.  SOURCE=$SOURCE RUN=v6 bash pg_ocr.sh $VOL $PAGES"
    fi
    if [ "$SOURCE" = "alt" ] && [ -z "${ALT_ITEM:-}" ]; then
        ALT_ITEM="$(alt_item "$VOL")"          # volumes missing in "PatrologiaGraeca"
    fi
    local _ai="${ALT_ITEM:-}"
    if [ "$_ai" != "${_ai#*|}" ]; then                   # "item|file prefix"
        ALT_PREFIX="${_ai#*|}"; ALT_ITEM="${_ai%%|*}"
    fi
    if [ "$SOURCE" = "alt" ] && [ "${ALT_ITEM:-}" = "none" ]; then
        echo "PG $VOL: no second scan available - the main scan alone is used"
        exit 1
    fi
    [ "$SOURCE" = "alt" ] && echo "second scan: IA item ${ALT_ITEM:-PatrologiaGraeca}"
    if [ "$SOURCE" = "pdf2" ]; then
        [ -n "${ALT_PDF:-}" ] && [ -s "$ALT_PDF" ] || die "SOURCE=pdf2 needs ALT_PDF=<the other copy's PDF>"
        echo "second copy: $ALT_PDF"
    fi

    step "2/4  Volume PDF"
    mkdir -p "$ROOT/data/pdf"
    if [ ! -s "$PDF" ]; then
        local url="${PDF_URL:-$(default_url "$VOL")}"
        [ -n "$url" ] || die "no download address known for PG $VOL - set PDF_URL=... or put the file at $PDF"
        echo "downloading $url"
        curl -L --fail --retry 3 -o "$PDF.part" "$url"
        mv "$PDF.part" "$PDF"
    fi
    ls -lh "$PDF" | awk '{print "PDF:", $NF, $5}'

    step "3/4  Layout -> line segmentation -> recognition  ($TAG, pages $PAGES)"
    mkdir -p "$ROOT/work/$TAG"
    local log="$ROOT/work/$TAG/ocr_${RUN}_$(date +%Y%m%d_%H%M%S).log"
    PYTHONUNBUFFERED=1 python "$ROOT/scripts/pg_ocr_volume.py" --vol "$VOL" --pdf "$PDF" --pages "$PAGES" \
        --root "$ROOT" --model "$MODEL" --tag "$RUN" --source "$SOURCE" ${ALT_PDF:+--alt-pdf "$ALT_PDF"} \
        ${ALT_ITEM:+--alt-item "$ALT_ITEM" --alt-prefix "${ALT_PREFIX:-$ALT_ITEM}"} \
        --stages "${STAGES:-layout,ocr,text}" ${REDO_WIDE:+--redo-wide} ${REDO_SMALL:+--redo-small} 2>&1 | tee "$log"

    step "4/4  Done"
    echo "text:      $ROOT/output/$TAG/$RUN/${TAG}_text.txt"
    echo "reading:   $ROOT/output/$TAG/$RUN/${TAG}_reading.txt   (⟦?⟧ = uncertain line)"
    echo "set aside: $ROOT/output/$TAG/$RUN/${TAG}_suspect.tsv   (very uncertain lines, usually Latin)"
    echo "previews:  $ROOT/work/$TAG/$RUN/previews/   (green = Greek read, orange = rejected Latin)"
    echo "log:       $log"
}

# second scans for volumes that the IA item "PatrologiaGraeca" does not hold: another IA copy
# (another Google Books copy or the microfilm copy), read leaf by leaf like PatrologiaGraeca
alt_item() {
    case "$1" in
        163) printf '%s\n' "pt3patrologiaecur16mign" ;;   # PG 16.3 (prose pages: Philosophumena): second copy the Toronto scan
        151) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1865_151" ;;   # PG 151: main scan PatrologiaGraeca Vol. 151 (no Google copy of the Greek series found); second copy the microfilm scan
        152) printf '%s\n' "none" ;;   # PG 152: main scan the microfilm copy (1866); PatrologiaGraeca has no Vol. 152, no Google copy of the Greek series found
        153) printf '%s\n' "patrologiaecurs269unkngoog" ;;   # PG 153: PatrologiaGraeca has no Vol. 153; second copy another Google copy (Cantacuzenus, with page images)
        154) printf '%s\n' "none" ;;   # PG 154: main scan the microfilm copy (1866); PatrologiaGraeca has no Vol. 154, no Google copy of the Greek series found
        155) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_155" ;;   # PG 155: main scan PatrologiaGraeca Vol. 155 (no Google copy of the Greek series found); second copy the microfilm scan
        158) printf '%s\n' "none" ;;   # PG 158: main scan the microfilm copy (1866); PatrologiaGraeca has no Vol. 158, no Google copy of the Greek series found
        159) printf '%s\n' "patrologicursus44migngoog" ;;   # PG 159: PatrologiaGraeca has no Vol. 159; second copy another Google copy (PDF only, no jp2 page images: pg_fetch.py takes the PDF)
        161) printf '%s\n' "none" ;;   # PG 161: main scan the microfilm copy (1866); PatrologiaGraeca has no Vol. 161, no Google copy of the Greek series found
        141) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1865_141" ;;   # PG 141: PatrologiaGraeca has no Vol. 141; second copy the microfilm scan
        142) printf '%s\n' "none" ;;          # PG 142: main scan the microfilm copy (1865); PatrologiaGraeca has no Vol. 142, no Google copy of the Greek series found
        144) printf '%s\n' "none" ;;          # PG 144: main scan the microfilm copy (1865); PatrologiaGraeca has no Vol. 144, no Google copy of the Greek series found
        145) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1865_145" ;;   # PG 145: main scan PatrologiaGraeca Vol. 145 (no Google copy of the Greek series found); second copy the microfilm scan
        148) printf '%s\n' "patrologicursus35migngoog" ;;   # PG 148: PatrologiaGraeca has no Vol. 148; second copy another Google copy (with page images)
        149) printf '%s\n' "patrologiaecurs35hopfgoog" ;;   # PG 149: PatrologiaGraeca has no Vol. 149; second copy another Google copy (with page images)
        150) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1865_150" ;;   # PG 150: main scan PatrologiaGraeca Vol. 150 (no Google copy of the Greek series found); second copy the microfilm scan
        131) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1864_131" ;;   # PG 131: main scan PatrologiaGraeca Vol. 131 (no Google copy of the Greek series found); second copy the microfilm scan
        132) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1864_132" ;;   # PG 132: PatrologiaGraeca has no Vol. 132; second copy the microfilm scan
        136) printf '%s\n' "patrologiaecurs26hopfgoog" ;;   # PG 136: PatrologiaGraeca has no Vol. 136; second copy another Google copy (with page images)
        127) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1864_127" ;;   # PG 127: PatrologiaGraeca has no Vol. 127; second copy the microfilm scan
        111) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1863_111" ;;   # PG 111: main scan PatrologiaGraeca Vol. 111 (no Google copy found); second copy the microfilm scan
        113) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1864_113" ;;   # PG 113: main scan PatrologiaGraeca Vol. 113 (no Google copy found); second copy the microfilm scan
        117) printf '%s\n' "none" ;;          # PG 117: main scan the microfilm copy; PatrologiaGraeca has no Vol. 117 and no Google copy was found
        105) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 105 is the main scan; no Google copy with Greek OCR found
        107) printf '%s\n' "none" ;;          # PatrologiaGraeca has no Vol. 107; the other Google copy (patrologiaecurs21migngoog) has no page images (PDF only)
        1) printf '%s\n' "klmentospaparms00migngoog" ;;   # PG 1: main scan PatrologiaGraeca Vol. 001; second copy Google/Harvard (S. Clementis I opera omnia, 1857)
        7) printf '%s\n' "none" ;;          # PG 7: one Google copy of the whole volume (tomus unicus); PatrologiaGraeca has it only in two parts (007-1, 007-2)
        11) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1857_11" ;;
        12) printf '%s\n' "patrologiaecurs11hopfgoog" ;;
        13) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1857_13" ;;
        14) printf '%s\n' "bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1857_14" ;;
        17) printf '%s\n' "bim_early-english-books-1641-1700_1857_17" ;;
        78) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 078 is the main scan; no other copy with Greek OCR
        # parts of PG 86 and 87 (internal numbers 861, 862, 871-873): "item|file prefix"
        861) printf '%s\n' "none" ;;         # PatrologiaGraeca Vol. 086-1 is the main scan
        862) printf '%s\n' "none" ;;         # PatrologiaGraeca Vol. 086-2 is the main scan
        871) printf '%s\n' "PatrologiaGraeca|Patrologia Graeca Vol. 087-1" ;;
        872) printf '%s\n' "PatrologiaGraeca|Patrologia Graeca Vol. 087-2" ;;
        873) printf '%s\n' "PatrologiaGraeca|Patrologia Graeca Vol. 087-3" ;;
        88) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 088 is the main scan; the microfilm copies have no Greek OCR
        91) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 091 is the main scan; no other copy with Greek OCR found
        92) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 092 is the main scan; no other copy with Greek OCR found
        97) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 097 is the main scan; no other copy with Greek OCR found
        98) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 098 is the main scan; no other copy with Greek OCR found
        99) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 099 is the main scan; no other copy with Greek OCR found
        100) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 100 is the main scan; no other copy with Greek OCR found
        101) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 101 is the main scan; no other copy with Greek OCR found
        102) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 102 is the main scan; no other copy with Greek OCR found
        103) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 103 is the main scan; no other copy with Greek OCR found
        104) printf '%s\n' "none" ;;          # PatrologiaGraeca Vol. 104 is the main scan; no other copy with Greek OCR found
        *)  echo "" ;;
    esac
}

# archive.org scans (Google/Harvard digitisations, public domain); add more as needed
default_url() {
    case "$1" in
        10) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_010_1/patrologiae_cursus_completus_gr_vol_010_1.pdf" ;;   # Pre-Nicene writers: Julius Africanus, Hippolytus, Gregory Thaumaturgus, Dionysius of Alexandria, Archelaus, Pamphilus and others
        18) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_018/patrologiae_cursus_completus_gr_vol_018.pdf" ;;   # Methodius, Alexander of Lycopolis, Peter and Alexander of Alexandria, Didymus and others
        19) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_019/patrologiae_cursus_completus_gr_vol_019.pdf" ;;   # Eusebius of Caesarea I: Chronicon; Geminus, Hipparchus, Theodore Gaza, Isaac Argyrus and other chronological writings (Petavius)
        23) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_023/patrologiae_cursus_completus_gr_vol_023.pdf" ;;   # Eusebius of Caesarea V: Commentaria in Psalmos
        24) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_024/patrologiae_cursus_completus_gr_vol_024.pdf" ;;   # Eusebius of Caesarea VI: Commentaria in Isaiam, in Lucam, Contra Marcellum, De ecclesiastica theologia and others
        131) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20131.pdf" ;;   # Euthymius Zigabenus IV (Expositio symboli, Disputatio de fide, Confutatio Massalianorum, Adversus Phundagiatas); Anna Comnena, Alexias
        132) echo "https://archive.org/download/patrologiaecurs97migngoog/patrologiaecurs97migngoog.pdf" ;;   # Theophanes Cerameus, Homiliae; Nilus Doxapatrius; John of Antioch; John II Comnenus, Novellae; Isaac of Armenia and others
        133) echo "https://archive.org/download/patrologiaecurs22hopfgoog/patrologiaecurs22hopfgoog.pdf" ;;   # Arsenius, Epitome canonum; Lucas Chrysoberges; Alexius Aristenus; Theorianus; Nerses of Lambron; John Cinnamus and others
        134) echo "https://archive.org/download/patrologiaecurs100migngoog/patrologiaecurs100migngoog.pdf" ;;   # John Zonaras I: Annales
        135) echo "https://archive.org/download/patrologiaecurs26migngoog/patrologiaecurs26migngoog.pdf" ;;   # John Zonaras II: Annales (end), Epitome canonum, Commentarii in canones and other writings
        136) echo "https://archive.org/download/patrologicursus76migngoog/patrologicursus76migngoog.pdf" ;;   # Eustathius of Thessalonica: De Thessalonica capta, orations, Prologus ad Pindarica, De simulatione and other writings
        137) echo "https://archive.org/download/patrologiaecurs01hopfgoog/patrologiaecurs01hopfgoog.pdf" ;;   # Theodore Balsamon I: Commentaria in canones
        138) echo "https://archive.org/download/patrologiaecurs114migngoog/patrologiaecurs114migngoog.pdf" ;;   # Theodore Balsamon II: Commentaria in canones (end), Nomocanon and other writings
        151) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20151.pdf" ;;   # Gregory Palamas II; Tomi synodici in causa Palamitarum and other documents
        152) echo "https://archive.org/download/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_152/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_152.pdf" ;;   # Manuel Calecas, Contra Graecorum errores; John Cyparissiotes
        153) echo "https://archive.org/download/patrologiaecurs36hopfgoog/patrologiaecurs36hopfgoog.pdf" ;;   # John VI Cantacuzenus I: Historiae, libri I-III
        154) echo "https://archive.org/download/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_154/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_154.pdf" ;;   # John VI Cantacuzenus II: Historiae (end); Apologiae and Orationes contra Mahometem
        155) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20155.pdf" ;;   # Symeon of Thessalonica: Dialogus contra haereses, De sacramentis, De sacra liturgia and other writings
        156) echo "https://archive.org/download/patrologiaecurs95migngoog/patrologiaecurs95migngoog.pdf" ;;   # Manuel Chrysoloras; John Cananus; Manuel II Palaeologus; John Anagnostes and others
        157) echo "https://archive.org/download/patrologicursus98migngoog/patrologicursus98migngoog.pdf" ;;   # George Codinus: De officiis, Excerpta de antiquitatibus Constantinopolitanis; Ducas, Historia Byzantina
        158) echo "https://archive.org/download/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_158/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_158.pdf" ;;   # Michael Glycas: Annales, Epistolae; John Argyropulos and others
        159) echo "https://archive.org/download/patrologiaecurs86migngoog/patrologiaecurs86migngoog.pdf" ;;   # Laonicus Chalcocondyles: Historiae; Leunclavius, Annales sultanorum; Leonard of Chios and others
        160) echo "https://archive.org/download/patrologiaecurs121migngoog/patrologiaecurs121migngoog.pdf" ;;   # Gregory Mammas; Gennadius Scholarius; George Gemistus Plethon and others
        161) echo "https://archive.org/download/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_161/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1866_161.pdf" ;;   # Bessarion: Refutatio capitum Marci Ephesii, Apologia inscriptionum Vecci and other writings
        141) echo "https://archive.org/download/patrologiaecurs45hopfgoog/patrologiaecurs45hopfgoog.pdf" ;;   # John Beccus (Veccus), Constantine Meliteniota, George Metochites and others
        142) echo "https://archive.org/download/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1865_142/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1865_142.pdf" ;;   # Nicephorus Blemmydes, Gregory of Cyprus, Athanasius I of Constantinople and others
        143) echo "https://archive.org/download/patrologiaecurs59migngoog/patrologiaecurs59migngoog.pdf" ;;   # George Pachymeres I: Historia (Michael Palaeologus); Ephraem chronographus; Theoleptus of Philadelphia
        144) echo "https://archive.org/download/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1865_144/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1865_144.pdf" ;;   # George Pachymeres II: Historia (Andronicus Palaeologus) and other writings; Matthew Blastares
        145) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20145.pdf" ;;   # Nicephorus Callistus Xanthopulus I: Historia ecclesiastica, libri I-VI
        146) echo "https://archive.org/download/patrologiaecurs40hopfgoog/patrologiaecurs40hopfgoog.pdf" ;;   # Nicephorus Callistus Xanthopulus II: Historia ecclesiastica, libri VII-XVI
        147) echo "https://archive.org/download/patrologiaecurs04hopfgoog/patrologiaecurs04hopfgoog.pdf" ;;   # Nicephorus Callistus Xanthopulus III: Historia ecclesiastica (end) and other writings; Maximus Planudes
        148) echo "https://archive.org/download/patrologiaecurs16hopfgoog/patrologiaecurs16hopfgoog.pdf" ;;   # Nicephorus Gregoras I: Historia Byzantina, libri I-XXIV
        149) echo "https://archive.org/download/patrologiaecurs77migngoog/patrologiaecurs77migngoog.pdf" ;;   # Nicephorus Gregoras II (Historia, end; other writings); George Lapithes; Theodore Meliteniota; Nilus Cabasilas
        150) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20150.pdf" ;;   # Gregory Palamas I; Constantine Harmenopulus; Nicholas Cabasilas; Theophanes of Nicaea and others
        139) echo "https://archive.org/download/patrologiaecurs63migngoog/patrologiaecurs63migngoog.pdf" ;;   # Isidore of Thessalonica, Sermones; Nicetas of Maronea, Dialogi de processione Spiritus Sancti; Nicetas Choniates I
        140) echo "https://archive.org/download/patrologiaecurs90migngoog/patrologiaecurs90migngoog.pdf" ;;   # Nicetas Choniates II: Thesaurus orthodoxae fidei (excerpts) and other writings
        121) echo "https://archive.org/download/patrologiaecurs15migngoog/patrologiaecurs15migngoog.pdf" ;;   # Georgius Cedrenus I: Compendium historiarum
        122) echo "https://archive.org/download/patrologiaecurs55migngoog/patrologiaecurs55migngoog.pdf" ;;   # Georgius Cedrenus II, John Scylitzes, Michael Psellus
        123) echo "https://archive.org/download/patrologiaecurs13hopfgoog/patrologiaecurs13hopfgoog.pdf" ;;   # Theophylact of Ohrid I: Enarrationes in Matthaeum, Marcum, Lucam, Joannem
        124) echo "https://archive.org/download/patrologiaecurs49hopfgoog/patrologiaecurs49hopfgoog.pdf" ;;   # Theophylact of Ohrid II: in Joannem (end), in Acta, Epistulas Pauli
        125) echo "https://archive.org/download/patrologiaecurs120migngoog/patrologiaecurs120migngoog.pdf" ;;   # Theophylact of Ohrid III: in Acta, Epistulas Pauli and catholicas
        126) echo "https://archive.org/download/patrologiaecurs56hopfgoog/patrologiaecurs56hopfgoog.pdf" ;;   # Theophylact of Ohrid IV: in Judam, prophetas minores, Institutio regia, Epistolae
        127) echo "https://archive.org/download/patrologiaecurs146migngoog/patrologiaecurs146migngoog.pdf" ;;   # Nicephorus Bryennius, Constantine Manasses, Philippus Solitarius, Alexius I Comnenus and others
        128) echo "https://archive.org/download/patrologiaecurs261unkngoog/patrologiaecurs261unkngoog.pdf" ;;   # Euthymius Zigabenus I: Commentarius in Psalterium
        129) echo "https://archive.org/download/patrologiaecurs31migngoog/patrologiaecurs31migngoog.pdf" ;;   # Euthymius Zigabenus II: Commentarius in quatuor Evangelia
        130) echo "https://archive.org/download/patrologicursus113migngoog/patrologicursus113migngoog.pdf" ;;   # Euthymius Zigabenus III: Panoplia dogmatica
        111) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20111.pdf" ;;   # Nicolaus Mysticus, Joseph Genesius, Theodore Daphnopates, Nicephorus presbyter, Eutychius of Alexandria and others
        112) echo "https://archive.org/download/patrologiaecurs82migngoog/patrologiaecurs82migngoog.pdf" ;;   # Constantine VII Porphyrogenitus I: De cerimoniis
        113) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20113.pdf" ;;   # Constantine VII Porphyrogenitus II: De thematibus, De administrando imperio and others
        114) echo "https://archive.org/download/patrologiaecurs125migngoog/patrologiaecurs125migngoog.pdf" ;;   # Symeon Metaphrastes I
        115) echo "https://archive.org/download/patrologiaecurs49migngoog/patrologiaecurs49migngoog.pdf" ;;   # Symeon Metaphrastes II
        116) echo "https://archive.org/download/patrologicursus06migngoog/patrologicursus06migngoog.pdf" ;;   # Symeon Metaphrastes III
        117) echo "https://archive.org/download/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1864_117/bim_early-english-books-1641-1700_patrologiae-cursus-completus-_1864_117.pdf" ;;   # Menologium Basilii, Leo Diaconus, Suidas (index) and others; microfilm copy
        118) echo "https://archive.org/download/patrologiaecurs14migngoog/patrologiaecurs14migngoog.pdf" ;;   # Oecumenius I
        119) echo "https://archive.org/download/patrologiaecurs50hopfgoog/patrologiaecurs50hopfgoog.pdf" ;;   # Oecumenius II; synodal decrees of the patriarchs of Constantinople
        120) echo "https://archive.org/download/patrologicursus17migngoog/patrologicursus17migngoog.pdf" ;;   # Vita Nili iunioris, Symeon the New Theologian, Michael Cerularius and others
        105) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20105.pdf" ;;   # Nicetas David Paphlago
        106) echo "https://archive.org/download/patrologicursus24migngoog/patrologicursus24migngoog.pdf" ;;   # Josephus Christianus
        107) echo "https://archive.org/download/patrologicursus16migngoog/patrologicursus16migngoog.pdf" ;;   # Leo VI the Wise
        108) echo "https://archive.org/download/patrologiaecurs79migngoog/patrologiaecurs79migngoog.pdf" ;;   # Theophanes
        109) echo "https://archive.org/download/patrologiaecurs118migngoog/patrologiaecurs118migngoog.pdf" ;;   # Scriptores post Theophanem (Theophanes continuatus and others)
        110) echo "https://archive.org/download/patrologiaecurs144migngoog/patrologiaecurs144migngoog.pdf" ;;   # Georgius Monachus (Hamartolus)
        34) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_034/patrologiae_cursus_completus_gr_vol_034.pdf" ;;   # Macarius Aegyptius, Homiliae spirituales
        39) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_039/patrologiae_cursus_completus_gr_vol_039.pdf" ;;   # Didymus Alexandrinus, De Trinitate and other works
        40) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_040/patrologiae_cursus_completus_gr_vol_040.pdf" ;;   # Asterius of Amasea
        41) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_041/patrologiae_cursus_completus_gr_vol_041.pdf" ;;   # Epiphanius I: Panarion (first part)
        42) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_042/patrologiae_cursus_completus_gr_vol_042.pdf" ;;   # Epiphanius II: Panarion (end), Anacephalaeosis, De fide
        43) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_043/patrologiae_cursus_completus_gr_vol_043.pdf" ;;   # Epiphanius III: Ancoratus, De mensuris et ponderibus, other works and spuria
        65) echo "https://archive.org/download/patrologicursus49migngoog/patrologicursus49migngoog.pdf" ;;   # Apophthegmata patrum
        66) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_066a/patrologiae_cursus_completus_gr_vol_066a.pdf" ;;   # Theodore of Mopsuestia
        1) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20001.pdf" ;;
        2) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_002_clementina/patrologiae_cursus_completus_gr_vol_002_clementina.pdf" ;;
        3) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_003_dionysius_areopagita/patrologiae_cursus_completus_gr_vol_003_dionysius_areopagita.pdf" ;;
        4) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_004_dionysius_areopagita/patrologiae_cursus_completus_gr_vol_004_dionysius_areopagita.pdf" ;;
        5) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_005_ignatius_et_al/patrologiae_cursus_completus_gr_vol_005_ignatius_et_al.pdf" ;;
        6) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_006_justin_et_al_version1/patrologiae_cursus_completus_gr_vol_006_justin_et_al_version1.pdf" ;;
        7) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_007_irenaeus_tomus_unicus/patrologiae_cursus_completus_gr_vol_007_irenaeus_tomus_unicus.pdf" ;;
        8) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_008_clemens_alexandrinus_1/patrologiae_cursus_completus_gr_vol_008_clemens_alexandrinus_1.pdf" ;;
        9) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_009_clemens_alexandrinus_2/patrologiae_cursus_completus_gr_vol_009_clemens_alexandrinus_2.pdf" ;;
        11) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_011/patrologiae_cursus_completus_gr_vol_011.pdf" ;;
        12) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_012/patrologiae_cursus_completus_gr_vol_012.pdf" ;;
        13) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_013/patrologiae_cursus_completus_gr_vol_013.pdf" ;;
        14) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_014/patrologiae_cursus_completus_gr_vol_014.pdf" ;;
        17) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_017/patrologiae_cursus_completus_gr_vol_017.pdf" ;;
        15) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_015/patrologiae_cursus_completus_gr_vol_015.pdf" ;;
        162) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_016b/patrologiae_cursus_completus_gr_vol_016b.pdf" ;;
        163) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_016c/patrologiae_cursus_completus_gr_vol_016c.pdf" ;;
        20) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_020/patrologiae_cursus_completus_gr_vol_020.pdf" ;;
        21) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_021/patrologiae_cursus_completus_gr_vol_021.pdf" ;;
        22) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_022/patrologiae_cursus_completus_gr_vol_022.pdf" ;;
        78) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20078.pdf" ;;
        79) echo "https://archive.org/download/patrologiaecurs33hopfgoog/patrologiaecurs33hopfgoog.pdf" ;;
        80) echo "https://archive.org/download/patrologiaecurs143unkngoog/patrologiaecurs143unkngoog.pdf" ;;
        81) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_081/patrologiae_cursus_completus_gr_vol_081.pdf" ;;
        82) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_082/patrologiae_cursus_completus_gr_vol_082.pdf" ;;
        83) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_083/patrologiae_cursus_completus_gr_vol_083.pdf" ;;
        84) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_084/patrologiae_cursus_completus_gr_vol_084.pdf" ;;
        85) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_085/patrologiae_cursus_completus_gr_vol_085.pdf" ;;
        861) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20086-1.pdf" ;;
        862) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20086-2.pdf" ;;
        871) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_087_1/patrologiae_cursus_completus_gr_vol_087_1.pdf" ;;
        872) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_087_2/patrologiae_cursus_completus_gr_vol_087_2.pdf" ;;
        873) echo "https://archive.org/download/patrologicursus97migngoog/patrologicursus97migngoog.pdf" ;;
        88) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20088.pdf" ;;
        89) echo "https://archive.org/download/patrologiaecurs55hopfgoog/patrologiaecurs55hopfgoog.pdf" ;;
        90) echo "https://archive.org/download/patrologiaecurs34hopfgoog/patrologiaecurs34hopfgoog.pdf" ;;
        91) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20091.pdf" ;;
        92) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20092.pdf" ;;
        93) echo "https://archive.org/download/patrologiaecursu93mignuoft/patrologiaecursu93mignuoft.pdf" ;;   # University of Toronto copy; second scan PatrologiaGraeca Vol. 093
        97) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20097.pdf" ;;
        98) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20098.pdf" ;;
        99) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20099.pdf" ;;
        100) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20100.pdf" ;;
        101) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20101.pdf" ;;
        102) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20102.pdf" ;;
        103) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20103.pdf" ;;
        104) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20104.pdf" ;;
        25) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_025/patrologiae_cursus_completus_gr_vol_025.pdf" ;;
        26) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_026/patrologiae_cursus_completus_gr_vol_026.pdf" ;;
        27) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_027/patrologiae_cursus_completus_gr_vol_027.pdf" ;;
        28) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_028/patrologiae_cursus_completus_gr_vol_028.pdf" ;;
        29) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_029/patrologiae_cursus_completus_gr_vol_029.pdf" ;;
        30) echo "https://archive.org/download/PatrologiaGraeca/Patrologia%20Graeca%20Vol.%20030.pdf" ;;   # not in the Google series
        31) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_031/patrologiae_cursus_completus_gr_vol_031.pdf" ;;
        32) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_032/patrologiae_cursus_completus_gr_vol_032.pdf" ;;
        33) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_033/patrologiae_cursus_completus_gr_vol_033.pdf" ;;
        35) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_035/patrologiae_cursus_completus_gr_vol_035.pdf" ;;
        36) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_036/patrologiae_cursus_completus_gr_vol_036.pdf" ;;
        37) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_037/patrologiae_cursus_completus_gr_vol_037.pdf" ;;
        38) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_038/patrologiae_cursus_completus_gr_vol_038.pdf" ;;
        44) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_044/patrologiae_cursus_completus_gr_vol_044.pdf" ;;
        45) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_045/patrologiae_cursus_completus_gr_vol_045.pdf" ;;
        46) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_046/patrologiae_cursus_completus_gr_vol_046.pdf" ;;
        47) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_047/patrologiae_cursus_completus_gr_vol_047.pdf" ;;
        48) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_048/patrologiae_cursus_completus_gr_vol_048.pdf" ;;
        49) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_049/patrologiae_cursus_completus_gr_vol_049.pdf" ;;
        50) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_050/patrologiae_cursus_completus_gr_vol_050.pdf" ;;
        51) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_051/patrologiae_cursus_completus_gr_vol_051.pdf" ;;
        52) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_052/patrologiae_cursus_completus_gr_vol_052.pdf" ;;
        53) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_053/patrologiae_cursus_completus_gr_vol_053.pdf" ;;
        54) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_054/patrologiae_cursus_completus_gr_vol_054.pdf" ;;
        55) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_055/patrologiae_cursus_completus_gr_vol_055.pdf" ;;
        56) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_056/patrologiae_cursus_completus_gr_vol_056.pdf" ;;
        57) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_057_chrysostom_matthew/patrologiae_cursus_completus_gr_vol_057_chrysostom_matthew.pdf" ;;
        58) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_058_chrysostom_matthew_homilies_2/patrologiae_cursus_completus_gr_vol_058_chrysostom_matthew_homilies_2.pdf" ;;
        59) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_059/patrologiae_cursus_completus_gr_vol_059.pdf" ;;
        60) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_060/patrologiae_cursus_completus_gr_vol_060.pdf" ;;
        61) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_061/patrologiae_cursus_completus_gr_vol_061.pdf" ;;
        62) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_062/patrologiae_cursus_completus_gr_vol_062.pdf" ;;
        63) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_063/patrologiae_cursus_completus_gr_vol_063.pdf" ;;
        64) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_064/patrologiae_cursus_completus_gr_vol_064.pdf" ;;
        67) echo "https://archive.org/download/patrologiaecurs110migngoog/patrologiaecurs110migngoog.pdf" ;;   # Google copy outside the gr_vol series
        68) echo "https://archive.org/download/patrologiaecurs41hopfgoog/patrologiaecurs41hopfgoog.pdf" ;;
        69) echo "https://archive.org/download/patrologiaecurs122migngoog/patrologiaecurs122migngoog.pdf" ;;
        70) echo "https://archive.org/download/patrologiae_cursus_completus_gr_vol_070/patrologiae_cursus_completus_gr_vol_070.pdf" ;;
        71) echo "https://archive.org/download/patrologiaecurs21hopfgoog/patrologiaecurs21hopfgoog.pdf" ;;
        72) echo "https://archive.org/download/patrologiaecurs10hopfgoog/patrologiaecurs10hopfgoog.pdf" ;;
        73) echo "https://archive.org/download/patrologiaecurs43hopfgoog/patrologiaecurs43hopfgoog.pdf" ;;
        74) echo "https://archive.org/download/patrologiaecurs07migngoog/patrologiaecurs07migngoog.pdf" ;;
        75) echo "https://archive.org/download/patrologiaecurs96migngoog/patrologiaecurs96migngoog.pdf" ;;
        76) echo "https://archive.org/download/patrologiaecurs00hopfgoog/patrologiaecurs00hopfgoog.pdf" ;;
        77) echo "https://archive.org/download/patrologicursus08migngoog/patrologicursus08migngoog.pdf" ;;
        94) echo "https://archive.org/download/patrologicursus53migngoog/patrologicursus53migngoog.pdf" ;;
        95) echo "https://archive.org/download/patrologicursus50migngoog/patrologicursus50migngoog.pdf" ;;
        96) echo "https://archive.org/download/patrologiaecursu96mign_0/patrologiaecursu96mign_0.pdf" ;;
        *)  echo "" ;;
    esac
}

# desktop notification at the end of a run (success, error or Ctrl+C)
notify_end() {
    set +e                               # the notification itself must never fail
    local rc="$1" mins summary lines
    [ "${NOTIFY:-1}" = "0" ] && return 0
    mins=$(( ( $(date +%s) - ${START_TS:-$(date +%s)} ) / 60 ))
    [ "$mins" -lt 1 ] && [ "$rc" -ne 0 ] && return 0      # instant usage errors: no popup
    summary="$ROOT/output/$TAG/$RUN/summary.json"
    if [ "$rc" -eq 0 ]; then
        lines="$(python -c "import json;d=json.load(open('$summary'));print(d['lines'],'lines,',d['lines_set_aside_low_conf'],'set aside')" 2>/dev/null || echo '')"
        bash "$ROOT/scripts/notify.sh" "PG OCR finished: $TAG $RUN" "Pages $PAGES done in ${mins} min. $lines"
    elif [ "$rc" -eq 130 ] || [ "$rc" -eq 143 ]; then
        bash "$ROOT/scripts/notify.sh" "PG OCR paused: $TAG $RUN" "Stopped after ${mins} min. Finished pages are kept - run the same command to continue."
    else
        bash "$ROOT/scripts/notify.sh" "PG OCR stopped: $TAG $RUN" "Pages $PAGES ended with an error (exit $rc) after ${mins} min - see the log."
    fi
}

step() { printf '\n\033[1;36m=== %s ===\033[0m\n' "$*"; }
die()  { printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

main "$@"; exit $?
