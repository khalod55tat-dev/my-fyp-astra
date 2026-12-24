#!/usr/bin/env bash
# Run at root of restored package. Use a fresh output directory.
set -euo pipefail
mkdir "$1"
cp core/rtl/bs_router.sv "$1/new.sv"
(cd "$1" && patch --batch --fuzz=0 -R -o base.sv new.sv) <provenance/router.patch
test "$(sha256sum "$1/base.sv"|cut -d' ' -f1)" = "$(awk '/bs_router.sv/{print $1}' provenance/s04/profile.sha256)"
cd "$1"
yowasp-yosys -p '
read_verilog -sv base.sv
proc; memory; opt_clean; async2sync; opt_clean
rename bs_router gold
read_verilog -sv new.sv
proc; memory; opt_clean; async2sync; opt_clean
rename bs_router gate
equiv_make gold gate equiv
hierarchy -top equiv
equiv_simple -seq 2
equiv_induct -seq 2
equiv_status -assert
' >equiv.log 2>&1
for a in base new;do
 yowasp-yosys -p "read_verilog -sv $a.sv; synth_xilinx -family xcup -top bs_router -noiopad -noclkbuf -run begin:map_luts; opt_clean; stat; check -assert" >"$a.pre" 2>&1
 grep 'Found and reported 0 problems' "$a.pre"|tail -1
done
