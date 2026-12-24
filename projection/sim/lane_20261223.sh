#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
mkdir "$1"
d=$(realpath "$1")
cp core/rtl/bs_lanes.sv "$d/new.sv"
(cd "$d"; patch --batch --fuzz=0 -R -o base.sv new.sv) <provenance/lanes_20261223.patch
test "$(sha256sum "$d/base.sv"|cut -d' ' -f1)" = "$(awk '/bs_lanes.sv/{print $1}' provenance/s05/profile.sha256)"
sed "s/{4{neg}}/4'b0000/" "$d/new.sv" >"$d/broken.sv"
for a in base new broken;do
 "${VERILATOR:-verilator-cli}" --binary --timing --assert -DBS_ASSERT -j 3 --top-module lane_20261223 --Mdir "$d/$a" "$d/$a.sv" sim/lane_20261223.sv >"$d/$a.build" 2>&1 || { tail -20 "$d/$a.build";exit 1; }
 if [[ $a == broken ]];then
  if "$d/$a/Vlane_20261223" >"$d/$a.log" 2>&1;then exit 1;fi
  grep 'lane arithmetic' "$d/$a.log"
  echo 'PASS dropped carry detected by lane assertion'
 else
  "$d/$a/Vlane_20261223" | tee "$d/$a.log"
  grep -q '^PASS 262144' "$d/$a.log"
 fi
done
