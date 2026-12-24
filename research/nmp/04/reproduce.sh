#!/usr/bin/env bash
# From a disposable copy of research/nmp/04. Run 04 uses only software models.
set -euo pipefail
sim=$(realpath -m "${1:?fresh simulator path}")
test ! -e "$sim"
unset BS_L BS_D BS_BG BS_Q
git clone https://github.com/CMU-SAFARI/ramulator2.git "$sim"
git -C "$sim" checkout 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da
unzip -q ../01/BitSieve_Ramulator.zip -d "$sim"
git -C "$sim" apply drain.patch
python -B extend.py
python -B ../02/install.py "$sim"
cmake -S "$sim" -B "$sim/build" -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DPython_EXECUTABLE="$(which python)" -DPython_INCLUDE_DIR="$(python -c "import sysconfig;print(sysconfig.get_path('include'))")"
cmake --build "$sim/build" -j6 --target _ramulator
(cd "$sim" && bash smoke.sh > actual04 && cmp actual04 results.txt)
cmp replay.txt "$sim/actual04"
python -B generate.py
python -B functional.py > functional.log
python -B run.py "$sim"
python -B equal.py "$sim"
python -B verify.py "$sim"
python -B checks.py > summary.txt
sha256sum -c SHA256SUMS
