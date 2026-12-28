#!/usr/bin/env bash
# A2: three clean builds on the same runner. Preserve failure evidence.
set -euo pipefail
out="$1"
root="$(pwd)"
kani="$RUNNER_TEMP/a4-kani"
pin=5cc279ed661517b473331148347c7c8c72523c9e
unset RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER E7_PATCHED_RLIB
git init -q "$kani"
git -C "$kani" remote add origin https://github.com/model-checking/kani.git
git -C "$kani" fetch --depth=1 origin "$pin"
git -C "$kani" checkout --detach FETCH_HEAD
test "$(git -C "$kani" rev-parse HEAD)" = "$pin"
git -C "$kani" submodule update --init --depth=1 charon
test "$(git -C "$kani/charon" rev-parse HEAD)" = 01d8875fd599a2a38f56fb96fed6880b8492fb09
git -C "$kani" submodule status charon > "$out/charon.txt"
git -C "$kani" rev-parse HEAD > "$out/kani-revision.txt"
rustup component add --toolchain nightly-2026-11-23 rust-src llvm-tools rustfmt
(cd "$kani"; bash scripts/setup/ubuntu/install_cbmc.sh)
cbmc --version | tee "$out/cbmc-version.txt"
grep -E '^6\.11\.0([[:space:]]|$)' "$out/cbmc-version.txt"
sha256sum "$(command -v cbmc)" > "$out/cbmc-hash.txt"
target_lib="$("$COMPILER" --print target-libdir)"
stock_hashes() {
  find "$target_lib" -maxdepth 1 -type f -name 'librustc_public*' -print0 | sort -z | xargs -0 -r sha256sum
}
stock_hashes > "$out/stock-before.txt"
test -s "$out/stock-before.txt"
sha256sum "$out/librustc_public.rlib" > "$out/patched-library.txt"
# Record every supplied standard-library lockfile, independently of layout.
find "$SYSROOT/lib/rustlib/src/rust" -name Cargo.lock -type f -print0 | sort -z | xargs -0 -r sha256sum > "$out/std-lock-before.txt"
test -s "$out/std-lock-before.txt"
cp "$kani/Cargo.lock" "$out/workspace-Cargo.lock"
cp "$kani/tests/script-based-pre/cargo_autoharness_generics/generics.expected" "$out/expected.txt"
export E7_SYSROOT="$SYSROOT"
export E7_MIR_OPT=3
chmod +x "$root/integration/rustc_wrapper.py"
# Freeze order before measuring. Each matrix runner is a matched block.
printf '%s\n' "$BLOCK" "$ARM_ORDER" "$MODE" > "$out/design.txt"
(lscpu; free -b; uname -a; cat /etc/os-release; /usr/bin/time --version) > "$out/environment.txt"
export CARGO_BUILD_JOBS=2
export RAYON_NUM_THREADS=2
(cd "$kani"; cargo +nightly-2026-11-23 fetch --locked) > "$out/fetch.log" 2>&1
read -r -a arms <<< "$ARM_ORDER"
if [ "$MODE" = fixture ]; then
  test "${#arms[@]}" = 3
  test "$(printf '%s\n' "${arms[@]}" | sort | paste -sd ' ')" = "patched-migrated patched-original stock"
else
  test "$MODE" = feasibility
  test "$ARM_ORDER" = stock
fi
for arm in "${arms[@]}"; do
  git -C "$kani" restore -- kani-compiler/src/kani_middle/codegen_units.rs
  git -C "$kani" diff --exit-code
  rm -rf "$kani/target"
  unset RUSTC_WRAPPER E7_PATCHED_RLIB
  export E7_WRAPPER_LOG="$out/$arm-wrapper.tsv"
  : > "$E7_WRAPPER_LOG"
  if [ "$arm" != stock ]; then
    export E7_PATCHED_RLIB="$out/librustc_public.rlib"
    export RUSTC_WRAPPER="$root/integration/rustc_wrapper.py"
  fi
  if [ "$arm" = patched-migrated ]; then
    python3 "$root/integration/migrate.py" "$kani" migrated /dev/null
    test "$(git -C "$kani" diff --name-only)" = kani-compiler/src/kani_middle/codegen_units.rs
  fi
  git -C "$kani" diff --check
  git -C "$kani" diff > "$out/$arm-source.patch"
  (cd "$kani"; /usr/bin/time -o "$out/$arm-build-time.tsv" -f '%e\t%U\t%S\t%M\t%x' cargo +nightly-2026-11-23 run --locked --target-dir target/tools -p build-kani -- build-dev -- --locked) 2>&1 | tee "$out/$arm-build.log"
  cmp "$kani/Cargo.lock" "$out/workspace-Cargo.lock"
  test -x "$kani/target/kani/bin/kani-compiler"
  (cd "$kani/target/kani"; find bin lib playback no_core -type f -print0 | sort -z | xargs -0 sha256sum) > "$out/$arm-sysroot.txt"
  test -s "$out/$arm-sysroot.txt"
  if [ "$arm" = stock ]; then
    test ! -s "$E7_WRAPPER_LOG"
  else
    grep -Fx "$(printf 'kani_compiler\t%s' "$E7_PATCHED_RLIB")" "$E7_WRAPPER_LOG"
  fi
  unset RUSTC_WRAPPER E7_PATCHED_RLIB
  if [ "$MODE" = feasibility ]; then
    bash "$root/application-cost/feasibility.sh" "$out" "$kani"
    cmp "$kani/Cargo.lock" "$out/workspace-Cargo.lock"
    sha256sum -c "$out/std-lock-before.txt"
    stock_hashes > "$out/$arm-stock-after.txt"
    cmp "$out/stock-before.txt" "$out/$arm-stock-after.txt"
    continue
  fi
  fixture="$RUNNER_TEMP/a4-fixture"
  rm -rf "$fixture"
  cp -a "$kani/tests/script-based-pre/cargo_autoharness_generics" "$fixture"
  (cd "$fixture"; cargo +nightly-2026-11-23 generate-lockfile --offline)
  cp "$fixture/Cargo.lock" "$out/$arm-Cargo.lock"
  (cd "$fixture"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$out/$arm-fixture.txt"
  for phase in cold warmup warm; do
    # Fresh fixture target at cold start; same target thereafter.
    set +e
    (cd "$fixture"; PATH="$kani/scripts:$PATH" CARGO_TARGET_DIR="$fixture/target" CARGO_NET_OFFLINE=true \
      /usr/bin/time -o "$out/$arm-$phase-time.tsv" -f '%e\t%U\t%S\t%M\t%x' \
      timeout --kill-after=15s 240s cargo +nightly-2026-11-23 kani autoharness -Z autoharness -Z function-contracts --output-format=regular) \
      > "$out/$arm-$phase-verification.log" 2>&1
    rc=$?
    set -e
    echo "$rc" > "$out/$arm-$phase-exit.txt"
    # Preserve all raw outcomes, even unexpected exit. Compare after each block.
    cmp "$fixture/Cargo.lock" "$out/$arm-Cargo.lock"
  done
  cmp "$fixture/Cargo.lock" "$out/$arm-Cargo.lock"
  cmp "$kani/Cargo.lock" "$out/workspace-Cargo.lock"
  sha256sum -c "$out/std-lock-before.txt"
  stock_hashes > "$out/$arm-stock-after.txt"
  cmp "$out/stock-before.txt" "$out/$arm-stock-after.txt"
done
if [ "$MODE" = fixture ]; then
for arm in patched-original patched-migrated; do
  cmp "$out/stock-Cargo.lock" "$out/$arm-Cargo.lock"
  cmp "$out/stock-fixture.txt" "$out/$arm-fixture.txt"
done
python3 "$root/application-cost/check-block.py" "$out"
fi
