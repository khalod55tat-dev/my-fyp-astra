#!/usr/bin/env bash
set -euo pipefail
dst=$(realpath -m "$1")
mkdir -p "$dst"
tmp=$(mktemp -d ackcheck.XXXXXXXX)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/rtl"
cp rtl/bs_projection.sv "$tmp/rtl"
patch -sR -p1 -d "$tmp" <provenance/ack.patch
for v in current original; do
    src=rtl/bs_projection.sv
    if [[ $v == original ]];then src="$tmp/$src";fi
    python3 formal/ack.py "$src" >"$tmp/model.sv"
    args="read_verilog -sv $tmp/model.sv; prep -top ack_check; async2sync; opt; check -assert; sat -seq 12 -set rst_n 1 -set-at 1 rst_n 0 -show-inputs -show-outputs -prove bad 0"
    yowasp-yosys -p "$args" >"$dst/$v.log" 2>&1
done
grep -F 'SAT proof finished - model found: FAIL!' "$dst/original.log"
grep -F 'SAT proof finished - no model found: SUCCESS!' "$dst/current.log"
echo 'PASS detected prior counterexample and verified 12-step repaired write control'
python3 formal/ack.py rtl/bs_projection.sv >"$tmp/model.sv"
yowasp-yosys -p "read_verilog -sv $tmp/model.sv; prep -top ack_check; async2sync; opt; check -assert; sat -tempinduct -maxsteps 8 -set rst_n 1 -set-at 1 rst_n 0 -prove bad 0 -verify" >"$dst/induction.log" 2>&1
grep 'Induction step proven' "$dst/induction.log"
# A non-vacuity witness. AW on step two, W on step five, ACK on step six.
yowasp-yosys -p "read_verilog -sv $tmp/model.sv; prep -top ack_check; async2sync; opt; sat -seq 6 -set rst_n 1 -set-at 1 rst_n 0 -set s_awvalid 0 -set-at 2 s_awvalid 1 -set s_wvalid 0 -set-at 5 s_wvalid 1 -set-at 6 matched 1 -set-at 6 bad 0 -show-inputs -show-outputs" >"$dst/witness.log" 2>&1
grep 'SAT solving finished - model found' "$dst/witness.log"
