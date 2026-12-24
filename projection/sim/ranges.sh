#!/usr/bin/env bash
set -euo pipefail
dir=$(realpath -m "$1")
mkdir -p "$dir"
"${VERILATOR:-verilator-cli}" --cc --exe --build -j 3 --Mdir "$dir" --top-module bs_validate rtl/bs_validate.sv "$PWD/sim/ranges.cpp" > "$dir/compile.log"
python3 sim/ranges.py | "$dir/Vbs_validate"
