#!/usr/bin/env bash
# Exercise the generated module-reference wrapper with the exact pins bench.
# Arg 1 is a new build directory. Arg 2, if supplied, must be golden cases
# generated from this profile by sim/cases.py. Omit to regenerate.
set -euo pipefail
mkdir "$1"
out=$(realpath "$1")
(cd core && sha256sum --quiet -c ../provenance/profile.sha256)
python3 -B fpga/bd_wrapper.py "$out/bs_bd.v"
cmp fpga/bs_bd.v "$out/bs_bd.v"
grep -q 'bs_kv260 board(' sim/bs_pins.sv
sed 's/bs_kv260 board(/bs_bd board(/' sim/bs_pins.sv >"$out/bs_pins.sv"
sed 's@rtl/bs_kv260.sv sim/bs_pins.sv@rtl/bs_kv260.sv fpga/bs_bd.v "$out/bs_pins.sv"@' sim/build.sh >"$out/build.sh"
bash "$out/build.sh" core "$out" bs_pins >"$out/build.log" 2>&1 || { tail -20 "$out/build.log"; exit 1; }
vectors=${2:-"$out/vectors"}
if [[ $# == 1 ]]; then python3 -B sim/cases.py core "$vectors" | diff -u logs/cases.txt -; fi
exe="$out/Vbs_pins"
"$exe" "$vectors" boundary >"$out/boundary.txt"
test "$(grep -c '^PASS boundary ' "$out/boundary.txt")" = 20
python3 sim/regress.py "$exe" "$vectors" >"$out/regress.txt"
bash sim/ownership.sh "$exe" "$vectors" >"$out/host.txt"
bash sim/smoke.sh "$exe" >"$out/smoke.txt"
cmp logs/s04/pins.txt "$out/regress.txt"
cmp logs/s04/pins-host.txt "$out/host.txt"
cmp logs/s04/pins-smoke.txt "$out/smoke.txt"
echo 'PASS generated bs_bd -> bs_kv260 -> bs_projection regress, host, smoke and boundary'
