#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
if [[ -z ${VERILATOR:-} ]]; then
    if command -v verilator-cli >/dev/null; then export VERILATOR=verilator-cli; else export VERILATOR=verilator; fi
fi
sha256sum -c SHA256SUMS > /dev/null
(cd core && sha256sum -c ../provenance/profile.sha256 > /dev/null) || { echo "Run restore.py first"; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cc -std=c11 -Wall -Wextra -Werror host/test.c -o "$tmp/test"
"$tmp/test"
bash sim/ranges.sh "$tmp/range" | diff -u logs/s03/ranges.txt -
bash sim/memory.sh "$tmp/memory" | diff -u logs/s03/memory.txt -
src=core
bash targets/check.sh
source sim/files.sh
"$VERILATOR" --lint-only --assert -DBS_ASSERT --top-module bs_kv260 "${core[@]}" "${shell[@]}" rtl/bs_kv260.sv
python3 sim/cases.py core "$tmp/vectors" > "$tmp/cases.txt"
diff -u logs/cases.txt "$tmp/cases.txt"
for top in bs_projection bs_pins; do
    bash sim/build.sh core "$tmp/$top" "$top" > "$tmp/build.log" 2>&1 || { tail -40 "$tmp/build.log"; exit 1; }
    "$tmp/$top/V$top" "$tmp/vectors" boundary | tee "$tmp/$top.edge"
    test "$(grep -c "^PASS boundary " "$tmp/$top.edge")" = 20
    python3 sim/regress.py "$tmp/$top/V$top" "$tmp/vectors" | tee "$tmp/$top.txt"
    if [[ $top == bs_pins ]]; then ref=s04/pins; else ref=s04/direct; fi
    bash sim/ownership.sh "$tmp/$top/V$top" "$tmp/vectors" | tee "$tmp/host"
    diff -u "logs/$ref-host.txt" "$tmp/host"
    bash sim/smoke.sh "$tmp/$top/V$top" | tee "$tmp/smoke"
    diff -u "logs/$ref-smoke.txt" "$tmp/smoke"
    diff -u "logs/$ref.txt" "$tmp/$top.txt"
done
python3 sim/mutate.py "$tmp/bs_projection.sv"
MUTANT="$tmp/bs_projection.sv" bash sim/build.sh core "$tmp/mut" > "$tmp/mut.log" 2>&1 || { tail -40 "$tmp/mut.log"; exit 1; }
"$tmp/mut/Vbs_projection" "$tmp/vectors" mutants | diff -u logs/s04/mutants.txt -
echo 'PASS both interfaces, range oracle and five internal faults' 
