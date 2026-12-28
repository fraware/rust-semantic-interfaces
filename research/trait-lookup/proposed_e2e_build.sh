#!/usr/bin/env bash
# Execute Kani's own verification pipeline in two matched, pinned source arms.
# Never touch upstream, reference branch or the frozen rustc_public candidate.
set -euo pipefail

root="$(pwd)"
out="$root/evidence-kani-e2e-proposal"
mkdir -p "$out"
test -n "$RUNNER_TEMP"
test -n "$EXPECTED_HEAD"
test "$TOOLCHAIN" = "nightly-2026-12-18"
test "$(git rev-parse HEAD)" = "$EXPECTED_HEAD"
test -z "$(git diff --name-only)"
git rev-parse HEAD > "$out/research-commit.txt"

compiler="$(rustup which --toolchain "$TOOLCHAIN" rustc)"
"$compiler" -vV > "$out/rustc-version.txt"
grep -q '^commit-hash: 78147363537551730187a46a130ed2bc2b08a8bd$' \
    "$out/rustc-version.txt"
sysroot="$("$compiler" --print sysroot)"
export LD_LIBRARY_PATH="$sysroot/lib"
export LIBRARY_PATH="$sysroot/lib"
find "$sysroot/lib" -maxdepth 1 -name 'libLLVM-*' -print > "$out/llvm-files.txt"
test -s "$out/llvm-files.txt"

kani="$RUNNER_TEMP/kani-real-e2e"
git init -q "$kani"
git -C "$kani" remote add origin https://github.com/model-checking/kani.git
git -C "$kani" fetch --depth=1 origin e5998cb6b4294dc57ae6c0f9fa95474832b7c632
git -C "$kani" checkout --detach FETCH_HEAD
test "$(git -C "$kani" rev-parse HEAD)" = e5998cb6b4294dc57ae6c0f9fa95474832b7c632
test "$(git -C "$kani" rev-parse HEAD:kani-compiler/src/kani_middle/resolve.rs)" = \
    f596a18456566af93a404c4fd57d439c5d759a06
test "$(git -C "$kani" rev-parse HEAD:kani-dependencies)" = \
    dc41cf7639053cf1744a33a0887abb0e7c4f3b94
git -C "$kani" submodule update --init --depth=1 charon
git -C "$kani" submodule status charon > "$out/charon.txt"
test -z "$(git -C "$kani" status --porcelain)"

(cd "$kani" && bash scripts/setup/ubuntu/install_cbmc.sh) \
    > "$out/install-cbmc.log" 2>&1 || {
    cat "$out/install-cbmc.log"
    exit 1
}
cbmc --version > "$out/cbmc-version.txt"
grep -Eq '^6\.11\.0([[:space:]]|$)' "$out/cbmc-version.txt"
export PATH="$kani/scripts:$PATH"

# Unmodified original Kani binary and sysroot.
if (cd "$kani" && cargo +"$TOOLCHAIN" build-dev -- --locked) \
    > "$out/original-build.log" 2>&1; then
    echo 0 > "$out/original-build-exit.txt"
else
    code=$?
    echo "$code" > "$out/original-build-exit.txt"
    tail -n 100 "$out/original-build.log"
    exit "$code"
fi
test -x "$kani/target/kani/bin/kani-compiler"
test -x "$kani/target/kani/bin/kani-driver"
sha256sum "$kani/target/kani/bin/kani-compiler" > "$out/original-compiler.txt"
python3 "$root/trait-lookup/proposed_e2e_run.py" "$kani" "$out/original" original \
    > "$out/original-test-summary.log" 2>&1 || {
    cat "$out/original-test-summary.log"
    exit 1
}

# One exact source patch, no change to regression inputs or rustc_public.
python3 "$root/trait-lookup/proposed_patch.py" "$kani" > "$out/refactor.tsv"
git -C "$kani" diff --check
test "$(git -C "$kani" diff --name-only)" = \
    "kani-compiler/src/kani_middle/resolve.rs"
git -C "$kani" diff -- kani-compiler/src/kani_middle/resolve.rs \
    > "$out/refactor.patch"
if (cd "$kani" && cargo +"$TOOLCHAIN" build-dev -- --locked) \
    > "$out/public-build.log" 2>&1; then
    echo 0 > "$out/public-build-exit.txt"
else
    code=$?
    echo "$code" > "$out/public-build-exit.txt"
    tail -n 100 "$out/public-build.log"
    exit "$code"
fi
test -x "$kani/target/kani/bin/kani-compiler"
test -x "$kani/target/kani/bin/kani-driver"
sha256sum "$kani/target/kani/bin/kani-compiler" > "$out/public-compiler.txt"
python3 "$root/trait-lookup/proposed_e2e_run.py" "$kani" "$out/public" public \
    > "$out/public-test-summary.log" 2>&1 || {
    cat "$out/public-test-summary.log"
    exit 1
}
python3 "$root/trait-lookup/e2e_compare.py" "$out" | tee "$out/comparison.log"
sha256sum "$out/original-build.log" "$out/public-build.log" \
    "$out/refactor.patch" > "$out/checksums.txt"
