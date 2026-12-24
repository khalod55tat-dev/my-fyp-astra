#!/usr/bin/env bash
set -euo pipefail
mkdir "$1"
d=$(realpath "$1")
python3 -B fpga/bd_wrapper.py "$d/bs_bd.v"
cmp fpga/bs_bd.v "$d/bs_bd.v"
python3 -B sim/smoke.py "$d/smoke"
diff -qr smoke "$d/smoke"
sed 's/bs_kv260 board(/bs_bd board(/' sim/bs_pins.sv >"$d/bs_pins.sv"
sed -e '/^int main(/,$d' -e 's/Vbs_projection/Vbs_pins/g' sim/shell.cpp >"$d/bench.cpp"
cat sim/image_20261223.cpp >>"$d/bench.cpp"
cp host/*.h sim/*.hpp "$d/"
cc -std=c11 -Wall -Wextra -Werror -fsyntax-only -x c host/image_20261223.h
"${VERILATOR:-verilator-cli}" --cc --exe --build --assert -DBS_ASSERT -j 4 --Mdir "$d" --top-module bs_pins -f targets/kv260.f "$d/bs_bd.v" "$d/bs_pins.sv" sim/observe.sv sim/reset_20261223.sv "$d/bench.cpp" >"$d/build.log" 2>&1 || { tail -20 "$d/build.log";exit 1; }
"$d/Vbs_pins" "$d/smoke"
