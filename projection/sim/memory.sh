#!/usr/bin/env bash
set -euo pipefail
dir=$(realpath -m "$1")
mkdir -p "$dir"
"${VERILATOR:-verilator-cli}" --cc --exe --build -j 3 --Mdir "$dir" --top-module bs_scratch rtl/bs_scratch.sv "$PWD/sim/memory.cpp" > "$dir/compile.log"
"$dir/Vbs_scratch"
