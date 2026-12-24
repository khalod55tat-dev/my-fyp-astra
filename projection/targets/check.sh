#!/usr/bin/env bash
# Run at package root. Fail if the shared source set diverges from the bench.
set -euo pipefail
src=core
source sim/files.sh
printf '%s\n' "${core[@]}" "${shell[@]}" | diff -u targets/projection.f -
printf '%s\n' "${core[@]}" "${shell[@]}" rtl/bs_kv260.sv | diff -u targets/kv260.f -
for top in projection kv260; do
    "${VERILATOR:-verilator-cli}" --lint-only --top-module "bs_$top" -f "targets/$top.f"
done
echo 'PASS shared synthesis lists and lint without test defines'
