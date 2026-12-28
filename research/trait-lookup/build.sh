#!/usr/bin/env bash
# Build the public-only client and a separate, privileged reference driver.
set -euo pipefail

root="$(pwd)"
out="$root/evidence-trait-lookup"
mkdir -p "$out"
test -n "$TOOLCHAIN"
test -n "$EXPECTED_HEAD"
compiler="$(rustup which --toolchain "$TOOLCHAIN" rustc)"
"$compiler" -vV | tee "$out/compiler.txt"
pin="$(sed -n 's/^commit-hash: //p' "$out/compiler.txt")"
case "$TOOLCHAIN" in
  nightly-2026-11-23)
    test "$pin" = 137d1d49458b73b7b85d2c1599d8730886d65e47 ;;
  nightly-2026-12-14)
    test "$pin" = a27f10be2667d9e20097e243fd5e9c25c6b5c7fe ;;
  *) echo "Unexpected toolchain: $TOOLCHAIN" >&2; exit 2 ;;
esac
test "$(git rev-parse HEAD)" = "$EXPECTED_HEAD"
git rev-parse HEAD > "$out/revision.txt"
git diff --exit-code

# An import lint supplements the explicit compiler extern-list check.
if grep -nE 'rustc_(middle|hir|driver|interface)|rustc_internal|TyCtxt|include!' \
    trait-lookup/lib.rs > "$out/forbidden-imports.txt"; then
  echo "Privileged code found in restricted source" >&2
  exit 3
fi

sysroot="$("$compiler" --print sysroot)"
target_lib="$("$compiler" --print target-libdir)"
export LD_LIBRARY_PATH="$sysroot/lib"
upstream="$RUNNER_TEMP/trait-lookup-rust-$TOOLCHAIN"
git init -q "$upstream"
git -C "$upstream" remote add origin https://github.com/rust-lang/rust.git
git -C "$upstream" sparse-checkout init --cone
git -C "$upstream" sparse-checkout set compiler/rustc_public
git -C "$upstream" -c protocol.version=2 fetch --depth=1 --filter=blob:none origin "$pin"
git -C "$upstream" checkout --detach FETCH_HEAD
test "$(git -C "$upstream" rev-parse HEAD)" = "$pin"

# Compile the unchanged stock public compiler interface.
"$compiler" --crate-name rustc_public --crate-type rlib --edition=2024 -Copt-level=2 \
  '-Zcrate-attr=feature(rustc_private)' --cfg 'feature="rustc_internal"' \
  --extern rustc_abi --extern rustc_crate_store --extern rustc_hir \
  --extern rustc_middle --extern rustc_public_bridge --extern rustc_span \
  --extern rustc_target --extern scoped_tls --extern serde --extern tracing \
  -L "dependency=$target_lib" \
  "$upstream/compiler/rustc_public/src/lib.rs" -o "$out/librustc_public.rlib"

# Independent consumer: the only explicit extern is rustc_public.
"$compiler" --crate-name restricted_trait_lookup --crate-type rlib --edition=2024 -Copt-level=2 \
  trait-lookup/lib.rs --extern "rustc_public=$out/librustc_public.rlib" \
  -L "dependency=$target_lib" -o "$out/librestricted_trait_lookup.rlib"

# Reference driver: intentionally privileged, separate compilation unit.
"$compiler" --crate-name trait_lookup_driver --edition=2024 -Copt-level=2 \
  trait-lookup/driver.rs --extern "rustc_public=$out/librustc_public.rlib" \
  --extern "restricted_trait_lookup=$out/librestricted_trait_lookup.rlib" \
  --extern rustc_middle -L "dependency=$target_lib" -L "dependency=$out" \
  -L "native=$sysroot/lib" -o "$out/driver"

mkdir -p "$out/fixture-output"
"$out/driver" rustc --crate-name trait_fixture --crate-type lib --edition=2021 \
  --emit=metadata --out-dir "$out/fixture-output" --sysroot "$sysroot" \
  trait-lookup/fixture.rs | tee "$out/observations.tsv"
python3 trait-lookup/check.py "$out/observations.tsv" "$out/report.json"
sha256sum trait-lookup/lib.rs trait-lookup/driver.rs trait-lookup/fixture.rs \
  "$out/librustc_public.rlib" "$out/librestricted_trait_lookup.rlib" > "$out/hashes.txt"
