set -eu
d=$(realpath "$1")
p=$(realpath "$(dirname "$0")")
sed -e 's/-bin/-mon/g' -e 's/Vbs_projection/Vbs_pins/g' -e 's/S05-direct/S05-pins/g' -e "s/arm+'.csv'/arm+'-mon.csv'/" -e '/^edge=run/,$d' "$p/check.py" >"$d/monitor.py"
for a in base mask;do
 bash sim/build.sh "$d/${a}sim" "$d/$a-mon" bs_pins >"$d/$a.mbuild" 2>&1
 python "$d/monitor.py" "$d" "$a" >"$d/$a-mon.stats"
done
