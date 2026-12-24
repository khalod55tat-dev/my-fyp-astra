#!/usr/bin/env bash
# From research/nmp/10 in a disposable restored tree.
set -euo pipefail
sim=$(realpath -m "${1:?fresh path to build Ramulator}")
test ! -e "$sim"
unset KV_STORE KV_COST KV_SLOTS BS_L BS_D BS_BG BS_Q
git clone https://github.com/CMU-SAFARI/ramulator2.git "$sim"
git -C "$sim" checkout 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
unzip -q ../01/BitSieve_Ramulator.zip -d "$sim"
git -C "$sim" apply drain.patch
(cd ../08 && python -B ../02/install.py "$sim")
cmake -S "$sim" -B "$sim/build" -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DPython_EXECUTABLE="$(which python)" -DPython_INCLUDE_DIR="$(python -c "import sysconfig;print(sysconfig.get_path('include'))")"
build_sim() { cmake --build "$sim/build" -j6 --target _ramulator; }
build_sim
(cd "$sim" && LD_LIBRARY_PATH="$sim" bash smoke.sh > final.txt && cmp results.txt final.txt)
cmp replay.txt "$sim/final.txt"
python -B install.py "$sim"
build_sim
(cd "$sim" && LD_LIBRARY_PATH="$sim" bash smoke.sh >post.txt && cmp results.txt post.txt)
python -B adapt.py
python -B make_quality.py
python -B extend_quality.py
if [[ $# -ge 2 ]]; then
  export OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3
  python -uB quality.py "$2"
  python -uB later.py "$2"
fi
python -B gen.py
python -B suite.py "$sim"
python -B append.py "$sim"
python -B follow.py "$sim"
python -B fresh.py "$sim"
python -B audit.py "$sim" >verification.txt
python -B packed.py >packed.txt
python -B analyze.py >summary.txt
python -B language.py >language.txt
python -B finalchecks.py >extra.txt
sha256sum -c SHA256SUMS
