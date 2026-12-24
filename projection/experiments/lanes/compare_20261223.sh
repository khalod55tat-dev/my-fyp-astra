#!/usr/bin/env bash
set -euo pipefail
mkdir "$1"
d=$(realpath "$1")
(cd core && sha256sum --quiet -c ../provenance/profile.sha256)
cp core/rtl/bs_lanes.sv "$d/candidate.sv"
(cd "$d";patch --batch --fuzz=0 -R -o s05.sv candidate.sv) <provenance/lanes_20261223.patch
test "$(sha256sum "$d/s05.sv"|cut -d' ' -f1)" = "$(awk '/bs_lanes.sv/{print $1}' provenance/s05/profile.sha256)"
python3 experiments/lanes/proof_20261223.py "$d"
cd "$d"
for name in s05 candidate;do
 yowasp-yosys -p "read_verilog -sv $name.sv; synth_xilinx -family xcup -top bs_lanes -noiopad -noclkbuf -run begin:map_luts; opt_clean; stat; check -assert" >"$name.pre" 2>&1
 grep -q 'End of script' "$name.pre"
 grep 'Found and reported 0 problems' "$name.pre"|tail -1
done
