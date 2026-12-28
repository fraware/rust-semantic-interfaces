#!/usr/bin/env bash
# Rebuild only rustc_public against pinned rustc-dev, not the complete compiler.
set -euo pipefail
repo_root="$(pwd)"
upstream="$RUNNER_TEMP/e5-upstream"
out="$repo_root/evidence-e5"
mkdir -p "$out"
pin=a27f10be2667d9e20097e243fd5e9c25c6b5c7fe
git init -q "$upstream"
git -C "$upstream" remote add origin https://github.com/rust-lang/rust.git
git -C "$upstream" sparse-checkout init --cone
git -C "$upstream" sparse-checkout set compiler/rustc_public
git -C "$upstream" -c protocol.version=2 fetch --depth=1 --filter=blob:none origin "$pin"
git -C "$upstream" checkout --detach FETCH_HEAD
python3 e5/apply.py "$upstream"
git -C "$upstream" diff --check
git -C "$upstream" diff > "$out/candidate.patch"
rustc="$E5_COMPILER"
sysroot="$E5_SYSROOT"
target_lib="$("$rustc" --print target-libdir)"
# Use sysroot-matched private dependencies; don't silently substitute Cargo versions.
externs=()
for dep in rustc_abi rustc_crate_store rustc_hir rustc_middle rustc_public_bridge rustc_span rustc_target scoped_tls serde tracing; do
    externs+=(--extern "$dep")
    find "$target_lib" -maxdepth 1 -name "lib$dep-*" -printf '%f\n'
done
"$rustc" --crate-name rustc_public --crate-type rlib --edition=2024 \
    '-Zcrate-attr=feature(rustc_private)' --cfg 'feature="rustc_internal"' \
    "${externs[@]}" -L "dependency=$target_lib" \
    "$upstream/compiler/rustc_public/src/lib.rs" -o "$out/librustc_public.rlib"
for name in consumer oracle; do
    "$rustc" --edition=2021 "e5/$name.rs" --extern "rustc_public=$out/librustc_public.rlib" \
        -L "native=$sysroot/lib" -L "dependency=$target_lib" -o "$out/$name"
    "$out/$name" "$repo_root/e5/fixture.rs" "$sysroot" | tee "$out/$name.tsv"
done
python3 - "$out" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
expected = {"clean", "direct", "hidden", "wrapper", "type_guard", "absent"}
for name, prefix in (("consumer", "E5"), ("oracle", "E5_ORACLE")):
    rows = [s.split("\t") for s in (p / (name+".tsv")).read_text().splitlines() if s.startswith(prefix+"\t")]
    assert len(rows) == len(expected) and {r[1] for r in rows} == expected, rows
    if name == "oracle":
        assert all(r[2:] == ["match"] for r in rows)
    else:
        assert next(r[2:] for r in rows if r[1]=="absent") == ["unavailable"]
print("E5: 6/6 public consumer cases; 6/6 internal-reference comparisons")
PY
