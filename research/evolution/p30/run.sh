#!/usr/bin/env bash
# Derived from A2 at fe330df9. Independent target directories via clean rebuilds.
set -euo pipefail
source evolution/p30/setup.sh "$1"
python3 -m unittest discover -s evolution/p30 -p test_check.py -v
export E7_SYSROOT="$SYSROOT" E7_MIR_OPT=3
chmod +x integration/rustc_wrapper.py

target_lib="$("$COMPILER" --print target-libdir)"
stock_hashes() {
  find "$target_lib" -maxdepth 1 -type f -name 'librustc_public*' -print0 | sort -z | xargs -0 -r sha256sum
}
stock_hashes > "$out/stock-before.txt"
test -s "$out/stock-before.txt"

# Record every supplied standard-library lockfile, independently of layout.
find "$SYSROOT/lib/rustlib/src/rust" -name Cargo.lock -type f -print0 | sort -z | xargs -0 -r sha256sum > "$out/std-lock-before.txt"
test -s "$out/std-lock-before.txt"
cp "$kani/Cargo.lock" "$out/workspace-Cargo.lock"
cp "$kani/tests/script-based-pre/cargo_autoharness_generics/generics.expected" "$out/expected.txt"

for arm in stock patched-original patched-migrated; do
  echo "BEGIN $arm $(date +%s)"
  git -C "$kani" restore -- kani-compiler/src/kani_middle/codegen_units.rs
  git -C "$kani" diff | cmp - "$out/setup.patch"
  rm -rf "$kani/target"
  unset RUSTC_WRAPPER E7_PATCHED_RLIB
  export E7_WRAPPER_LOG="$out/$arm-wrapper.tsv"
  : > "$E7_WRAPPER_LOG"
  if [ "$arm" = patched-original ]; then
    bash evolution/p30/provider.sh
    sha256sum "$RUNNER_TEMP/librustc_public.rlib" > "$out/patched-library.txt"
  fi
  if [ "$arm" != stock ]; then
    export E7_PATCHED_RLIB="$RUNNER_TEMP/librustc_public.rlib"
    export RUSTC_WRAPPER="$root/integration/rustc_wrapper.py"
  fi
  if [ "$arm" = patched-migrated ]; then
    path=kani-compiler/src/kani_middle/codegen_units.rs
    want=f9c78887cd322fe2bcb3b8c14940ab2b0206baf1
    if [ "$1" = landed ]; then
      if python3 integration/migrate.py "$kani" migrated /dev/null 2>"$out/guard"; then exit 1; fi
      grep -Fx 'Kani source mismatch' "$out/guard"
      git -C "$kani" apply "$root/evolution/p30/migration.diff"
      want=11a86dcad569be5db3ffca99aa7a02285a414f2b
    else
      python3 integration/migrate.py "$kani" migrated /dev/null
    fi
    test "$(git -C "$kani" hash-object "$path")" = "$want"
  fi
  git -C "$kani" diff --check
  git -C "$kani" diff > "$out/$arm-source.patch"
  rc=0
  build_client >"$out/$arm-build.log" 2>&1 || rc=$?
  echo "$rc" > "$out/$arm-build.status"
  tail -15 "$out/$arm-build.log"
  echo "BUILD $arm $rc $(date +%s)"
  cmp "$kani/Cargo.lock" "$out/workspace.lock"
  if [ "$rc" != 0 ]; then continue; fi
  test -x "$kani/target/kani/bin/kani-compiler"
  (cd "$kani/target/kani"; find bin lib playback no_core -type f -print0 | sort -z | xargs -0 sha256sum) > "$out/$arm-sysroot.txt"
  test -s "$out/$arm-sysroot.txt"
  if [ "$arm" = stock ]; then
    test ! -s "$E7_WRAPPER_LOG"
  else
    grep -Fx "$(printf 'kani_compiler\t%s' "$E7_PATCHED_RLIB")" "$E7_WRAPPER_LOG"
  fi
  unset RUSTC_WRAPPER E7_PATCHED_RLIB

  cp -r "$kani/tests/script-based-pre/autoharness_comptime_intrinsic" "$RUNNER_TEMP/$arm-extra"
  cp "$RUNNER_TEMP/$arm-extra/expected" "$out/extra.expected"
  (cd "$RUNNER_TEMP/$arm-extra"; PATH="$kani/scripts:$PATH" bash check.sh) > "$out/$arm-extra.log" 2>&1
  fixture="$RUNNER_TEMP/a2-fixture"
  rm -rf "$fixture"
  cp -a "$kani/tests/script-based-pre/cargo_autoharness_generics" "$fixture"
  (cd "$fixture"; cargo +"$channel" generate-lockfile --offline)
  cp "$fixture/Cargo.lock" "$out/$arm-Cargo.lock"
  (cd "$fixture"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$out/$arm-fixture.txt"
  set +e
  (cd "$fixture"; PATH="$kani/scripts:$PATH" CARGO_TARGET_DIR="$fixture/target" cargo +"$channel" kani autoharness -Z autoharness -Z function-contracts --output-format=regular) > "$out/$arm-verification.log" 2>&1
  rc=$?
  set -e
  echo "$rc" > "$out/$arm-exit.txt"
  echo "VERIFY $arm $rc $(date +%s)"
  cmp "$fixture/Cargo.lock" "$out/$arm-Cargo.lock"
  cmp "$kani/Cargo.lock" "$out/workspace-Cargo.lock"
  sha256sum -c "$out/std-lock-before.txt"
  stock_hashes > "$out/$arm-stock-after.txt"
  cmp "$out/stock-before.txt" "$out/$arm-stock-after.txt"

done
if [ "$1" = cross ] && ! grep -qx 0 "$out/stock-build.status"; then
  echo "Cross-pin stock build blocked. Inspect each status."
  exit 0
fi
for arm in patched-original patched-migrated; do
  cmp "$out/stock-Cargo.lock" "$out/$arm-Cargo.lock"
  cmp "$out/stock-fixture.txt" "$out/$arm-fixture.txt"
done
python3 "$root/evolution/p30/check.py" "$out"
