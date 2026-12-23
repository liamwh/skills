#!/usr/bin/env bash
# Rebuilds the two embedded font files in src/assets (Latin and Latin Extended-A), limited to the
# widths and weights the dashboard uses, so the built report stays under 500 kB. Needs uv.
set -euo pipefail
cd "$(dirname "$0")/.."
source_dir=node_modules/@fontsource-variable/archivo/files
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
subset() { # source-part unicode-ranges output
  uv run --quiet --with 'fonttools[woff]' fonttools varLib.instancer "$source_dir/archivo-$1-wdth-normal.woff2" wdth=72:100 wght=400:750 -o "$tmp/$1.ttf" >/dev/null
  uv run --quiet --with 'fonttools[woff]' pyftsubset "$tmp/$1.ttf" --flavor=woff2 --layout-features='kern,liga,tnum,calt' --unicodes="$2" --output-file="src/assets/$3"
}
subset latin 'U+0000-00FF,U+2000-206F,U+20AC,U+2122,U+2190-2193,U+2212' archivo-latin.woff2
subset latin-ext 'U+0100-017F,U+0218-021B' archivo-latin-ext.woff2
cp node_modules/@fontsource-variable/archivo/LICENSE src/assets/Archivo-LICENSE.txt
wc -c src/assets/*.woff2
