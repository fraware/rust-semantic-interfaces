#!/usr/bin/env bash
set -euo pipefail
out="$1"
root="$(pwd)"
target_lib="$("$COMPILER" --print target-libdir)"
"$COMPILER" --edition=2021 -Copt-level=3 "$root/boundary-closure/driver.rs" --extern "rustc_public=$out/librustc_public.rlib" -L "native=$SYSROOT/lib" -L "dependency=$target_lib" -o "$out/driver"
for opt in 0 3; do
  mkdir -p "$out/output-$opt"
  "$COMPILER" --edition=2021 --crate-name=a3_dep --crate-type=rlib "-Zmir-opt-level=$opt" "$root/boundary-closure/dependency.rs" -o "$out/liba3_dep.rlib"
  "$out/driver" "$root/boundary-closure/fixture.rs" "$SYSROOT" "$out/liba3_dep.rlib" "$opt" "$out/output-$opt" 2>&1 | tee "$out/boundary-$opt.tsv"
  grep -E '^COMPLETE[[:space:]]+[0-9]+[[:space:]]+[0-9]+[[:space:]]+[0-9]+[[:space:]]+[0-9]+$' "$out/boundary-$opt.tsv"
done
