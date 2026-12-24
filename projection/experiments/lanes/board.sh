set -euo pipefail
d=$(realpath "$1")
for a in base both;do
 bash sim/build.sh "$d/$a" "$d/$a-pins" bs_pins >"$d/$a.pbuild" 2>&1
 exe="$d/$a-pins/Vbs_pins"
 python3 sim/metrics.py "$exe" "$d/vectors" "$d/$a-board.csv" >"$d/$a-board.stats"
 "$exe" "$d/vectors" boundary >"$d/$a-board.edge"
 cmp "$d/$a-board.csv" logs/s05/S05-pins.csv
 cmp "$d/$a-board.edge" logs/s05/S05-pins.edge
 echo "PASS $a board simulation"
done
