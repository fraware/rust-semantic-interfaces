#!/usr/bin/env bash
set -euo pipefail
root=$PWD
out=$PWD/results
kani=$RUNNER_TEMP/kani
case "$1" in
  old|cross) pin=44fa79b62e665b75c4fcc18aa6d48e714ebc4690 ;;
  landed) pin=41d68eadd72031b231dca225189b4bf97a70f425 ;;
  pre) pin=8ce0d94a9885348d4df3b84a1e7a0c5c44ba6995 ;;
  fix) pin=5c7843c22cac3f5705a89084cb83d706f81d90d1 ;;
  *) exit 2 ;;
esac
date -u --iso-8601=seconds
git init -q "$kani"
git -C "$kani" fetch --depth=1 https://github.com/model-checking/kani.git "$pin"
git -C "$kani" checkout --detach FETCH_HEAD
test "$(git -C "$kani" rev-parse HEAD)" = "$pin"
git -C "$kani" rev-parse HEAD HEAD^{tree} HEAD:Cargo.lock > "$out/source"
git -C "$kani" remote add origin https://github.com/model-checking/kani.git
git -C "$kani" submodule update --init --depth=1 charon
git -C "$kani" submodule status charon > "$out/charon"
cp "$kani/Cargo.lock" "$out/workspace.lock"
if [ "$1" = cross ]; then
  sed -i 's/nightly-2026-11-23/nightly-2026-12-18/' "$kani/rust-toolchain.toml"
fi
git -C "$kani" diff > "$out/setup.patch"
channel=$(awk -F'"' '/^channel/{print $2}' "$kani/rust-toolchain.toml")
export RUSTUP_TOOLCHAIN="$channel"
rustup toolchain install "$channel" --profile minimal -c llvm-tools -c rustc-dev -c rust-src -c rustfmt --no-self-update
export COMPILER=$(rustup which --toolchain "$channel" rustc)
"$COMPILER" -vV | tee "$out/compiler"
export COMPILER_PIN=$(awk '/^commit-hash:/ {print $2}' "$out/compiler")
case "$1" in
  old) test "$COMPILER_PIN" = 137d1d49458b73b7b85d2c1599d8730886d65e47 ;;
  cross|landed|pre) test "$COMPILER_PIN" = 78147363537551730187a46a130ed2bc2b08a8bd ;;
  fix) test "$channel" = beta-2026-12-22 ;;
esac
export SYSROOT=$("$COMPILER" --print sysroot)
export LD_LIBRARY_PATH=$SYSROOT/lib
(cd "$kani" && bash scripts/setup/ubuntu/install_cbmc.sh)
cbmc --version | tee "$out/cbmc"
grep -E '^6\.11\.0([[:space:]]|$)' "$out/cbmc"
sha256sum "$(command -v cbmc)" > "$out/cbmc.sha"
build_client() {
  (cd "$kani"; cargo +"$channel" run --locked --target-dir target/tools -p build-kani -- build-dev -- --locked)
}
