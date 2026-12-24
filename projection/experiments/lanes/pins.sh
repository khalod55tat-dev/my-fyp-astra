set -eu
for a in base ce;do
 yowasp-yosys -p "read_verilog -sv $1/$a/rtl/bs_lanes.sv; synth_xilinx -family xcup -top bs_lanes -noiopad -noclkbuf -run begin:map_luts; opt_clean; dump t:RAMB18E2" > "$1/$a.detail" 2>&1
 grep -E 'cell .*RAMB18E2|connect .*ENARDEN|connect .*ENBWREN|parameter .*READ_WIDTH_[AB] ' "$1/$a.detail" > "$1/$a.pins"
done
