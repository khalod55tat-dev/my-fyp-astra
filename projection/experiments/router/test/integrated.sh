set -eu
cd base
for arm in base compact split both; do
 src=core; flags=""
 if [[ $arm != base ]]; then src=../work/$arm; fi
 if [[ $arm == compact || $arm == both ]]; then  flags="-DBS_PROJECTION_TAGS"; fi
 source sim/files.sh
 dst=$(realpath -m ../work/int-$arm)
 mkdir -p "$dst"
 cp host/bitsieve.h sim/ownership.hpp sim/shell.cpp "$dst"
 "${VERILATOR:-verilator-cli}" --cc --exe --build --assert -DBS_ASSERT $flags -j 3 -Wno-fatal --Mdir "$dst" --top-module bs_projection "${core[@]}" "${shell[@]}" sim/observe.sv "$dst/shell.cpp" >"$dst/log" 2>&1
 exe=$dst/Vbs_projection
 python sim/regress.py "$exe" ../cases >../out/evidence/$arm.int
 bash sim/ownership.sh "$exe" ../cases >../out/evidence/$arm.host
 bash sim/smoke.sh "$exe" >../out/evidence/$arm.smoke
 for pair in int:txt host:host.txt smoke:smoke.txt; do
 ref=${pair#*:}; ref=${ref/txt/txt}
 if [[ $ref == txt ]]; then ref=direct.txt; else ref=direct-$ref; fi
 diff -u logs/s04/$ref ../out/evidence/$arm.${pair%:*}
 done
done
