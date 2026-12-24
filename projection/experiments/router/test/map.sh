set -eu
for arm in base compact d8 d32 split both; do
 d=16; src=base/core; flags=""
 case $arm in split) src=work/split;; compact|both) src=work/$arm; flags=-DBS_PROJECTION_TAGS;; d8) d=8;; d32) d=32;; esac
 yowasp-yosys -p "read_verilog -sv $flags $src/rtl/bs_router.sv; chparam -set OUT $d bs_router; synth_xilinx -family xcup -top bs_router -noiopad -noclkbuf -run begin:map_luts; opt_clean; stat; check" >out/evidence/$arm.pre 2>&1
done
