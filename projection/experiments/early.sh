#!/usr/bin/env bash
# Reverse only the ACK fix in a temporary copy of the wrapper.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/rtl"
cp rtl/bs_projection.sv "$tmp/rtl"
patch -sR -p1 -d "$tmp" <provenance/ack.patch
MUTANT="$tmp/rtl/bs_projection.sv" bash sim/build.sh core "$tmp/old" > "$tmp/build.log" 2>&1
for i in 0 1 2; do
    echo "order=$i"
    rc=0
    "$tmp/old/Vbs_projection" "$1" early "$i" 2>&1 || rc=$?
    test $rc -eq 1
done >"$tmp/before.txt"
diff -u logs/s04/before.txt "$tmp/before.txt"
echo 'PASS reproduced all three lost-completion cases on the previous controller'
