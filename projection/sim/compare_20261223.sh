#!/usr/bin/env bash
# Start at restored S06 root. Only build in a fresh destination.
set -euo pipefail
mkdir "$1"
d=$(realpath "$1")
(cd core && sha256sum --quiet -c ../provenance/profile.sha256)
cp -r core "$d/S05"
patch -p1 -R --fuzz=0 --batch -d "$d/S05" <provenance/lanes_20261223.patch
cp -r "$d/S05" "$d/S04"
patch -p1 -R --fuzz=0 --batch -d "$d/S04" <provenance/router.patch
(cd "$d/S04" && sha256sum --quiet -c -) <provenance/s04/profile.sha256
(cd "$d/S05" && sha256sum --quiet -c -) <provenance/s05/profile.sha256
python3 -B sim/cases.py core "$d/vectors" >"$d/cases.txt"
cmp logs/cases.txt "$d/cases.txt"
python3 -B sim/extreme_20261223.py "$d/extreme" >"$d/extreme.log"
for rev in S05 new S04;do
 src="$d/$rev"; if [[ $rev == new ]];then src=core;fi
 for tag in direct pins;do
  top=bs_projection
  if [[ $tag == pins ]];then top=bs_pins;fi
  p="$d/$rev-$tag"; exe="$p/V$top"
  bash sim/build.sh "$src" "$p" "$top" >"$p.build" 2>&1 || { tail -20 "$p.build";exit 1; }
  bash sim/measure_20261223.sh "$exe" "$d/vectors" "$d/extreme" "$p"
  for ext in csv edge smoke host faults extreme;do
    cmp "$p.$ext" "$d/S05-$tag.$ext"
    cmp "$p.$ext" "logs/s06/$rev-$tag.$ext"
  done
  echo "PASS $rev $tag"
 done
done
