#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
b=$(mktemp -d)
trap 'rm -rf "$b"' EXIT
iverilog -g2012 -s tb_matrix -Ptb_matrix.ZERO_ELIDE="${ZERO_ELIDE:-0}" -Ptb_matrix.REUSE_X="${REUSE_X:-1}" -Ptb_matrix.OUT="${OUT:-16}" -I sim/*run12*/sv -o "$b/m" rtl/*.sv sim/astra/tb_matrix.sv 2>"$b/build" || { tail -30 "$b/build"; exit 1; }
if [ "$#" = 0 ]; then set -- syn_m1_d256 syn_m0_th2_promo syn_m3_d256 syn_worst_d512 real_L0_qkv_N30 real_L13_o_N35 real_L27_down_S25; fi
for c in "$@"; do
  d=(sim/*run8*/vectors/"$c")
  e=(sim/*run20*/vectors/run8/"$c")
  if [[ "$c" == generated/* ]]; then d=("work/astra/${c#generated/}"); e=("${d[0]}"); fi
  if [ -d "sim/2026-12-12_run20_rtl_replay/vectors/shift/${c#shift/}" ] && [[ "$c" == shift/* ]]; then d=(sim/*run20*/vectors/"$c"); e=("${d[0]}"); fi
  vvp -n "$b/m" "+CASE=${d[0]}" "+EXP=${e[0]}" "+SEED=${SEED:-1}" "+PY=${PY:-100}" "+ERR=${ERR:-0}" "+PAR=${PAR:-90}" "+PRV=${PRV:-95}" "+LMIN=${LMIN:-40}" "+LMAX=${LMAX:-160}" >"$b/log" || { tail -10 "$b/log"; exit 1; }
  grep '^PASS ' "$b/log"
done
