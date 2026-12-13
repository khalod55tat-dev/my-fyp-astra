#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
b=$(mktemp -d)
trap 'rm -rf "$b"' EXIT
for top in tb_final tb_boundary tb_refine; do
  iverilog -g2012 -s "$top" -o "$b/m" rtl/*.sv "sim/astra/$top.sv" 2>"$b/log" || { tail -30 "$b/log"; exit 1; }
  vvp -n "$b/m" >"$b/out" || { cat "$b/out"; exit 1; }
  grep '^PASS ' "$b/out"
done
PY=35 SEED=4 PAR=50 PRV=65 LMIN=20 LMAX=300 bash sim/astra/matrix.sh shift/syn_m1_d256
ERR=1 bash sim/astra/matrix.sh syn_m1_d256
bash sim/astra/matrix.sh real_L0_qkv_N30
