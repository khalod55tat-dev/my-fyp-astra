#!/usr/bin/env bash
# Run from research/nmp/02 in a disposable copy. No hardware tools are used.
set -euo pipefail
sim=$(realpath -m "${1:?fresh path to build Ramulator}")
test ! -e "$sim"
unset BS_L BS_D BS_BG
git clone https://github.com/CMU-SAFARI/ramulator2.git "$sim"
git -C "$sim" checkout 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
unzip -q ../01/BitSieve_Ramulator.zip -d "$sim"
git -C "$sim" apply drain.patch
python -B install.py "$sim"
(
 cd "$sim"
 cmake -S . -B build -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DPython_EXECUTABLE="$(which python)" -DPython_INCLUDE_DIR="$(python -c "import sysconfig;print(sysconfig.get_path('include'))")"
 cmake --build build -j6 --target _ramulator
 bash smoke.sh > final.txt
 cmp results.txt final.txt
)
cmp replay.txt "$sim/final.txt"
python -B generate.py
python -B run.py "$sim"
python -B analyze.py
sha256sum -c SHA256SUMS
