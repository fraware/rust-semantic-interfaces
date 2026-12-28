#!/usr/bin/env bash
# Native stage-2 compiler build/test, not the earlier rlib substitution.
set -euo pipefail
root="$(pwd)"
out="$root/evidence-bootstrap"
upstream="$RUNNER_TEMP/rust-bootstrap"
pin=137d1d49458b73b7b85d2c1599d8730886d65e47
mkdir -p "$out"
git rev-parse HEAD > "$out/revision.txt"
df -h > "$out/disk-before.txt"
free -h > "$out/memory.txt"
nproc > "$out/cpus.txt"
# These are unused preinstalled SDKs on this disposable Ubuntu runner only.
sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc
df -h > "$out/disk-after-cleanup.txt"
git init -q "$upstream"
git -C "$upstream" remote add origin https://github.com/rust-lang/rust.git
git -C "$upstream" -c protocol.version=2 fetch --depth=64 --filter=blob:none origin "$pin"
git -C "$upstream" checkout --detach FETCH_HEAD
test "$(git -C "$upstream" rev-parse HEAD)" = "$pin"
git -C "$upstream" rev-parse HEAD > "$out/upstream-revision.txt"
test "$(git -C "$upstream" hash-object compiler/rustc_public/src/crate_def.rs)" = 6f641b2a28753397e4f5b61fcf5e4ea6ba2bb09c
test "$(git -C "$upstream" hash-object compiler/rustc_public/src/compiler_interface.rs)" = d8021447be79d0955876120bcc5481829eac68b4
git -C "$upstream" apply --check "$root/review/candidate.patch"
git -C "$upstream" apply "$root/review/candidate.patch"
git -C "$upstream" diff --check
git -C "$upstream" diff > "$out/candidate.patch"
cp "$root/integration/check_required_consts.rs" "$upstream/tests/ui-fulldeps/rustc_public/private_required_consts.rs"
cp "$root/bootstrap/private_required_consts_boundary.rs" "$upstream/tests/ui-fulldeps/rustc_public/private_required_consts_boundary.rs"
cp "$root/bootstrap/bootstrap.toml" "$upstream/bootstrap.toml"
cp "$upstream/bootstrap.toml" "$out/bootstrap.toml"
find "$upstream/tests/ui-fulldeps/rustc_public" -maxdepth 1 -name '*.rs' -printf '%f\n' | sort > "$out/test-sources.txt"
sha256sum "$upstream/tests/ui-fulldeps/rustc_public"/private_required_consts*.rs > "$out/regression-hashes.txt"
# Build Rust from source via the project's own bootstrap and use the native test
# harness. Downloaded CI LLVM is intentional; downloaded rustc is disabled.
cd "$upstream"
unset RUSTUP_TOOLCHAIN RUSTC_WRAPPER RUSTC RUSTFLAGS CARGO_ENCODED_RUSTFLAGS
# This is a pinned upstream checkout in third-party CI, not a rust-lang PR merge.
# Use the upstream bootstrap's documented local-history selection semantics.
unset GITHUB_ACTIONS
git rev-parse HEAD^1 > "$out/upstream-first-parent.txt"
git log -1 --format='%H %ae' > "$out/upstream-author.txt"
set +e
python3 x.py test --stage 2 tests/ui-fulldeps/rustc_public 2>&1 | tee "$out/compiletest.log"
rc=${PIPESTATUS[0]}
set -e
printf '%s\n' "$rc" > "$out/bootstrap-exit.txt"
df -h > "$out/disk-final.txt"
if [ -x build/x86_64-unknown-linux-gnu/stage2/bin/rustc ]; then
  build/x86_64-unknown-linux-gnu/stage2/bin/rustc -vV > "$out/stage2-version.txt"
  sha256sum build/x86_64-unknown-linux-gnu/stage2/bin/rustc > "$out/stage2-hash.txt"
fi
git submodule status > "$out/submodules.txt"
if [ "$rc" != 0 ]; then exit "$rc"; fi
test -s "$out/stage2-version.txt"
python3 "$root/bootstrap/check.py" "$out"
