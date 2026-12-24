#!/usr/bin/env bash
# Execute from the restored package root. Outputs stay in a new directory.
set -euo pipefail
out=$(realpath -m "$1")
mkdir "$out"
(cd core && sha256sum -c ../provenance/profile.sha256)
for variant in raw idx; do cp -r core "$out/$variant"; done
patch --fuzz=0 -R -d "$out/raw" -p1 <provenance/router.patch
patch -R -d "$out/raw" -p1 <provenance/widths.patch
(cd "$out/raw" && sha256sum -c -) <provenance/upstream.sha256
patch -d "$out/idx" -p1 <provenance/idx24.patch
python3 -B sim/cases.py "$out/raw" "$out/vec" >"$out/cases.txt"
for variant in raw core idx; do
    src="$out/$variant"
    if [[ $variant == core ]]; then src=core; fi
    bash sim/build.sh "$src" "$out/build-$variant" >"$out/$variant.build" 2>&1
    python3 sim/regress.py "$out/build-$variant/Vbs_projection" "$out/vec" >"$out/$variant.txt"
    diff -u logs/s04/direct.txt "$out/$variant.txt"
    bash sim/ownership.sh "$out/build-$variant/Vbs_projection" "$out/vec" | diff -u logs/s04/direct-host.txt -
    bash sim/smoke.sh "$out/build-$variant/Vbs_projection" | diff -u logs/s04/direct-smoke.txt -
    if [[ $variant != raw ]]; then bash experiments/map.sh "$src" "$out/$variant.pre"; fi
done
mkdir "$out/evidence"
cp -r experiments/test "$out/"
here=$PWD
(cd "$out" && bash "$here/experiments/banks.sh")
