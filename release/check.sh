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
python3 -m unittest discover -s compatkit/tests
python3 -O -m unittest discover -s compatkit/tests
python3 -m pip wheel --no-build-isolation --no-deps --wheel-dir .. .
cd ..
python3 -m venv env
env/bin/python -m pip install --no-index --no-deps ./*.whl
env/bin/python -m pip check
env/bin/python - <<'PYTHON'
from importlib.metadata import distribution
from pathlib import Path

dist = distribution("rust-semantic-compatibility-kit")
if dist.metadata.get_all("License-Expression") != ["MIT"]:
    raise SystemExit("Expected MIT license expression")
if dist.metadata.get_all("License-File") != ["LICENSE"]:
    raise SystemExit("Missing or unexpected license file metadata")
notices = [f for f in dist.files or [] if str(f).endswith(".dist-info/licenses/LICENSE")]
if len(notices) != 1 or notices[0].read_binary() != Path("expected-license").read_bytes():
    raise SystemExit("Installed license differs from the approved notice")
print("MIT license verified in source archive and installed wheel")
PYTHON
cmd=env/bin/rust-semantic-compat
"$cmd" --help
examples=$(env/bin/python -c 'import pathlib, compatkit; print(pathlib.Path(compatkit.__file__).parent / "examples")')
cmp source/compatkit/examples/pinned-nightlies.json "$examples/pinned-nightlies.json"
if [[ ${1:-} == --offline ]]; then
    echo "Offline packaging only. Skipping real Rust execution."
    exit 0
fi
"$cmd" check "$examples/smoke.json" --out smoke
"$cmd" verify smoke
cp -R "$examples" altered
python3 - <<'PY'
import json
from pathlib import Path
path = Path("altered/smoke.json")
data = json.loads(path.read_text())
data["cases"][0]["expected"]["decisions"]["Alpha::r#async"] = 99
path.write_text(json.dumps(data))
PY
status=0
"$cmd" check altered/smoke.json --out wrong || status=$?
test "$status" = 1
"$cmd" verify wrong
python3 - <<'PY'
import json
from pathlib import Path
for name, outcome in (("smoke", "pass"), ("wrong", "semantic_regression")):
    counts = json.loads(Path(name, "report.json").read_text())["counts"]
    if counts != {outcome: 2}:
        raise SystemExit(f"{name}: unexpected outcomes {counts}")
PY
if [[ ${1:-} == --nightlies ]]; then
    "$cmd" check "$examples/pinned-nightlies.json" --out pinned
    "$cmd" verify pinned
fi
