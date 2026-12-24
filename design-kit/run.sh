#!/usr/bin/env bash
# Pass a checkout of my-fyp and optionally the run 09 directory.
set -euo pipefail
src=$(cd "$1" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$here/replay"
(cd "$src" && sha256sum --check "$here/sources.sha256")
for depth in 8 16; do
    bash "$here/test/build.sh" "$src" "$tmp/build$depth" "$depth" >"$here/replay/build$depth.log" 2>&1 || { tail -30 "$here/replay/build$depth.log"; exit 1; }
done
python3 "$here/test/cases.py" "$src" "$tmp/vectors" | tee "$here/replay/cases.txt"
python3 "$here/test/sweep.py" "$tmp" >"$here/replay/rtl.csv"
if [[ $# -ge 2 ]]; then
    (cd "$2" && sha256sum --check "$here/traces.sha256")
    python3 "$here/test/trace.py" "$src" "$2" >"$here/replay/trace.csv"
fi
python3 "$here/test/summary.py" "$here/replay" | tee "$here/replay/summary.txt"
