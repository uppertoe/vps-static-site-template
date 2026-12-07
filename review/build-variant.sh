#!/usr/bin/env bash
# build-variant.sh REPO REF READERS OUT: clone REF, add signed_in + emergency
# sections to the example site, set readers (none|staff|members|<raw>), run
# make access and a production build into OUT/site; copy the access outputs.
set -euo pipefail
repo=$1 ref=$2 readers=$3 out=$4
rm -rf "$out"; mkdir -p "$out"
git clone -q "$repo" "$out/src"; cd "$out/src"; git checkout -q "$ref"
bash testdata/add-signed-in-section.sh >/dev/null
bash testdata/add-emergency-section.sh >/dev/null
[[ $readers == none ]] || printf '\nreaders: %s\n' "$readers" >> site.yaml
python3 scripts/site.py access >/dev/null
git status --porcelain > "$out/access-changes.txt"
make --no-print-directory check CHECK_DIR="$out/site" HUGO="$HUGO" > "$out/check.log" 2>&1 && echo "check ok" || echo "check FAILED"
