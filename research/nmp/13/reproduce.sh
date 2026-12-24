#!/bin/bash
# Fresh disposable restored directory research/nmp/13. Absolute non-existent build path.
set -euo pipefail
sim=$(realpath -m "${1:?unused path}")
test ! -e "$sim"
unset BS_L BS_D BS_BG BS_Q KV_STORE KV_COST KV_SLOTS
git clone https://github.com/CMU-SAFARI/ramulator2.git "$sim"
git -C "$sim" checkout 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
bash build.sh "$sim"
cp "$sim/smoke13.txt" replay.txt
bash relink.sh "$sim"
(cd ../11 && python -B generate.py)
(cd ../12 && python -B prepare.py)
python -B jobs.py "$sim" pilot full
python -B extra.py "$sim"
python -B follow.py "$sim"
python -B isolate.py "$sim"
python -B validate_fixed.py "$sim"
python -B precision.py "$sim"
python -B audit.py "$sim" >verification.txt
python -B report.py >summary.txt
python -B update_diagrams.py
sha256sum -c SHA256SUMS
