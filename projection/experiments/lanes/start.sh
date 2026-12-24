set -eu
p=$(realpath "$(dirname "$0")")
mkdir "$1"
d=$(realpath "$1")
(cd core && sha256sum --quiet -c ../provenance/profile.sha256)
python3 "$p/prepare.py" "$d"
python3 -B sim/cases.py core "$d/vectors" >"$d/cases.txt"
cmp "$d/cases.txt" logs/cases.txt
for a in base ce share both;do
 bash sim/build.sh "$d/${a}sim" "$d/$a-bin" >"$d/$a.build" 2>&1 || { tail -30 "$d/$a.build";exit 1; }
 echo built $a
done
