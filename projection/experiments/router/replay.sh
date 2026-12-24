#!/usr/bin/env bash
set -euo pipefail
pkg=$(cd "$(dirname "$0")" && pwd)
s04=$(realpath "$1")
s01=$(realpath "$2")
mkdir "$3"
cd "$3"
mkdir work out
cp -r "$pkg"/{test,*.patch} out/
mkdir out/evidence
echo "$(awk '/S04.zip/{print $1}' "$pkg/archives.txt")  $s04" | sha256sum -c -
unzip -q "$s04" -d base
(cd base && sha256sum -c SHA256SUMS >/dev/null && python3 restore.py "$s01")
export PYTHONDONTWRITEBYTECODE=1
python3 base/sim/cases.py base/core cases >out/evidence/cases.txt
diff -u base/logs/cases.txt out/evidence/cases.txt
for a in compact split both; do
 cp -r base/core "work/$a"
 patch -d "work/$a" -p1 --fuzz=0 <out/$a.patch
done
arms=(base compact split both d8 d32 pf1 pf2)
bash out/test/builds.sh "${arms[@]}"
python3 out/test/run.py "${arms[@]}"
python3 out/test/analyze.py >out/evidence/summary.txt
for a in "${arms[@]}"; do cmp "$pkg/evidence/$a.csv" "out/evidence/$a.csv"; done
bash out/test/integrated.sh
bash out/test/prove.sh
bash out/test/map.sh
for a in base compact split both d8 d32;do grep -q "Found and reported 0 problems" out/evidence/$a.pre; done
(cd base/core && sha256sum -c ../provenance/profile.sha256 >/dev/null)
echo "PASS. Inspect out/evidence for mapping and proof logs."
