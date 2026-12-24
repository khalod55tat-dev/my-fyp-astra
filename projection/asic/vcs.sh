#!/usr/bin/env bash
# Start in the restored package. Use an empty, separate build location.
set -euo pipefail
top=${2:-tag_smoke}
case "$top" in tag_smoke|lane_20261223) ;; *) echo 'Choose tag_smoke or lane_20261223';exit 2;; esac
root=$PWD
mkdir "$1"
while read -r file; do printf '%s/%s\n' "$root" "$file"; done <targets/projection.f >"$1/shared.f"
cd "$1"
"${VCS:-vcs}" -full64 -sverilog -timescale=1ns/1ps +define+BS_ASSERT -f shared.f "$root/sim/$top.sv" -top "$top" -o simv
./simv
