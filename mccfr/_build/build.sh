#!/usr/bin/env bash
# Build the mccfr atlas into mccfr/{atlas.html,data.json}, from a checkout of krukah/mccfr.
# Usage: mccfr/_build/build.sh [path to mccfr, default ../mccfr]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
site="$(cd "$here/../.." && pwd)"
mccfr="$(cd "${1:-$site/../mccfr}" && pwd)"
out="$site/mccfr"
mkdir -p "$out"
raw="$(mktemp)"
trap 'rm -f "$raw"' EXIT
(cd "$mccfr" && lake build Mccfr && lake env lean "$here/Extract.lean") | grep "^\[" > "$raw"  # linters may print warnings around the JSON
python3 "$here/build.py" "$mccfr" "$raw" "$out/data.json"
# index.html is a page body for the artifact host, which adds the document shell; a plain host needs it here.
# The site's skin (krukah.html) swaps the fonts for IBM Plex and the palettes for its cyanotype.
plex='https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:ital,wght@0,400;0,500;0,600;0,700;1,400\&family=IBM+Plex+Serif:ital,wght@0,400;0,500;0,600;0,700;1,400\&display=swap'
{
  printf '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n'
  printf '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
  sed "s#https://fonts.googleapis.com/css2?[^\"]*#$plex#" "$here/index.html"
  cat "$here/krukah.html"
} > "$out/atlas.html"
echo "wrote $out/atlas.html and $out/data.json"
