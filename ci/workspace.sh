#!/usr/bin/env bash
# Build an independent two-member consumer in the runner's temp directory.
set -euo pipefail
dir=$1
mkdir -p "$dir"/{client,engine}/src
printf '[workspace]\nmembers = ["client","engine"]\nresolver = "2"\n' > "$dir/Cargo.toml"
for pkg in client engine; do
    printf '[package]\nname = "%s"\nversion = "0.1.0"\nedition = "2021"\n' "$pkg" > "$dir/$pkg/Cargo.toml"
done
printf '[dependencies]\nengine = { path = "../engine" }\n' >> "$dir/client/Cargo.toml"
echo 'pub fn value() -> u8 { 42 }' > "$dir/engine/src/lib.rs"
echo 'pub fn read() -> u8 { engine::value() }' > "$dir/client/src/lib.rs"
cargo +1.80.0 generate-lockfile --offline --manifest-path "$dir/Cargo.toml"
