#!/usr/bin/env bash
set -euo pipefail
out="$1"
root="$(pwd)"
kani="$RUNNER_TEMP/kani-integration"
pin=5cc279ed661517b473331148347c7c8c72523c9e
git init -q "$kani"
git -C "$kani" remote add origin https://github.com/model-checking/kani.git
git -C "$kani" fetch --depth=1 origin "$pin"
git -C "$kani" checkout --detach FETCH_HEAD
test "$(git -C "$kani" rev-parse HEAD)" = "$pin"
# Cargo resolves the optional path dependency as part of workspace resolution.
git -C "$kani" submodule update --init --depth=1 charon
git -C "$kani" submodule status charon | tee "$out/charon.txt"
export E7_SYSROOT="$SYSROOT"
export E7_FIXTURE="$root/integration/kani_fixture.rs"
export E7_PATCHED_RLIB="$out/librustc_public.rlib"
export E7_WRAPPER_LOG="$out/wrapper.tsv"
chmod +x "$root/integration/rustc_wrapper.py"
export RUSTC_WRAPPER="$root/integration/rustc_wrapper.py"
# Same patched library for both baseline and migration, same locked dependencies.
# Use the actual default backend, not a feature-disabled substitute.
for variant in original migrated; do
  python3 "$root/integration/migrate.py" "$kani" "$variant" "$root/integration/kani_test.rs"
  git -C "$kani" diff --check
  git -C "$kani" diff -- kani-compiler/src/kani_middle/codegen_units.rs > "$out/kani-$variant.patch"
  for opt in 0 3; do
    export E7_MIR_OPT="$opt"
    (cd "$kani"; cargo +nightly-2026-11-23 test --locked -p kani-compiler --bin kani-compiler -- e7_required_constants_in_tree --nocapture --test-threads=1) 2>&1 | tee "$out/kani-$variant-$opt.log"
    grep '^IN_TREE' "$out/kani-$variant-$opt.log" > "$out/kani-$variant-$opt.tsv"
    test "$(wc -l < "$out/kani-$variant-$opt.tsv")" = 11
  done
done
for opt in 0 3; do
  diff -u "$out/kani-original-$opt.tsv" "$out/kani-migrated-$opt.tsv"
done
test "$(wc -l < "$out/wrapper.tsv")" -ge 2
echo 'KANI_IN_TREE 44 observations; 22 differential comparisons'
