#!/usr/bin/env bash
set -eu
src=$(cd "$1" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
depth=${3:-16}
"${VERILATOR:-verilator-cli}" --cc --exe --build -j 3 --assert -DBS_ASSERT ${FLAGS:-} -Wno-fatal --Mdir "$out" --top-module bs_core \
  -GS=4 -GAW=40 -GTOPK=0 -GORD=1 -GPF=${4:-0} -GOUT="$depth" "$src"/rtl/bs_{core,ctrl,frontend,planner,engine,replay,dispatch,agu,router,stream_merge,lanes,reduce}.sv "$here/bench.cpp"
