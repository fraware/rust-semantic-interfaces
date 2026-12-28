#!/usr/bin/env bash
set -euo pipefail
root="$(pwd)"
out="$root/evidence-e6"
mkdir -p "$out"
# E5 rebuilds actual rustc_public and runs its own separate acceptance tests.
bash e5/build.sh
kani=5cc279ed661517b473331148347c7c8c72523c9e
curl --fail --silent --show-error --location --retry 2 \
  "https://raw.githubusercontent.com/model-checking/kani/$kani/kani-compiler/src/kani_middle/codegen_units.rs" \
  -o "$out/kani-source.rs"
python3 e6/extract.py "$out/kani-source.rs" "$out/kani-extract.rs"
export E6_KANI_EXTRACT="$out/kani-extract.rs"
target_lib="$("$E5_COMPILER" --print target-libdir)"
"$E5_COMPILER" --edition=2021 e6/driver.rs \
  --extern "rustc_public=$root/evidence-e5/librustc_public.rlib" \
  -L "native=$E5_SYSROOT/lib" -L "dependency=$target_lib" -o "$out/driver"
for opt in 0 3; do
  "$out/driver" "$root/e6/fixture.rs" "$E5_SYSROOT" "$opt" | tee "$out/mir-$opt.tsv"
done
python3 - "$out" <<'PY'
import pathlib, sys
out=pathlib.Path(sys.argv[1])
names={"clean","direct","hidden","type_guard","mixed","associated","wrapper","nested","nongeneric"}
for opt in (0,3):
    lines=(out/f"mir-{opt}.tsv").read_text().splitlines()
    rows=[l.split("\t") for l in lines if l.startswith("E6\t")]
    assert len(rows)==18 and {(r[1],r[2]) for r in rows}=={(n,m) for n in names for m in ("identity","concrete")},rows
    assert all(r[3] in ("true","false") and r[4]==f"Some({r[3]})" for r in rows)
    assert lines.count("E6_UNAVAILABLE\tabsent\tNone")==1
print("E6: 36/36 exact Kani helper comparisons; 2/2 unavailable cases")
PY
