#!/usr/bin/env bash
# Run every guide program against an Emden checkout and compare (or with --write, record) its output.
# usage: docs-src/tools/check-guides.sh [--write] [--published] /path/to/emden-checkout
# Needs `goose` (v2026.4) on PATH. The programs import the published release tag; this script
# points that import at the checkout so the programs run against the reviewed source.
# --published keeps the import as written, so Goose fetches the tag from GitHub (needs network;
# use a fresh GOOSE_HOME to prove the fetch).
set -euo pipefail
write=0
published=0
while [ "${1:-}" = "--write" ] || [ "${1:-}" = "--published" ]; do
  if [ "$1" = "--write" ]; then write=1; else published=1; fi
  shift
done
offline=--offline
if [ "$published" = 1 ]; then offline=; fi
checkout=$(cd "$1" && pwd)
here=$(cd "$(dirname "$0")/.." && pwd)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
for program in "$here"/guide/*.goose; do
  name=$(basename "$program" .goose)
  if [ "$published" = 1 ]; then cp "$program" "$scratch/$name.goose"; else sed "s|nicodes/emden@v0.3.0|$checkout|" "$program" > "$scratch/$name.goose"; fi
  (cd "$scratch" && goose run $offline --debug "$name.goose") | tr -d '\r' > "$scratch/$name.out"
  if [ "$write" = 1 ]; then cp "$scratch/$name.out" "$here/guide/$name.out"
  else cmp "$here/guide/$name.out" "$scratch/$name.out"; fi
  echo "ok $name"
done
sed 's|^import emden from "\.\.";|import emden from "nicodes/emden@v0.3.0";|' "$checkout/examples/movement.goose" | cmp - "$here/downloads/movement.goose"
echo "ok movement.goose matches the download"
