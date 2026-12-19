#!/usr/bin/env bash
# Four-arm, two-compiler test of raw/unicode trait-associated method semantics.
set -euo pipefail

root="$(pwd)"
mode="$MODE"
toolchain="$TOOLCHAIN"
test -n "$RUNNER_TEMP"
test -n "$EXPECTED_HEAD"
test "$(git rev-parse HEAD)" = "$EXPECTED_HEAD"
test -z "$(git diff --name-only)"
fixture="$root/trait-lookup/p6_fixture.rs"
test "$(git hash-object "$fixture")" = 1ad792a08d941ed28dc18abe0765eafbc3d5404d

case "$mode" in
  november)
    test "$toolchain" = "nightly-2026-11-23"
    kani_sha=9bf41c80c4f6aa222b437f0bcf80d15c632b2867
    rust_sha=137d1d49458b73b7b85d2c1599d8730886d65e47
    
    ;;
  december_proposal)
    test "$toolchain" = "nightly-2026-12-18"
    kani_sha=e5998cb6b4294dc57ae6c0f9fa95474832b7c632
    rust_sha=78147363537551730187a46a130ed2bc2b08a8bd
    
    ;;
  *) echo "Unexpected experimental mode: $mode" >&2; exit 2 ;;
esac
out="$root/evidence-p7-$mode"
mkdir -p "$out"
git rev-parse HEAD > "$out/research-commit.txt"
compiler="$(rustup which --toolchain "$toolchain" rustc)"
"$compiler" -vV > "$out/compiler.txt"
grep -q "^commit-hash: $rust_sha$" "$out/compiler.txt"
sysroot="$("$compiler" --print sysroot)"
export LD_LIBRARY_PATH="$sysroot/lib"
export LIBRARY_PATH="$sysroot/lib"
find "$sysroot/lib" -maxdepth 1 -name 'libLLVM-*' -print > "$out/llvm-files.txt"
test -s "$out/llvm-files.txt"

kani="$RUNNER_TEMP/kani-p6-$mode"
git init -q "$kani"
git -C "$kani" remote add origin https://github.com/model-checking/kani.git
git -C "$kani" fetch --depth=1 origin "$kani_sha"
git -C "$kani" checkout --detach FETCH_HEAD
test "$(git -C "$kani" rev-parse HEAD)" = "$kani_sha"
test "$(git -C "$kani" rev-parse HEAD:kani-compiler/src/kani_middle/resolve.rs)" = \
    f596a18456566af93a404c4fd57d439c5d759a06
test "$(git -C "$kani" rev-parse HEAD:kani-dependencies)" = \
    dc41cf7639053cf1744a33a0887abb0e7c4f3b94
git -C "$kani" submodule update --init --depth=1 charon
git -C "$kani" submodule status charon > "$out/charon.txt"
test -z "$(git -C "$kani" status --porcelain)"

(cd "$kani" && bash scripts/setup/ubuntu/install_cbmc.sh) \
    > "$out/install-cbmc.log" 2>&1 || {
    tail -n 100 "$out/install-cbmc.log"
    exit 1
}
cbmc --version > "$out/cbmc-version.txt"
grep -Eq '^6\.11\.0([[:space:]]|$)' "$out/cbmc-version.txt"
export PATH="$kani/scripts:$PATH"

python3 "$root/trait-lookup/p7_diagnose.py" "$kani" "$kani_sha" | tee "$out/diagnostic-source.tsv"
git -C "$kani" diff --check
test "$(git -C "$kani" diff --name-only)" = "kani-compiler/src/kani_middle/resolve.rs"
git -C "$kani" diff -- kani-compiler/src/kani_middle/resolve.rs > "$out/diagnostic-source.patch"

if (cd "$kani" && cargo +"$toolchain" build-dev -- --locked) \
    > "$out/original-build.log" 2>&1; then
    echo 0 > "$out/original-build-exit.txt"
else
    code=$?
    echo "$code" > "$out/original-build-exit.txt"
    tail -n 100 "$out/original-build.log"
    exit "$code"
fi
test -x "$kani/target/kani/bin/kani-compiler"
sha256sum "$kani/target/kani/bin/kani-compiler" > "$out/original-compiler.txt"

# The unchanged challenge was already observed to fail on stock Kani. This
# run records the *internal* requested name and available candidate strings.
set +e
(cd "$kani" && "$kani/scripts/kani" "$fixture" --harness raw_alpha_only --exact \
    -Z stubbing --output-format=regular) > "$out/diagnostic.log" 2>&1
rc=$?
set -e
echo "$rc" > "$out/diagnostic-exit.txt"
grep -E 'P7_(STABLE|LEGACY)|failed to resolve' "$out/diagnostic.log" | tee "$out/excerpt.txt" || true
test "$rc" -ne 0
grep -q 'failed to resolve' "$out/diagnostic.log"
grep -Eq 'P7_(STABLE|LEGACY)' "$out/diagnostic.log"
sha256sum "$out/diagnostic.log" "$out/diagnostic-source.patch" > "$out/checksums.txt"
echo "P7_DIAGNOSTIC_COMPLETE source=$kani_sha exit=$rc"
