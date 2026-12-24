#!/usr/bin/env bash
set -euo pipefail
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cc -std=c11 -Wall -Wextra -Werror host/relocate_test.c -o "$d/test"
"$d/test" smoke/{D4,N30,N40}/sp.bin
python3 -B fpga/bd_wrapper.py "$d/bs_bd.v"
cmp "$d/bs_bd.v" fpga/bs_bd.v
tclsh targets/preflight.tcl
"${VERILATOR:-verilator-cli}" --lint-only -f targets/kv260.f fpga/bs_bd.v --top-module bs_bd
bash sim/router.sh "$d/router"
"${VERILATOR:-verilator-cli}" --binary --timing --assert -DBS_ASSERT -j 3 --top-module tag_smoke --Mdir "$d/sv" -f targets/projection.f sim/tag_smoke.sv >"$d/compile.log" 2>&1 || { tail -20 "$d/compile.log"; exit 1; }
"$d/sv/Vtag_smoke"
