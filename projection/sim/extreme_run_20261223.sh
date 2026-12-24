#!/usr/bin/env bash
# Arguments are integrated executable, extra vectors directory and original vectors directory.
set -euo pipefail
exe=$1
v=$2
for n in full_m1 six_n40 six_sparse six_clip six_empty;do
 for s in 7 23 20261223;do "$exe" "$v" metrics "$n" "$s";done
done
# Residual zero handoff across different shapes/lengths without any reset.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for n in full_m1 six_n40 six_empty six_sparse six_clip;do ln -s "$(realpath "$v/$n")" "$tmp/$n";done
ln -s "$(realpath "$3/qkv_N30")" "$tmp/qkv_N30"
"$exe" "$tmp" chain six_n40 six_empty full_m1 six_sparse six_clip six_empty
