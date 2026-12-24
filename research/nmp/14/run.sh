#!/bin/bash
set -euo pipefail
sim=$(realpath "$1")
test "$(git -C "$sim" rev-parse HEAD)" = 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
for kind in kv pair;do
  cmp "$sim/$kind/test.txt" ../13/replay.txt
done
cp "$sim/smoke13.txt" replay.txt
cmp replay.txt ../13/replay.txt
python -B trial.py "$sim"
python -B check.py >summary.txt
