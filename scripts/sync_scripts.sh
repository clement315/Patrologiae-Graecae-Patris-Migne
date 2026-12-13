#!/usr/bin/env bash
# =====================================================================
#  PG OCR - bring the scripts on the run machine up to date with GitHub   (sync_scripts.sh)
#
#  Usage (inside Ubuntu / WSL on the run machine):
#    bash /mnt/e/PG_OCR/scripts/sync_scripts.sh          pull and copy changed scripts
#    DRY=1 bash /mnt/e/PG_OCR/scripts/sync_scripts.sh    only show what would change
#
#  Keeps a sparse clone (scripts/ and docs/ only) in ~/pg-repo, pulls main, and copies
#  every script that differs into /mnt/e/PG_OCR/scripts/.  The replaced local versions are
#  kept in scripts/old/sync_YYYYmmdd_HHMMSS/.  Local scripts that are not in the repository
#  are left alone.  docs/dco/dco_titles.tsv is copied to data/dco/ as well.
# =====================================================================
set -euo pipefail
ROOT="${PG_ROOT:-/mnt/e/PG_OCR}"
REPO="${PG_REPO:-$HOME/pg-repo}"
URL="https://github.com/clement315/Patrologiae-Graecae-Patris-Migne.git"
if [ ! -d "$REPO/.git" ]; then
    git clone --filter=blob:none --sparse "$URL" "$REPO"
    git -C "$REPO" sparse-checkout set scripts docs
else
    git -C "$REPO" pull --ff-only
fi
echo "repository: $(git -C "$REPO" log -1 --format='%h %ad %s' --date=short | cut -c1-110)"
stamp=$(date +%Y%m%d_%H%M%S); bak="$ROOT/scripts/old/sync_$stamp"; n=0
while IFS= read -r -d '' f; do
    rel="${f#$REPO/scripts/}"; dst="$ROOT/scripts/$rel"
    if [ -f "$dst" ] && cmp -s "$f" "$dst"; then continue; fi
    n=$((n + 1))
    if [ -n "${DRY:-}" ]; then echo "would update: $rel"; continue; fi
    if [ -f "$dst" ]; then mkdir -p "$bak/$(dirname "$rel")"; cp -p "$dst" "$bak/$rel"; echo "updated: $rel"; else echo "new:     $rel"; fi
    mkdir -p "$(dirname "$dst")"; cp "$f" "$dst"
done < <(find "$REPO/scripts" -type f -print0)
if [ -z "${DRY:-}" ] && [ -f "$REPO/docs/dco/dco_titles.tsv" ]; then
    mkdir -p "$ROOT/data/dco"; cp "$REPO/docs/dco/dco_titles.tsv" "$ROOT/data/dco/"
fi
if [ -n "${DRY:-}" ]; then echo "$n file(s) would change"; else echo "$n file(s) changed"; fi; [ -d "$bak" ] && echo "old versions: $bak" || true
