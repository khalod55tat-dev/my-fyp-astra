#!/bin/bash
# Run in research/nmp/14 of a fresh disposable restore. Never use an existing simulator path.
set -euo pipefail
sim=$(realpath -m "${1:?unused absolute simulator path}")
test ! -e "$sim"
unset BS_L BS_D BS_BG BS_Q KV_COST KV_SLOTS KV_STORE
git clone https://github.com/CMU-SAFARI/ramulator2.git "$sim"
git -C "$sim" checkout 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
(cd ../13 && bash build.sh "$sim" && bash relink.sh "$sim")
(cd ../11 && python -B generate.py)
(cd ../12 && python -B prepare.py && python -B check_pairs.py | cmp - checks.txt)
bash run.sh "$sim"
python -B bank.py "$sim"
bash offline.sh
