#!/usr/bin/env bash
set -euo pipefail
for order in 0 1 2; do "$1" "$2" early "$order"; done
"$1" "$2" ownership
"$1" "$2" map
