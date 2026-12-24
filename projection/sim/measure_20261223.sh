#!/usr/bin/env bash
set -euo pipefail
exe=$1;v=$2;extra=$3;p=$4
python3 sim/metrics.py "$exe" "$v" "$p.csv" |tee "$p.stats"
"$exe" "$v" boundary >"$p.edge"
bash sim/smoke.sh "$exe" >"$p.smoke"
bash sim/ownership.sh "$exe" "$v" >"$p.host"
{
 "$exe" "$v" faults
 "$exe" "$v" chain $(cut -d, -f1 "$p.csv" |tail -n+2 |uniq)
 for i in {1..6};do "$exe" "$v" race "$i";done
 "$exe" "$v" driver
} >"$p.faults"
bash sim/extreme_run_20261223.sh "$exe" "$extra" "$v" >"$p.extreme"
