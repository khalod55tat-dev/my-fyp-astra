set -eu
d=$1
for a in lhs rhs;do
 sed -e 's/output ok/output [23:0] ok/' -e "s/assign ok=.*/assign ok=$a;/" "$d/proof.sv" > "$d/$a.sv"
 yowasp-yosys -p "read_verilog -sv $d/$a.sv; synth -top compare -noabc; stat; ltp -noff" >"$d/$a.depth"
 grep -A10 'Longest topological' "$d/$a.depth"
done
