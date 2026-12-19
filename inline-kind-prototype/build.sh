#!/usr/bin/env bash
set -euo pipefail
root="$(pwd)"
out="$root/evidence-inline-kind"
mkdir -p "$out"
upstream="$RUNNER_TEMP/task-evolution-upstream"
git init -q "$upstream"
git -C "$upstream" remote add origin https://github.com/rust-lang/rust.git
git -C "$upstream" sparse-checkout init --cone
git -C "$upstream" sparse-checkout set compiler/rustc_public
git -C "$upstream" -c protocol.version=2 fetch --depth=1 --filter=blob:none origin "$COMPILER_PIN"
git -C "$upstream" checkout --detach FETCH_HEAD
test "$(git -C "$upstream" rev-parse HEAD)" = "$COMPILER_PIN"
test "$(git -C "$upstream" hash-object compiler/rustc_public/src/crate_def.rs)" = 6f641b2a28753397e4f5b61fcf5e4ea6ba2bb09c
test "$(git -C "$upstream" hash-object compiler/rustc_public/src/compiler_interface.rs)" = d8021447be79d0955876120bcc5481829eac68b4
git -C "$upstream" apply --check "$root/review/candidate.patch"
git -C "$upstream" apply "$root/review/candidate.patch"
python3 inline-kind-prototype/prepare.py "$upstream" "$out" "$COMPILER_PIN"
git -C "$upstream" diff --check
git -C "$upstream" diff > "$out/full-experimental.patch"
target_lib="$("$COMPILER" --print target-libdir)"
externs=()
for dep in rustc_abi rustc_crate_store rustc_hir rustc_middle rustc_public_bridge rustc_span rustc_target scoped_tls serde tracing; do
  externs+=(--extern "$dep")
done
"$COMPILER" --crate-name rustc_public --crate-type rlib --edition=2024 -Copt-level=3 \
  '-Zcrate-attr=feature(rustc_private)' --cfg 'feature="rustc_internal"' \
  "${externs[@]}" -L "dependency=$target_lib" \
  "$upstream/compiler/rustc_public/src/lib.rs" -o "$out/librustc_public.rlib"
curl --fail --silent --show-error --location --retry 2 \
  https://raw.githubusercontent.com/model-checking/kani/5cc279ed661517b473331148347c7c8c72523c9e/kani-compiler/src/kani_middle/codegen_units.rs -o "$out/kani-source.rs"
python3 review/extract.py "$out/kani-source.rs" "$out/extracted" "$COMPILER_PIN"
export E6B_EXTRACT="$out/extracted"
python3 review/instrument.py "$E6B_EXTRACT"
curl --fail --silent --show-error --location --retry 2 \
  https://raw.githubusercontent.com/model-checking/kani/783e7f7d1995103b9b0e3f1cb9c2a24be81f750b/kani-compiler/src/kani_middle/codegen_units.rs -o "$out/kani-historical.rs"
python3 task-evolution/extract.py "$out/kani-historical.rs" "$E6B_EXTRACT"
curl --fail --silent --show-error --location --retry 2 \
  https://raw.githubusercontent.com/model-checking/kani/4e2cdd9d95282681472f72dd884f6a174cd21f76/kani-compiler/src/kani_middle/codegen_units.rs -o "$out/kani-pre-change.rs"
python3 traversal-evolution/extract.py "$out/kani-pre-change.rs" "$E6B_EXTRACT" "$COMPILER_PIN"
python3 restricted-consumer/adapt.py "$E6B_EXTRACT"
python3 inline-kind-prototype/extract.py "$E6B_EXTRACT"
# Separate crate; only rustc_public is passed as an explicit extern.
"$COMPILER" --crate-name restricted_consumer --crate-type rlib --edition=2024 -Copt-level=3 \
    inline-kind-prototype/lib.rs --extern "rustc_public=$out/librustc_public.rlib" \
    -L "dependency=$target_lib" -o "$out/librestricted_consumer.rlib"
sha256sum contextual-consumer/lib.rs "$out/librestricted_consumer.rlib" > "$out/restricted-hashes.txt"
diff -u "$out/extracted/original.rs" "$out/extracted/migrated.rs" > "$out/worklist.patch" || test "$?" -eq 1
"$COMPILER" --edition=2024 -Copt-level=3 inline-kind-prototype/driver.rs --extern "rustc_public=$out/librustc_public.rlib" --extern "restricted_consumer=$out/librestricted_consumer.rlib" -L "dependency=$out" \
    -L "native=$SYSROOT/lib" -L "dependency=$target_lib" -o "$out/driver"
mkdir -p "$out/fixture-output"
"$out/driver" rustc --crate-name=task_fixture --crate-type=lib --edition=2021 --emit=metadata --sysroot "$SYSROOT" -Zmir-opt-level=3 --out-dir "$out/fixture-output" "$root/task-evolution/fixture.rs" | tee "$out/fixture.tsv"
work="$RUNNER_TEMP/task-evolution-cargo"
mkdir -p "$work/src"
cp review/Cargo.toml review/Cargo.lock "$work/"
printf '%s\n' 'pub fn marker() {}' > "$work/src/lib.rs"
cp "$work/Cargo.lock" "$out/Cargo.lock"
cp "$work/Cargo.toml" "$out/Cargo.toml"
chmod +x review/capture.py
export PROFILE_CAPTURE="$out"
export RUSTC_WRAPPER="$root/review/capture.py"
export RUSTFLAGS="-Zmir-opt-level=3"
cargo +"$TOOLCHAIN" check --locked --manifest-path "$work/Cargo.toml"
unset RUSTC_WRAPPER
python3 review/replay.py "$out"
python3 task-evolution/summarize.py "$out"
python3 traversal-evolution/summarize.py "$out"
python3 restricted-consumer/summarize.py "$out"
python3 contextual-consumer/summarize.py "$out"
python3 inline-kind-prototype/check.py "$out"

python3 inline-kind-prototype/check.py "$out"
