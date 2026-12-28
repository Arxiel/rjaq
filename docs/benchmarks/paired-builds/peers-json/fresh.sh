#!/bin/sh
# Optional fresh run, with one CPU already reserved and locked by the caller.
set -eu
umask 077
if [ "$#" -ne 3 ]; then
    echo 'usage: sh fresh.sh TRUSTED_REPO PRIVATE_PATH_MAP NEW_DIRECTORY' >&2
    exit 2
fi
repo=$(realpath "$1")
paths=$(realpath "$2")
batch=$(realpath -m "$3")
test -d "$TMPDIR"
cd "$(dirname "$(realpath "$0")")"
sha256sum --check --quiet SHA256SUMS
mkdir "$batch"
python3 -B run.py --repo "$repo" --paths "$paths" --stage screen --out "$batch/screen"
python3 -B run.py --repo "$repo" --paths "$paths" --stage timing --screen "$batch/screen" --out "$batch/timing"
python3 -B options.py screen --repo "$repo" --paths "$paths" --screen "$batch/options-screen.json"
python3 -B options.py timing --repo "$repo" --paths "$paths" --screen "$batch/options-screen.json" --timing "$batch/options-timing.json"
sh check.sh "$repo" "$batch" > "$batch/matrix.tsv"
