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

export E7_MIR_OPT=3
case "$MODE" in
suite) ;;
pipeline)
  rustup component add --toolchain nightly-2026-11-23 rust-src llvm-tools rustfmt
  (cd "$kani"; bash scripts/setup/ubuntu/install_cbmc.sh)
  cbmc --version | tee "$out/cbmc-version.txt"
  grep -E '^6\.11\.0([[:space:]]|$)' "$out/cbmc-version.txt"
  export PATH="$kani/scripts:$PATH"
  ;;
*) exit 2;;
esac
for variant in original migrated; do
  python3 "$root/integration/migrate.py" "$kani" "$variant" "$root/integration/kani_test.rs"
  git -C "$kani" diff --check
  git -C "$kani" diff -- kani-compiler/src/kani_middle/codegen_units.rs > "$out/kani-$variant.patch"
  if [ "$MODE" = suite ]; then
    (cd "$kani"; cargo +nightly-2026-11-23 test --locked -p kani-compiler --bin kani-compiler -- --test-threads=1) 2>&1 | tee "$out/$variant-suite.log"
  else
    # Build-dev is the pinned project's own binary/sysroot builder. The binary
    # build is locked; the upstream sysroot builder controls its own Cargo flags.
    (cd "$kani"; cargo +nightly-2026-11-23 build-dev -- --locked) 2>&1 | tee "$out/$variant-build.log"
    test -x "$kani/target/kani/bin/kani-compiler"
    sha256sum "$kani/target/kani/bin/kani-compiler" | tee "$out/$variant-binary.txt"
    fixture="$RUNNER_TEMP/autoharness-$variant"
    cp -a "$kani/tests/script-based-pre/cargo_autoharness_generics" "$fixture"
    # Separate clean projects and target directories for both runs.
    set +e
    (cd "$fixture"; CARGO_TARGET_DIR="$fixture/target" cargo +nightly-2026-11-23 kani autoharness -Z autoharness -Z function-contracts --output-format=regular) > "$out/$variant-verification.log" 2>&1
    rc=$?
    set -e
    echo "$rc" > "$out/$variant-exit.txt"
    cat "$out/$variant-verification.log"
    cp "$fixture/expected" "$out/expected.txt" 2>/dev/null || cp "$fixture/generics.expected" "$out/expected.txt"
    if test -f "$fixture/Cargo.lock"; then cp "$fixture/Cargo.lock" "$out/$variant-Cargo.lock"; fi
    python3 "$root/verification/check.py" pipeline "$out" "$variant"
  fi
done
python3 "$root/verification/check.py" "$MODE" "$out"
test "$(wc -l < "$out/wrapper.tsv")" -ge 2
git -C "$kani" diff -- Cargo.lock > "$out/workspace-lock.diff.txt"
