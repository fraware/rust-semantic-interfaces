#!/usr/bin/env bash
# Stock-only feasibility; no comparative performance inference.
set -euo pipefail
out="$1"
kani="$2"
root="$(pwd)"
work="$RUNNER_TEMP/a4-library-discovery"
mkdir -p "$work/src"
cp "$root/review/Cargo.toml" "$root/review/Cargo.lock" "$work/"
printf 'pub fn marker() {}\n' > "$work/src/lib.rs"
cargo +nightly-2026-11-23 fetch --locked --manifest-path "$work/Cargo.toml"
cargo +nightly-2026-11-23 metadata --locked --format-version 1 --manifest-path "$work/Cargo.toml" > "$out/library-metadata.json"
python3 - "$out/library-metadata.json" <<'PY' > "$out/library-paths.tsv"
import json, sys
from pathlib import Path
p = json.load(open(sys.argv[1]))["packages"]
for name, version, features in [("arrayvec", "0.7.6", ""), ("smallvec", "1.15.1", "const_generics,const_new"), ("num-traits", "0.2.19", "")]:
    rows = [r for r in p if r["name"] == name and r["version"] == version]
    assert len(rows) == 1, (name, version)
    print(name, version, Path(rows[0]["manifest_path"]).parent, features or "-", sep="\t")
PY
while IFS=$'\t' read -r name version src features; do
  fixture="$RUNNER_TEMP/a4-library-$name"
  rm -rf "$fixture"
  cp -a "$src" "$fixture"
  # Standalone crate lock can differ from the E7 dependent-workspace lock.
  # Record actual standalone resolution before execution; do not time against it yet.
  (cd "$fixture"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$out/$name-source-hashes.txt"
  set +e
  (cd "$fixture"; timeout --kill-after=15s 120s cargo +nightly-2026-11-23 generate-lockfile) > "$out/$name-lock.log" 2>&1
  lock_rc=$?
  set -e
  printf '%s\n' "$lock_rc" > "$out/$name-lock-exit.txt"
  if [ "$lock_rc" != 0 ]; then continue; fi
  cp "$fixture/Cargo.lock" "$out/$name-Cargo.lock"
  args=()
  if [ "$features" != - ]; then args+=(--features "$features"); fi
  set +e
  (cd "$fixture"; PATH="$kani/scripts:$PATH" CARGO_TARGET_DIR="$fixture/target" \
      timeout --kill-after=15s 180s cargo +nightly-2026-11-23 kani autoharness -Z autoharness -Z function-contracts --output-format=regular "${args[@]}") > "$out/$name-feasibility.log" 2>&1
  rc=$?
  set -e
  printf '%s\n' "$rc" > "$out/$name-exit.txt"
  cmp "$fixture/Cargo.lock" "$out/$name-Cargo.lock" || printf 'changed\n' > "$out/$name-lock-changed.txt"
done < "$out/library-paths.tsv"
