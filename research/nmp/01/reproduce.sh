#!/usr/bin/env bash
# Run from this directory with a new, non-existent simulator path as argument.
set -euo pipefail
here=$(pwd)
sim=$(realpath -m "${1:?new simulator path}")
test ! -e "$sim"
unset BS_DEPTH BS_INTERVAL
git clone https://github.com/CMU-SAFARI/ramulator2.git "$sim"
unzip -q BitSieve_Ramulator.zip -d "$sim"
(
 cd "$sim"
 git checkout 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
 git apply drain.patch
 git apply "$here/flow.patch"
 cmake -S . -B build -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DPython_EXECUTABLE="$(which python)" -DPython_INCLUDE_DIR="$(python -c "import sysconfig;print(sysconfig.get_path('include'))")"
 cmake --build build -j4 --target _ramulator
 LD_LIBRARY_PATH="$sim" bash smoke.sh > actual.txt
 diff results.txt actual.txt
)
python -B functional.py > "$sim/functional.json"
diff functional.json "$sim/functional.json"
cp raw.csv placement.csv "$sim/"
python -B sweep.py "$sim"
python -B model.py
cmp raw.csv "$sim/raw.csv"
cmp placement.csv "$sim/placement.csv"
