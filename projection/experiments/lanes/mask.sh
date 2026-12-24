set -euo pipefail
p=$(realpath "$(dirname "$0")")
d=$(realpath "$1")
for x in '' sim;do
 cp -r "$d/both$x" "$d/mask$x"
 sed -i 's/assign rr_data = yval\[rr_pq\] ?/assign rr_data = (rr_q \&\& yval[rr_pq]) ?/' "$d/mask$x/rtl/bs_lanes.sv"
done
diff -u --label a/rtl/bs_lanes.sv --label b/rtl/bs_lanes.sv "$d/base/rtl/bs_lanes.sv" "$d/mask/rtl/bs_lanes.sv" >"$d/mask.patch" || test $? = 1
bash sim/build.sh "$d/masksim" "$d/mask-bin" >"$d/mask.build" 2>&1
python "$p/check.py" "$d" mask | tee "$d/mask.stats"
bash "$p/map.sh" "$d/mask" "$d/mask.map"
