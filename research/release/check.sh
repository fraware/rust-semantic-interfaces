#!/usr/bin/env bash
# Exercise the exact source export, then the wheel outside the checkout.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 release/export.py "$work/source.zip"
python3 release/export.py "$work/repeat.zip"
cmp "$work/source.zip" "$work/repeat.zip"
cp release/LICENSE "$work/expected-license"
cd "$work"
python3 -m zipfile -e source.zip source
cmp expected-license source/LICENSE
cd source
bash ci/check.sh "$@"
