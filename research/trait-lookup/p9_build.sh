#!/usr/bin/env bash
# Compare public formatted-path lookup with public typed-name lookup.
# Both variants contain the same already tested raw identifier normalization.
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
    regression_runner="$root/trait-lookup/e2e_run.py"
    ;;
  december_proposal)
    test "$toolchain" = "nightly-2026-12-18"
    kani_sha=e5998cb6b4294dc57ae6c0f9fa95474832b7c632
    rust_sha=78147363537551730187a46a130ed2bc2b08a8bd
    regression_runner="$root/trait-lookup/proposed_e2e_run.py"
    ;;
  *) echo "Unexpected experimental mode: $mode" >&2; exit 2 ;;
esac
out="$root/evidence-p9-$mode"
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

kani="$RUNNER_TEMP/kani-p9-$mode"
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

# Source arm A: the already verified public-interface Kani with formatted
# definition paths and the same raw-name correction as P8.
python3 "$root/trait-lookup/p8_raw_fix.py" "$kani" original "$kani_sha" \
    | tee "$out/legacy-raw-fix.tsv"
python3 "$root/trait-lookup/p8_raw_fix.py" "$kani" public "$kani_sha" \
    | tee "$out/path-public.tsv"
test "$(git -C "$kani" hash-object kani-compiler/src/kani_middle/resolve.rs)" = \
    764d99b132998c06f736558ddece910cf0ccb02f
git -C "$kani" diff --check
test "$(git -C "$kani" diff --name-only)" = \
    "kani-compiler/src/kani_middle/resolve.rs"
git -C "$kani" diff -- kani-compiler/src/kani_middle/resolve.rs \
    > "$out/path-public-source.patch"
if (cd "$kani" && cargo +"$toolchain" build-dev -- --locked) \
    > "$out/path-public-build.log" 2>&1; then
    echo 0 > "$out/path-public-build-exit.txt"
else
    code=$?
    echo "$code" > "$out/path-public-build-exit.txt"
    tail -n 100 "$out/path-public-build.log"
    exit "$code"
fi
test -x "$kani/target/kani/bin/kani-compiler"
test -x "$kani/target/kani/bin/kani-driver"
sha256sum "$kani/target/kani/bin/kani-compiler" > "$out/path-public-compiler.txt"

# The P6 runner uses historical arm labels original/public. Within this P9
# experiment ORIGINAL means the public-path baseline, not stock Kani.
python3 "$root/trait-lookup/p6_run.py" "$kani" "$fixture" \
    "$out/semantic/original" original "$kani_sha" \
    > "$out/path-public-semantic.log" 2>&1 || {
    cat "$out/path-public-semantic.log"
    exit 1
}
python3 "$regression_runner" "$kani" "$out/regression/original" original \
    > "$out/path-public-regression.log" 2>&1 || {
    cat "$out/path-public-regression.log"
    exit 1
}

# Source arm B: switch only its selected public associated-item lookup from
# formatted DefId names to the existing typed AssocKind member name.
python3 "$root/trait-lookup/p9_typed_patch.py" "$kani" "$kani_sha" \
    | tee "$out/typed-public.tsv"
git -C "$kani" diff --check
test "$(git -C "$kani" diff --name-only)" = \
    "kani-compiler/src/kani_middle/resolve.rs"
typed_blob="$(git -C "$kani" hash-object kani-compiler/src/kani_middle/resolve.rs)"
test "$typed_blob" != 764d99b132998c06f736558ddece910cf0ccb02f
echo "$typed_blob" > "$out/typed-source-blob.txt"
git -C "$kani" diff -- kani-compiler/src/kani_middle/resolve.rs \
    > "$out/typed-public-source.patch"
if (cd "$kani" && cargo +"$toolchain" build-dev -- --locked) \
    > "$out/typed-public-build.log" 2>&1; then
    echo 0 > "$out/typed-public-build-exit.txt"
else
    code=$?
    echo "$code" > "$out/typed-public-build-exit.txt"
    tail -n 100 "$out/typed-public-build.log"
    exit "$code"
fi
test -x "$kani/target/kani/bin/kani-compiler"
test -x "$kani/target/kani/bin/kani-driver"
sha256sum "$kani/target/kani/bin/kani-compiler" > "$out/typed-public-compiler.txt"
if cmp -s "$out/path-public-compiler.txt" "$out/typed-public-compiler.txt"; then
    echo "two source variants unexpectedly have the same Kani compiler digest" >&2
    exit 3
fi

# Historical arm label PUBLIC denotes typed-public in this P9 comparison.
python3 "$root/trait-lookup/p6_run.py" "$kani" "$fixture" \
    "$out/semantic/public" public "$kani_sha" \
    > "$out/typed-public-semantic.log" 2>&1 || {
    cat "$out/typed-public-semantic.log"
    exit 1
}
python3 "$regression_runner" "$kani" "$out/regression/public" public \
    > "$out/typed-public-regression.log" 2>&1 || {
    cat "$out/typed-public-regression.log"
    exit 1
}
python3 "$root/trait-lookup/p6_compare.py" "$out/semantic" \
    | tee "$out/semantic-comparison.log"
python3 "$root/trait-lookup/e2e_compare.py" "$out/regression" \
    | tee "$out/regression-comparison.log"
sha256sum "$out"/*-build.log "$out"/*-source.patch \
    > "$out/build-and-source-checksums.txt"
echo "P9_COMPLETE provider=$kani_sha comparisons=34"
