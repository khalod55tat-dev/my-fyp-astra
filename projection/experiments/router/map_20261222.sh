#!/usr/bin/env bash
# First run structural.sh OUT. Use the same two isolated sources.
set -euo pipefail
for arm in base new; do
    profile=provenance/profile.sha256
    if [[ $arm == base ]]; then profile=provenance/s04/profile.sha256; fi
    test "$(sha256sum "$1/$arm.sv" | cut -d' ' -f1)" = "$(awk '/bs_router.sv/{print $1}' "$profile")"
    (cd "$1" && yowasp-yosys -p "read_verilog -sv $arm.sv; synth_xilinx -family xcup -top bs_router -noiopad -noclkbuf; stat; check -assert" >"$arm.mapped" 2>&1)
    grep -q "^End of script" "$1/$arm.mapped" || { echo "INCOMPLETE $arm mapping, do not use partial report" >&2; exit 1; }
    tail -40 "$1/$arm.mapped"
done
