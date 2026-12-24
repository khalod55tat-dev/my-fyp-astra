#!/usr/bin/env bash
# Reconstruct S02 only in a temporary directory and verify the original failures.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/rtl"
cp rtl/bs_projection.sv "$tmp/rtl"
patch -sR -p1 -d "$tmp" <provenance/ack.patch
patch -sR -p1 -d "$tmp" <provenance/quarantine.patch
MUTANT="$tmp/rtl/bs_projection.sv" bash sim/build.sh core "$tmp/old" > "$tmp/build.log" 2>&1
for i in {1..6}; do
    echo "Case $i"
    # Use the same few_cap image as the released regression.
    rc=0
    "$tmp/old/Vbs_projection" "$1" race "$i" 2>&1 || rc=$?
    if [[ $i == 5 ]]; then test $rc -eq 0; else test $rc -eq 1; fi
done >"$tmp/before.txt"
diff -u logs/s03/before.txt "$tmp/before.txt"
echo 'PASS reproduced five original failures and stable stalled response'
