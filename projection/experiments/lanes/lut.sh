set -eu
for a in base share ce both;do
 yowasp-yosys -p "read_verilog -sv $1/$a/rtl/bs_lanes.sv; synth_xilinx -family xcup -top bs_lanes -noiopad -noclkbuf; stat; check" > "$1/$a.lut" 2>&1
done
