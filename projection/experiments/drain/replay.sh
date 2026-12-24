#!/usr/bin/env bash
set -euo pipefail
# Run from extracted report root. Rebuild only in a new directory.
kit=$PWD
src=$(realpath "$1")
mkdir replay
cd replay
mkdir -p base/rtl base/model/golden evidence build
cp -r "$kit/test" .
cp "$kit/evidence/kit_reference.csv" evidence/
while read -r sha path; do cp "$src/$path" "base/$path"; done < "$kit/pinned.sha256"
(cd base && sha256sum -c "$kit/pinned.sha256")
for i in idx24 narrow indexed; do
 cp -r base "$i"
 patchname=$i
 if [ "$i" = narrow ]; then patchname=lanes; fi
 (cd "$i" && patch -p1 < "$kit/$patchname.patch")
done
cp -r narrow neg
sed -i 's/AW = 22/AW = 21/' neg/rtl/bs_lanes.sv
python3 test/activity.py
for i in base idx24 narrow indexed neg mon; do
 bash test/build.sh "$i" "build/$i" > "build/$i.log" 2>&1
done
python3 test/cases.py base cases >evidence/cases.txt
python3 test/run.py base idx24 narrow indexed
ulimit -c 0
if build/neg/Vbs_core cases/ext_allhi 1 16 >evidence/negative.txt 2>&1; then exit 1; fi
python3 test/count.py >evidence/activity.csv
bash "$kit/banks.sh"
for i in base idx24 narrow indexed; do bash "$kit/map.sh" "$i" "evidence/$i.pre"; done
python3 test/audit.py
cmp evidence/base.csv "$kit/evidence/base.csv"
cmp evidence/activity.csv "$kit/evidence/activity.csv"
