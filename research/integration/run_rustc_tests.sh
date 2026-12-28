#!/usr/bin/env bash
set -euo pipefail
upstream="$1"
out="$2"
root="$(pwd)"
export E7_SYSROOT="$SYSROOT"
# Execute selected exact upstream run-pass sources directly, not through compiletest.
for name in smir_internal check_trait_queries check_generics; do
  src="$upstream/tests/ui-fulldeps/rustc_public/$name.rs"
  git -C "$upstream" hash-object "tests/ui-fulldeps/rustc_public/$name.rs" | tee "$out/$name.blob.txt"
  for variant in original patched; do
    mkdir -p "$out/native-$name-$variant"
    extra=()
    if [ "$variant" = patched ]; then extra=(--extern "rustc_public=$out/librustc_public.rlib"); fi
    "$COMPILER" --edition=2021 "$src" "${extra[@]}" -L "native=$SYSROOT/lib" -o "$out/native-$name-$variant/test"
    (cd "$out/native-$name-$variant"; ./test) > "$out/$name-$variant.log" 2>&1
    printf '%s\t%s\tpass\n' "$name" "$variant" | tee -a "$out/native.tsv"
  done
done
mkdir -p "$out/new-regression"
"$COMPILER" --edition=2021 "$root/integration/check_required_consts.rs" --extern "rustc_public=$out/librustc_public.rlib" \
  -L "native=$SYSROOT/lib" -o "$out/new-regression/test"
(cd "$out/new-regression"; ./test) | tee "$out/regression.tsv"
test "$(grep -c '^REGRESSION' "$out/regression.tsv")" = 4
