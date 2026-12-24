#!/usr/bin/env bash
set -eu
src=$(cd "$1" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
depth=${3:-16}
if [[ -z ${VERILATOR:-} ]]; then
    if command -v verilator-cli >/dev/null; then VERILATOR=verilator-cli; else VERILATOR=verilator; fi
fi
"$VERILATOR" --cc --exe --build -j 4 -Wno-fatal --Mdir "$out" --top-module bs_core \
  -GTOPK=0 -GORD=1 -GPF=0 -GOUT="$depth" "$src"/rtl/bs_{core,ctrl,frontend,planner,engine,replay,dispatch,agu,router,stream_merge,lanes,reduce}.sv "$here/bench.cpp"
