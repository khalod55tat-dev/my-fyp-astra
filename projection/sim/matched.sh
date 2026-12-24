#!/usr/bin/env bash
# Run at restored Candidate root. Both integrated tops use identical test harnesses.
set -euo pipefail
mkdir "$1"
dest=$(realpath "$1")
(cd core && sha256sum --quiet -c ../provenance/profile.sha256)
cp -r core "$dest/base"
patch -p1 -R --batch --fuzz=0 -d "$dest/base" <provenance/lanes_20261223.patch
(cd "$dest/base" && sha256sum --quiet -c -) <provenance/s05/profile.sha256
python3 -B sim/cases.py core "$dest/vectors" >"$dest/cases.txt"
cmp "$dest/cases.txt" logs/cases.txt
for top in bs_projection bs_pins; do
    for rev in S05 Candidate; do
        src=core
        if [[ $rev == S05 ]]; then src="$dest/base"; fi
        prefix="$dest/$rev-$top"
        bash sim/build.sh "$src" "$prefix" "$top" >"$prefix.build" 2>&1
        exe="$prefix/V$top"
        "$exe" "$dest/vectors" boundary >"$prefix.edge"
        test "$(grep -c '^PASS boundary ' "$prefix.edge")" = 20
        python3 sim/metrics.py "$exe" "$dest/vectors" "$prefix.csv"
    done
    for ext in edge csv; do cmp "$dest/S05-$top.$ext" "$dest/Candidate-$top.$ext"; done
    echo "PASS $top boundary and metrics agree"
done
