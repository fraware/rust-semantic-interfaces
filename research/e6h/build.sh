#!/usr/bin/env bash
set -euo pipefail
root="$(pwd)"
out="$root/evidence-e6h"
mkdir -p "$out"
upstream="$RUNNER_TEMP/e6h-upstream"
git init -q "$upstream"
git -C "$upstream" remote add origin https://github.com/rust-lang/rust.git
git -C "$upstream" sparse-checkout init --cone
git -C "$upstream" sparse-checkout set compiler/rustc_public
git -C "$upstream" -c protocol.version=2 fetch --depth=1 --filter=blob:none origin "$COMPILER_PIN"
git -C "$upstream" checkout --detach FETCH_HEAD
python3 e6b/apply.py "$upstream" "$COMPILER_PIN"
python3 e6e/apply_lazy.py "$upstream" "$COMPILER_PIN"
python3 e6h/apply_availability.py "$upstream" "$COMPILER_PIN"
git -C "$upstream" diff --check
git -C "$upstream" diff > "$out/candidate.patch"
target_lib="$("$COMPILER" --print target-libdir)"
externs=()
for dep in rustc_abi rustc_crate_store rustc_hir rustc_middle rustc_public_bridge rustc_span rustc_target scoped_tls serde tracing; do
  externs+=(--extern "$dep")
done
"$COMPILER" --crate-name rustc_public --crate-type rlib --edition=2024 -Copt-level=3 \
  '-Zcrate-attr=feature(rustc_private)' --cfg 'feature="rustc_internal"' \
  "${externs[@]}" -L "dependency=$target_lib" \
  "$upstream/compiler/rustc_public/src/lib.rs" -o "$out/librustc_public.rlib"
curl --fail --silent --show-error --location --retry 2 \
  https://raw.githubusercontent.com/model-checking/kani/5cc279ed661517b473331148347c7c8c72523c9e/kani-compiler/src/kani_middle/codegen_units.rs -o "$out/kani-source.rs"
python3 e6b/extract.py "$out/kani-source.rs" "$out/extracted" "$COMPILER_PIN"
export E6B_EXTRACT="$out/extracted"
python3 - "$E6B_EXTRACT" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]); s=(p/"migrated.rs").read_text()
assert s.count("crate::classify_public(")==1
(p/"lazy.rs").write_text(s.replace("crate::classify_public(","crate::classify_lazy(",1))
PY
diff -u "$out/extracted/original.rs" "$out/extracted/migrated.rs" > "$out/worklist.patch" || test "$?" -eq 1


python3 e6f/instrument.py "$E6B_EXTRACT"
python3 - "$E6B_EXTRACT" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=(p/"lazy.rs").read_text()
old="crate::classify_lazy(tcx, rustc_internal::stable(def_id), args).unwrap_or(true)"
new="crate::classify_lazy(tcx, rustc_internal::stable(def_id), args).unwrap_or_else(|| body_has_generic_const_block(tcx, body, args))"
assert s.count(old)==1
(p/"hybrid.rs").write_text(s.replace(old,new,1))
PY

"$COMPILER" --edition=2021 -Copt-level=3 e6h/driver.rs --extern "rustc_public=$out/librustc_public.rlib" \
  -L "native=$SYSROOT/lib" -L "dependency=$target_lib" -o "$out/driver"
"$COMPILER" --edition=2021 -Copt-level=3 e6h/boundary.rs --extern "rustc_public=$out/librustc_public.rlib" \
  -L "native=$SYSROOT/lib" -L "dependency=$target_lib" -o "$out/boundary"
"$out/boundary" "$root/e6h/fixture.rs" "$SYSROOT" | tee "$out/boundary.tsv"
work="$RUNNER_TEMP/e6h-cargo"
mkdir -p "$work/src"
cat > "$work/Cargo.toml" <<'EOF'
[package]
name = "semantic-interface-profile"
version = "0.0.0"
edition = "2021"
[dependencies]
arrayvec = "=0.7.6"
smallvec = { version = "=1.15.1", features = ["const_generics", "const_new"] }
num-traits = "=0.2.19"
EOF
printf '%s\n' 'pub fn marker() {}' > "$work/src/lib.rs"
cp e6f/Cargo.lock "$work/Cargo.lock"
cp "$work/Cargo.lock" "$out/Cargo.lock"
cp "$work/Cargo.toml" "$out/Cargo.toml"
chmod +x e6f/capture.py
export PROFILE_CAPTURE="$out"
export RUSTC_WRAPPER="$root/e6f/capture.py"
export RUSTFLAGS="-Zmir-opt-level=3"
cargo +nightly-2026-11-23 check --locked --manifest-path "$work/Cargo.toml"
unset RUSTC_WRAPPER
python3 e6f/replay.py "$out"
python3 e6h/summarize.py "$out"
