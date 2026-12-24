#!/usr/bin/env bash
# Working directory research/nmp/12 of a disposable restore. Pass an unused absolute build path.
set -euo pipefail
sim=$(realpath -m "${1:?fresh build directory}")
test ! -e "$sim"
unset BS_L BS_D BS_BG BS_Q KV_COST KV_SLOTS KV_STORE
python -B front.py
python -B prepare.py
python -B check_pairs.py >checks.txt
python -B scratch.py >scratch.txt
python -B diagrams.py
python -B kv_cost.py >kv_cycles.txt
(cd ../11 && python -B generate.py)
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
python -B ../10/install.py "$sim"
build_sim
(cd "$sim" && LD_LIBRARY_PATH="$sim" bash smoke.sh >post.txt && cmp results.txt post.txt)
cmp replay.txt "$sim/post.txt"
python -B kv.py "$sim"
mkdir "$sim/kv"
ln -s "$sim/python" "$sim/kv/python"
cp "$sim/libramulator.so" "$sim/kv/"
cp streams.inc "$sim/src/ramulator/frontend/impl/memory_trace/streams.inc"
build_sim
(cd "$sim" && LD_LIBRARY_PATH="$sim" bash smoke.sh >pair.txt && cmp results.txt pair.txt)
python -B experiments.py "$sim"
python -B control.py >control.txt
python -B analyze.py >summary.txt
python -B audit.py "$sim" "$sim/kv" >verification.txt
sha256sum -c SHA256SUMS
