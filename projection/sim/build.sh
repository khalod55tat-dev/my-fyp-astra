#!/usr/bin/env bash
set -euo pipefail
src=$(realpath "$1")
out=$(realpath -m "$2")
top=${3:-bs_projection}
source sim/files.sh
if [[ -n ${MUTANT:-} ]]; then shell[2]="$MUTANT"; fi
mkdir -p "$out"
if [[ $top == bs_pins ]]; then shell+=( rtl/bs_kv260.sv sim/bs_pins.sv ); fi
cp host/bitsieve.h "$out/"
cp sim/ownership.hpp "$out/"
cp sim/edges.hpp "$out/"
sed "s/Vbs_projection/V$top/g" sim/shell.cpp > "$out/bench.cpp"
"${VERILATOR:-verilator-cli}" --cc --exe --build --assert -DBS_ASSERT -j 4 -Wno-fatal   --Mdir "$out" --top-module "$top" "${core[@]}" "${shell[@]}" sim/observe.sv "$out/bench.cpp"
