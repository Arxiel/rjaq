#!/bin/sh
# Offline. Recompute every cell from candidate-independent peer records.
set -eu
umask 077
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    echo 'usage: sh check.sh TRUSTED_REPO [FRESH_BATCH]' >&2
    exit 2
fi
repo=$(realpath "$1")
base=$(dirname "$(realpath "$0")")
batch=$base
if [ "$#" -eq 2 ]; then batch=$(realpath "$2"); fi
tmp=$(mktemp -d "${TMPDIR:?}/peer-read.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cd "$base"
sha256sum --check --quiet SHA256SUMS
python3 -B read.py --repo "$repo" --screen "$batch/screen" --timing "$batch/timing" > "$tmp/main"
python3 -B options.py read --repo "$repo" --screen "$batch/options-screen.json" --timing "$batch/options-timing.json" > "$tmp/extra"
python3 -B matrix.py "$tmp/main" "$tmp/extra" > "$tmp/matrix"
if [ "$#" -eq 1 ]; then
    cmp matrix.tsv "$tmp/matrix"
    python3 -B matrix.py --json "$tmp/main" "$tmp/extra" | cmp matrix.json -
fi
cat "$tmp/matrix"
