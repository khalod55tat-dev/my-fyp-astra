#!/usr/bin/env bash
# From research/nmp/06 in a disposable restored tree.
set -euo pipefail
sim=$(realpath -m "${1:?fresh path to build Ramulator}")
test ! -e "$sim"
unset BS_L BS_D BS_BG BS_Q
git clone https://github.com/CMU-SAFARI/ramulator2.git "$sim"
git -C "$sim" checkout 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
unzip -q ../01/BitSieve_Ramulator.zip -d "$sim"
git -C "$sim" apply drain.patch
python -B extend.py
python -B ../02/install.py "$sim"
cmake -S "$sim" -B "$sim/build" -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DPython_EXECUTABLE="$(which python)" -DPython_INCLUDE_DIR="$(python -c "import sysconfig;print(sysconfig.get_path('include'))")"
build_sim() { cmake --build "$sim/build" -j6 --target _ramulator; }
build_sim
(cd "$sim" && LD_LIBRARY_PATH="$sim" bash smoke.sh > final.txt && cmp results.txt final.txt)
cmp replay.txt "$sim/final.txt"
python -B generate.py
python -B bank.py
python -B run.py "$sim" sample
python -B run.py "$sim"
python -B stress.py "$sim"
python -B prior_variant.py "$sim"
python -B full.py "$sim"
python -B footprint.py >footprint.txt
python -B matched.py "$sim"
python -B functional.py >functional.txt
python -B verify.py "$sim" >verification.txt
python -B analyze.py >summary.txt
sha256sum -c SHA256SUMS
