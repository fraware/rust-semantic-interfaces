#!/usr/bin/env bash
# Capture both outcomes even if the historical compiler crashes.
set -euo pipefail
source evolution/p30/setup.sh "$1"
if [[ $1 == fix ]]; then
  test "$COMPILER_PIN" = 0330530c07ef3492d26ed03e1ce1791ce82f60ad
fi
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
    # Keep the native reference on the unmodified pinned compiler. Collect
    # unstable layout diagnostics separately, including on the beta channel.
    "$COMPILER" --edition=2021 probe.rs -o native
    RUSTC_BOOTSTRAP=probe "$COMPILER" --crate-name probe --edition=2021 \
      -Zprint-type-sizes probe.rs -o diagnostic > sizes.txt
    rm diagnostic
    grep -F 'type: `Probe`: 8 bytes, alignment: 4 bytes' sizes.txt
    n=0
    ./native > native.log 2>&1 || n=$?
    rm native
    grep -Fx 'size=8 align=4' native.log
    if [[ $probe == third ]]; then
      test "$n" = 101
      grep -Fx third_false native.log
    else
      test "$n" = 0
    fi
    k=0
    "$kani/scripts/kani" --keep-temps probe.rs > kani.log 2>&1 || k=$?
    printf '%s %s\n' "$n" "$k" > status
    echo "$probe native=$n kani=$k"
    cat native.log
    tail -45 kani.log
    # A compiler panic is an observed historical outcome only for pre/roundtrip.
    case "$1/$probe" in
      pre/roundtrip) test "$k" = 1 && grep -Fq 'Kani unexpectedly panicked during compilation' kani.log || exit 1 ;;
      pre/second|fix/third) test "$k" = 1 && grep -Fq 'VERIFICATION:- FAILED' kani.log || exit 1 ;;
      pre/third|fix/second|fix/roundtrip) test "$k" = 0 && grep -Fq 'VERIFICATION:- SUCCESSFUL' kani.log || exit 1 ;;
      *) exit 2 ;;
    esac
    for f in *.goto *.out; do
      [[ -f "$f" ]] || continue
      cbmc "$f" --show-symbol-table > "$f.symbols" 2>"$f.stderr" || echo "symbol dump failed: $f"
      grep -m 3 -E 'Probe.*(pad|struct|union)' "$f.symbols" | cut -c1-400 || true
    done
  )
done
