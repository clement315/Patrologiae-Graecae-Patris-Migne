#!/usr/bin/env bash
# =====================================================================
#  PG OCR - pack the results of some volumes for checking elsewhere      (report_bundle.sh)
#
#  Usage (inside Ubuntu / WSL on the run machine):
#    bash /mnt/e/PG_OCR/scripts/report_bundle.sh 105 106 107
#    NOTEXT=1 bash ... 105        without the page texts (much smaller)
#    HEADS=1  bash ... 105        add the Internet Archive OCR of the main scan (running heads)
#
#  Writes /mnt/e/PG_OCR/work/report_<volumes>_<date>.tar.gz with, per volume:
#  run_report.txt, summary.json, works/coverage.txt, works.tsv, pagecols.tsv, columns tsv,
#  batch.done, the end of the last run log (without kraken warnings), the merged page text
#  (best/PGxxx_text.txt) and, with HEADS=1, data/ia/<item>/; plus the last batch log and the
#  versions of the scripts.  Send this file to whoever checks the results.
# =====================================================================
set -uo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
[ $# -ge 1 ] || { echo "usage: report_bundle.sh VOL [VOL ...]"; exit 1; }
tmp=$(mktemp -d); name="report_$(echo "$@" | tr ' ' '-')_$(date +%Y%m%d_%H%M)"; dst="$tmp/$name"; mkdir -p "$dst"
for v in "$@"; do
    tag=$(printf 'PG%03d' "$((10#$v))"); o="$ROOT/output/$tag"; w="$ROOT/work/$tag"; d="$dst/$tag"; mkdir -p "$d"
    [ -d "$o" ] || { echo "$tag: no output folder"; continue; }
    for f in run_report.txt best/summary.json v4/summary.json works/coverage.txt works/works.tsv works/pagecols.tsv \
             best/merge_report.tsv "columns/${tag}_columns.tsv"; do
        [ -f "$o/$f" ] && { mkdir -p "$d/$(dirname "$f")"; cp "$o/$f" "$d/$f"; }
    done
    [ -z "${NOTEXT:-}" ] && for r in best v4; do
        [ -f "$o/$r/${tag}_text.txt" ] && { mkdir -p "$d/$r"; gzip -c "$o/$r/${tag}_text.txt" > "$d/$r/${tag}_text.txt.gz"; break; }
    done
    [ -f "$w/batch.done" ] && cp "$w/batch.done" "$d/"
    log=$(ls -t "$w"/run_*.log 2>/dev/null | head -1)
    [ -n "$log" ] && grep -av "Polygonizer\|LINESTRING\|^Segmenting\|^Processing\|^Writing\|^\s*size 0\|^\s*$" "$log" | tail -300 > "$d/run_log_tail.txt"
    if [ -n "${HEADS:-}" ]; then
        # IA item of the main scan, as in MAIN_ITEMS of pg_structure.py ("item" or "item|file prefix")
        item=$(grep -oE "[{ ,]$((10#$v)): \"[^\"]+\"" "$ROOT/scripts/pg_structure.py" | head -1 | sed -E 's/^.*: "//; s/"$//')
        case "$item" in *"|"*) item=$(echo "${item#*|}" | tr ' ' '_') ;; esac
        if [ -n "$item" ] && [ -d "$ROOT/data/ia/$item" ]; then cp -r "$ROOT/data/ia/$item" "$d/ia_$item"
        else echo "$tag: no IA OCR found for '$item'"; fi
    fi
    echo "$tag: $(du -sh "$d" | cut -f1)"
done
blog=$(ls -t "$ROOT"/work/batch_*.log 2>/dev/null | head -1)
[ -n "$blog" ] && grep -av "Polygonizer\|LINESTRING\|^Segmenting\|^Processing\|^Writing" "$blog" | tail -400 > "$dst/last_batch_log_tail.txt"
grep -H "^VERSION" "$ROOT"/scripts/*.py > "$dst/script_versions.txt" 2>/dev/null
tar czf "$ROOT/work/$name.tar.gz" -C "$tmp" "$name" && rm -rf "$tmp"
echo "-> $ROOT/work/$name.tar.gz ($(du -h "$ROOT/work/$name.tar.gz" | cut -f1))"
