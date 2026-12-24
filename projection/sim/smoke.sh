#!/usr/bin/env bash
# Run from the package root with a previously built test executable.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B sim/smoke.py "$tmp"
diff -qr smoke "$tmp"
for policy in D4 N30 N40; do
    for seed in 1 3 7; do "$1" "$tmp" "$policy" "$seed"; done
done
