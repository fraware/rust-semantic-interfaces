#!/usr/bin/env bash
# Capture both outcomes even if the historical compiler crashes.
set -euo pipefail
source evolution/p30/setup.sh "$1"
build_client > "$out/build.log" 2>&1 || { tail -40 "$out/build.log"; exit 1; }
cmp "$out/workspace.lock" "$kani/Cargo.lock"
for probe in second third roundtrip; do
  (
    mkdir "$out/$probe"
    cd "$out/$probe"
    # Materialize the same source for both executors.
    sed -e "s/cfg($probe)/cfg(all())/" -e 's/cfg(second)\|cfg(third)\|cfg(roundtrip)/cfg(any())/g' "$root/evolution/p31/layout.rs" > probe.rs
    test "$(grep -Fc '#[cfg(all())]' probe.rs)" = 1
    sha256sum probe.rs
    "$COMPILER" --edition=2021 -Zprint-type-sizes probe.rs -o native > sizes.txt
    grep 'type: .*Probe' sizes.txt
    n=0
    ./native > native.log 2>&1 || n=$?
    rm native
    k=0
    "$kani/scripts/kani" --keep-temps probe.rs > kani.log 2>&1 || k=$?
    printf '%s %s\n' "$n" "$k" > status
    echo "$probe native=$n kani=$k"
    cat native.log
    tail -45 kani.log
    for f in *.goto *.out; do
      [[ -f "$f" ]] || continue
      cbmc "$f" --show-symbol-table > "$f.symbols" 2>"$f.stderr" || echo "symbol dump failed: $f"
      grep -m 3 -E 'Probe.*(pad|struct|union)' "$f.symbols" | cut -c1-400 || true
    done
  )
done
