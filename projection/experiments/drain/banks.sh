#!/bin/bash
set -eu
yowasp-yosys -p "read_verilog -sv test/banks.sv; prep -top miter -flatten; sat -verify -prove mismatch 0" > evidence/proof.log
for i in 0 1 2; do
 yowasp-yosys -p "read_verilog -sv test/banks.sv; chparam -set DIRECT $((i>0)) -set FAST $((i==2)) steering; synth -top steering -noabc; stat; ltp" >evidence/bank$i.log
done
