#!/usr/bin/env bash
set -euo pipefail
out="$1"
root="$(pwd)"
work="$RUNNER_TEMP/smallvec-discovery"
mkdir -p "$work/src"
cp "$root/review/Cargo.toml" "$root/review/Cargo.lock" "$work/"
printf 'pub fn marker() {}\n' > "$work/src/lib.rs"
cargo +nightly-2026-11-23 fetch --locked --manifest-path "$work/Cargo.toml"
cargo +nightly-2026-11-23 metadata --locked --format-version 1 --manifest-path "$work/Cargo.toml" > "$out/library-metadata.json"
python3 - "$out" "$RUNNER_TEMP/feasibility.zip" <<'PY'
import hashlib, json, sys, zipfile
from pathlib import Path
out, archive = map(Path, sys.argv[1:])
assert hashlib.sha256(archive.read_bytes()).hexdigest() == "cd9f7a565e79aac168aa39df9c3f46ad2ac96408a38c066a4c63fc646a34393d"
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    def read(name):
        names = [n for n in z.namelist() if Path(n).name == name]
        assert len(names) == 1, name
        return z.read(names[0])
    assert read("revision.txt").strip() == b"2d442b591b8d7e928470da2f60707d9cf907e796"
    assert read("smallvec-lock-exit.txt").strip() == b"0"
    assert read("smallvec-exit.txt").strip() == b"1"
    assert not any(Path(n).name == "smallvec-lock-changed.txt" for n in z.namelist())
    for name in ("smallvec-Cargo.lock","smallvec-source-hashes.txt","smallvec-feasibility.log"):
        (out/name).write_bytes(read(name))
assert hashlib.sha256((out/"smallvec-Cargo.lock").read_bytes()).hexdigest() == "b3af81f1dfb000775e771550e8a0b7b14c3e7bd3e621ad819ef0c7cec0606192"
p = json.loads((out/"library-metadata.json").read_text())["packages"]
matches = [r for r in p if r["name"] == "smallvec" and r["version"] == "1.15.1"]
assert len(matches) == 1
(out/"source-path.txt").write_text(str(Path(matches[0]["manifest_path"]).parent)+"\n")
PY
python3 "$root/external-smallvec/check.py" "$out" --baseline-only
