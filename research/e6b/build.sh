#!/usr/bin/env bash
set -euo pipefail
root="$(pwd)"
out="$root/evidence-e6b"
mkdir -p "$out"
upstream="$RUNNER_TEMP/e6b-upstream"
git init -q "$upstream"
git -C "$upstream" remote add origin https://github.com/rust-lang/rust.git
git -C "$upstream" sparse-checkout init --cone
git -C "$upstream" sparse-checkout set compiler/rustc_public
git -C "$upstream" -c protocol.version=2 fetch --depth=1 --filter=blob:none origin "$COMPILER_PIN"
git -C "$upstream" checkout --detach FETCH_HEAD
python3 e6b/apply.py "$upstream" "$COMPILER_PIN"
git -C "$upstream" diff --check
git -C "$upstream" diff > "$out/candidate.patch"
target_lib="$("$COMPILER" --print target-libdir)"
externs=()
for dep in rustc_abi rustc_crate_store rustc_hir rustc_middle rustc_public_bridge rustc_span rustc_target scoped_tls serde tracing; do
  externs+=(--extern "$dep")
done
"$COMPILER" --crate-name rustc_public --crate-type rlib --edition=2024 \
  '-Zcrate-attr=feature(rustc_private)' --cfg 'feature="rustc_internal"' \
  "${externs[@]}" -L "dependency=$target_lib" \
  "$upstream/compiler/rustc_public/src/lib.rs" -o "$out/librustc_public.rlib"
curl --fail --silent --show-error --location --retry 2 \
  https://raw.githubusercontent.com/model-checking/kani/5cc279ed661517b473331148347c7c8c72523c9e/kani-compiler/src/kani_middle/codegen_units.rs -o "$out/kani-source.rs"
python3 e6b/extract.py "$out/kani-source.rs" "$out/extracted" "$COMPILER_PIN"
export E6B_EXTRACT="$out/extracted"
diff -u "$out/extracted/original.rs" "$out/extracted/migrated.rs" > "$out/worklist.patch" || test "$?" -eq 1
"$COMPILER" --edition=2021 e6b/driver.rs --extern "rustc_public=$out/librustc_public.rlib" \
  -L "native=$SYSROOT/lib" -L "dependency=$target_lib" -o "$out/driver"
for opt in 0 3; do
  "$out/driver" "$root/e6b/fixture.rs" "$SYSROOT" "$opt" | tee "$out/mir-$opt.tsv"
done
python3 - "$out" <<'PY'
import pathlib,sys
p=pathlib.Path(sys.argv[1])
expected={"clean","direct","hidden","wrapper","type_guard","nested","closure_guard","closure_clean","async_guard","async_clean"}
for opt in (0,3):
    rows=[line.split("\t") for line in (p/f"mir-{opt}.tsv").read_text().splitlines()]
    roots=[r for r in rows if r[0]=="ROOT"]
    assert len(roots)==10 and {r[1] for r in roots}==expected
    assert all(r[2]==r[3]==r[4] for r in roots)
    owners=[r for r in rows if r[0]=="OWNER"]
    assert len({r[2] for r in owners})==len(owners)
    assert all(r[4]==f"Some({r[3]})" for r in owners)
    assert sum(r[1]=="closure" for r in owners)>=2 and sum(r[1]=="coroutine" for r in owners)>=2
    assert ["UNAVAILABLE","bodyless-method","ADT"] in rows
    print(f"MIR {opt}: {len(roots)} worklist comparisons, {len(owners)} nested owner comparisons")
print("E6b complete")
PY
