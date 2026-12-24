#!/usr/bin/env bash
set -euo pipefail
out=$(realpath -m "$1")
mkdir -p "$out"
"${VERILATOR:-verilator-cli}" --cc --exe --build --assert -DBS_ASSERT --top-module bs_router -j 2 --Mdir "$out" "${2:-core/rtl/bs_router.sv}" "$PWD/sim/router.cpp" >"$out/build.log" 2>&1 || { tail -30 "$out/build.log"; exit 1; }
"$out/Vbs_router"
