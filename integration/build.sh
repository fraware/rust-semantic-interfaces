#!/usr/bin/env bash
set -euo pipefail
root="$(pwd)"
out="$root/evidence-integration"
mkdir -p "$out"
upstream="$RUNNER_TEMP/integration-upstream"
git init -q "$upstream"
git -C "$upstream" remote add origin https://github.com/rust-lang/rust.git
git -C "$upstream" sparse-checkout init --cone
git -C "$upstream" sparse-checkout set compiler/rustc_public tests/ui-fulldeps/rustc_public
git -C "$upstream" -c protocol.version=2 fetch --depth=1 --filter=blob:none origin "$COMPILER_PIN"
git -C "$upstream" checkout --detach FETCH_HEAD
test "$(git -C "$upstream" rev-parse HEAD)" = "$COMPILER_PIN"
test "$(git -C "$upstream" hash-object compiler/rustc_public/src/crate_def.rs)" = 6f641b2a28753397e4f5b61fcf5e4ea6ba2bb09c
test "$(git -C "$upstream" hash-object compiler/rustc_public/src/compiler_interface.rs)" = d8021447be79d0955876120bcc5481829eac68b4
git -C "$upstream" apply --check "$root/review/candidate.patch"
git -C "$upstream" apply "$root/review/candidate.patch"
git -C "$upstream" diff --check
git -C "$upstream" diff > "$out/candidate.patch"
target_lib="$("$COMPILER" --print target-libdir)"
externs=()
for dep in rustc_abi rustc_crate_store rustc_hir rustc_middle rustc_public_bridge rustc_span rustc_target scoped_tls serde tracing; do
  externs+=(--extern "$dep")
done
"$COMPILER" --crate-name rustc_public --crate-type rlib --edition=2024 -Copt-level=3 \
  '-Zcrate-attr=feature(rustc_private)' --cfg 'feature="rustc_internal"' \
  "${externs[@]}" -L "dependency=$target_lib" \
  "$upstream/compiler/rustc_public/src/lib.rs" -o "$out/librustc_public.rlib"

case "$MODE" in
rustc-tests) bash integration/run_rustc_tests.sh "$upstream" "$out";;
kani) bash integration/run_kani.sh "$out";;
*) echo "unknown mode $MODE" >&2; exit 2;;
esac
