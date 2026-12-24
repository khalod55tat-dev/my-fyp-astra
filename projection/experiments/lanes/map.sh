#!/bin/bash
set -eu
yowasp-yosys -p "read_verilog -sv $1/rtl/bs_lanes.sv; synth_xilinx -family xcup -top bs_lanes -noiopad -noclkbuf -run begin:map_luts; opt_clean; stat; check" >"$2" 2>&1
