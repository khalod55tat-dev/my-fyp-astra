#!/usr/bin/env bash
# Negative control. Suppress the new RAM write on simultaneous retirement.
# Keep the pointer increment. The independently generated label must now fail.
set -euo pipefail
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
ulimit -c 0
sed 's/if (rst_n && tq_push) q/if (rst_n \&\& tq_push \&\& !r_done) q/' core/rtl/bs_router.sv >"$d/bs_router.sv"
grep -F '&& !r_done) q' "$d/bs_router.sv"
if bash sim/router.sh "$d/build" "$d/bs_router.sv" >"$d/result" 2>&1; then
    echo "FAIL FIFO mutation escaped"
    exit 1
fi
grep -E 'what\(\): *(metadata|offset)' "$d/result"
echo "PASS scoreboard rejected dropped simultaneous tag write"
