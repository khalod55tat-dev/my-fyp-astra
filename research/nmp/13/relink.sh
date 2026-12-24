set -euo pipefail
sim=$(realpath "$1")
python -B bridge.py "$sim"
for v in pair kv;do
  (cd "$v" && python -B ../../12/relink.py "$sim" "$sim/$v")
  (cd "$sim" && LD_LIBRARY_PATH="$sim/$v" bash smoke.sh >"$v/test.txt" && cmp "$v/test.txt" results.txt)
done
