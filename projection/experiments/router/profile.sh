#!/usr/bin/env bash
set -euo pipefail
p="$PWD/experiments/router"
mkdir "$1"
out=$(realpath "$1")
cp -r core "$out/basecore"
patch --batch --fuzz=0 -p1 -R -d "$out/basecore" <provenance/router.patch
(cd "$out/basecore" && sha256sum -c -) <provenance/s04/profile.sha256
(cd core && sha256sum -c ../provenance/profile.sha256)
export FLAGS=''
bash "$p/build.sh" "$out/basecore" "$out/base-obj" >"$out/base.build" 2>&1
bash "$p/build.sh" core "$out/new-obj" >"$out/new.build" 2>&1
python3 -B sim/cases.py core "$out/cases" >"$out/cases.txt"
diff -u logs/cases.txt "$out/cases.txt"
cd "$out"
python3 "$p/profile.py" |tee stats.txt
