set -eu
yowasp-yosys -p '
read_verilog -sv base/core/rtl/bs_router.sv
proc; memory; opt_clean; async2sync; opt_clean
rename bs_router gold
read_verilog -sv work/split/rtl/bs_router.sv
proc; memory; opt_clean; async2sync; opt_clean
rename bs_router gate
equiv_make gold gate equiv
hierarchy -top equiv
equiv_simple -seq 2
equiv_induct -seq 2
equiv_status -assert
' >out/evidence/equiv.log 2>&1
python3 out/test/pack.py
for a in compact both;do
 yowasp-yosys -p "read_verilog -sv work/$a.sv; prep -top packtest; sat -verify -set legal 1 -prove ok 1; sat -set legal 0 -set ok 0 -show tq_tag,h" >out/evidence/$a.sat 2>&1
 grep -q 'model found:' out/evidence/$a.sat
done
