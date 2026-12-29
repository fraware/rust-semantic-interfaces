#!/usr/bin/env bash
# Run from the standalone source root. The installed CLI runs outside it.
set -euo pipefail
python3 - <<'PYTHON'
import re
from pathlib import Path
from compatkit.schema import read_consumer_output

readme = Path("README.md").read_text()
example, = re.findall(r"```json\n(.*?)\n```", readme, re.S)
read_consumer_output(example.encode())
PYTHON
python3 -m unittest discover -s compatkit/tests
python3 -O -m unittest discover -s compatkit/tests
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
source_dir=$PWD
export source_dir
python3 -m pip wheel --no-build-isolation --no-deps --wheel-dir "$work" .
cd "$work"
python3 -m venv env
env/bin/python -m pip install --no-index --no-deps ./*.whl
env/bin/python -m pip check
env/bin/python - <<'PYTHON'
from importlib.metadata import distribution
import os
import tomllib
import compatkit
from pathlib import Path

dist = distribution("rust-semantic-compatibility-kit")
source = Path(os.environ["source_dir"])
payload = {str(f) for f in dist.files or [] if ".dist-info/" not in str(f)
           and "__pycache__/" not in str(f) and not str(f).startswith("../")}
expected = {str(p.relative_to(source)) for p in (source / "compatkit").glob("*.py")}
expected.update(str(p.relative_to(source)) for p in (source / "compatkit/examples").rglob("*")
                if p.is_file() and p.suffix in {".json", ".rs", ".py"})
if payload != expected or any(dist.locate_file(f).read_bytes() != (source / f).read_bytes()
                              for f in expected):
    raise SystemExit(f"Unexpected wheel payload: {payload ^ expected}")
print(f"Verified {len(expected)} kit files against source")
project = tomllib.loads((source / "pyproject.toml").read_text())["project"]
if dist.version != compatkit.__version__ or dist.version != project["version"]:
    raise SystemExit("Package version mismatch")
for field, expected in {
    "Summary": project["description"],
    "Author": project["authors"][0]["name"],
    "Requires-Python": project["requires-python"],
}.items():
    if dist.metadata.get(field) != expected:
        raise SystemExit(f"Unexpected {field}")
if dist.metadata.get_payload().strip() != (source / "README.md").read_text().strip():
    raise SystemExit("Wheel description differs from README")
if dist.metadata.get_all("License-Expression") != ["MIT"]:
    raise SystemExit("Expected MIT license expression")
if dist.metadata.get_all("License-File") != ["LICENSE"]:
    raise SystemExit("Missing or unexpected license file metadata")
notices = [f for f in dist.files or [] if str(f).endswith(".dist-info/licenses/LICENSE")]
if len(notices) != 1 or notices[0].read_binary() != (source / "LICENSE").read_bytes():
    raise SystemExit("Installed license differs from the approved notice")
print("MIT license verified in source archive and installed wheel")
PYTHON
cmd=env/bin/rust-semantic-compat
"$cmd" --help
examples=$(env/bin/python -c 'import pathlib, compatkit; print(pathlib.Path(compatkit.__file__).parent / "examples")')
cmp "$source_dir"/compatkit/examples/pinned-nightlies.json "$examples/pinned-nightlies.json"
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
    report = json.loads(Path(name, "report.json").read_text())
    counts = report["counts"]
    if report["comparisons"][0]["comparison"] != "same_observed":
        raise SystemExit(f"{name}: expected stable observations")
    if name == "wrong" and any(v["cases"][0]["mismatched_keys"] != ["Alpha::r#async"]
                               for v in report["variants"]):
        raise SystemExit("Negative control failed to isolate the changed decision")
    if counts != {outcome: 2}:
        raise SystemExit(f"{name}: unexpected outcomes {counts}")
PY
if [[ ${1:-} == --nightlies ]]; then
    "$cmd" check "$examples/pinned-nightlies.json" --out pinned
    "$cmd" verify pinned
fi

if [[ ${1:-} == --nightlies ]]; then
    printf '%s\n' '#![no_std]' 'pub fn describe(_: &dyn core::error::Error) {}' > lib.rs
    status=0
    "$cmd" compare lib.rs --before 1.80.0 --after 1.81.0 --out trial || status=$?
    test "$status" = 1
    "$cmd" verify trial/report
    python3 - <<'PYTHON'
import json
from pathlib import Path
root = Path("trial/report")
report = json.loads((root / "report.json").read_text())
before, after = [v["cases"][0] for v in report["variants"]]
if (before["status"] != "semantic_regression" or after["status"] != "pass"
        or before["observed"] != {"accepted": False, "error_codes": ["E0658"]}
        or report["comparisons"][0]["comparison"] != "different_observed"
        or 'observed ["E0658"]' not in (root / "report.md").read_text()):
    raise SystemExit("Unexpected core::error::Error availability")
PYTHON
    bash "$source_dir/ci/workspace.sh" "$work/demo"
    "$cmd" workspace "$work/demo/Cargo.toml" --before 1.80.0 --after 1.81.0 --out "$work/workspace"
    "$cmd" verify "$work/workspace/report"
    # Exercise the documented source commands in their own shell.
    cd "$source_dir"
    python3 - <<'PYTHON' > "$work/quickstart.sh"
import re
from pathlib import Path
comparison, smoke, control, pinned, tests = re.findall(r"```sh\n(.*?)\n```", Path("README.md").read_text(), re.S)
print(comparison, smoke, control, pinned, sep="\n")
PYTHON
    TMPDIR="$work" bash -eu "$work/quickstart.sh"
fi
