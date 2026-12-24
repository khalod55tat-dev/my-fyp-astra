#!/bin/bash
set -euo pipefail
sim=$(realpath "$1")
test "$(git -C "$sim" rev-parse HEAD)" = 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
unzip -q ../01/BitSieve_Ramulator.zip -d "$sim"
git -C "$sim" apply drain.patch
(cd ../08 && python -B ../02/install.py "$sim")
python -B ../10/install.py "$sim"
cmake -S "$sim" -B "$sim/build" -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DPython_EXECUTABLE="$(which python)" -DPython_INCLUDE_DIR="$(python -c "import sysconfig;print(sysconfig.get_path('include'))")"
cmake --build "$sim/build" -j6 --target _ramulator
(cd "$sim" && LD_LIBRARY_PATH="$sim" bash smoke.sh >smoke13.txt && cmp results.txt smoke13.txt)
cmp ../12/replay.txt "$sim/smoke13.txt"
