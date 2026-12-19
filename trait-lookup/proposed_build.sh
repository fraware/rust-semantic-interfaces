#!/usr/bin/env bash
# Private controlled source refactor. Original Kani is the baseline.
set -euo pipefail

root="$(pwd)"
out="$root/evidence-kani-proposed"
mkdir -p "$out"
test -n "$RUNNER_TEMP"
test -n "$EXPECTED_HEAD"
test "$(git rev-parse HEAD)" = "$EXPECTED_HEAD"
git rev-parse HEAD > "$out/research-commit.txt"
test -z "$(git diff --name-only)"
test "$TOOLCHAIN" = "nightly-2026-12-18"
compiler="$(rustup which --toolchain "$TOOLCHAIN" rustc)"
"$compiler" -vV > "$out/compiler.txt"
sysroot="$("$compiler" --print sysroot)"
export LD_LIBRARY_PATH="$sysroot/lib"
export LIBRARY_PATH="$sysroot/lib"
find "$sysroot/lib" -maxdepth 1 -name 'libLLVM-*' -print > "$out/llvm-files.txt"
test -s "$out/llvm-files.txt"
grep -q '^commit-hash: 78147363537551730187a46a130ed2bc2b08a8bd$' "$out/compiler.txt"

kani="$RUNNER_TEMP/kani-lookup-controlled"
git init -q "$kani"
git -C "$kani" remote add origin https://github.com/model-checking/kani.git
git -C "$kani" fetch --depth=1 origin e5998cb6b4294dc57ae6c0f9fa95474832b7c632
git -C "$kani" checkout --detach FETCH_HEAD
test "$(git -C "$kani" rev-parse HEAD)" = e5998cb6b4294dc57ae6c0f9fa95474832b7c632
test "$(git -C "$kani" rev-parse HEAD:kani-compiler/src/kani_middle/resolve.rs)" = f596a18456566af93a404c4fd57d439c5d759a06
git -C "$kani" submodule update --init --depth=1 charon
git -C "$kani" submodule status charon > "$out/charon.txt"
test -z "$(git -C "$kani" status --porcelain)"

export CARGO_TARGET_DIR="$RUNNER_TEMP/kani-trait-target"
echo 'Same invocation: cargo nightly-2026-12-18 test --locked -p kani-compiler --bin kani-compiler -- kani_middle::resolve::tests --nocapture --test-threads=1' > "$out/commands.txt"

if (cd "$kani" && cargo +"$TOOLCHAIN" test --locked -p kani-compiler --bin kani-compiler \
     -- kani_middle::resolve::tests --nocapture --test-threads=1) > "$out/original.log" 2>&1; then
    echo 0 > "$out/original-exit.txt"
else
    code=$?
    echo "$code" > "$out/original-exit.txt"
    cat "$out/original.log"
    exit "$code"
fi

python3 "$root/trait-lookup/proposed_patch.py" "$kani" | tee "$out/refactor.tsv"
git -C "$kani" diff --check
git -C "$kani" diff -- kani-compiler/src/kani_middle/resolve.rs > "$out/kani-refactor.patch"

if (cd "$kani" && cargo +"$TOOLCHAIN" test --locked -p kani-compiler --bin kani-compiler \
     -- kani_middle::resolve::tests --nocapture --test-threads=1) > "$out/public.log" 2>&1; then
    echo 0 > "$out/public-exit.txt"
else
    code=$?
    echo "$code" > "$out/public-exit.txt"
    cat "$out/public.log"
    exit "$code"
fi

python3 "$root/trait-lookup/compare_kani.py" "$out"
python3 "$root/trait-lookup/proposed_compare.py" "$root" "$out"
sha256sum "$out/original.log" "$out/public.log" \
    "$out/kani-refactor.patch" > "$out/checksums.txt"
