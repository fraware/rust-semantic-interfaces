"""Run the public check-fix command with value-only and ownership-aware tests."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from native_fix import source


def experiment(root, alias, ownership):
    version = "1.101.0"
    package = root / "example"
    (package / "src").mkdir(parents=True)
    manifest = package / "Cargo.toml"
    manifest.write_text('[package]\nname="probe"\nversion="0.1.0"\nedition="2021"\n')
    code = source("rc", alias)
    if ownership:
        code += "#[test] fn ownership() { assert_eq!(sample().1, 0); }\n"
    path = package / "src/lib.rs"
    path.write_text(code)
    subprocess.run(["cargo", "+" + version, "generate-lockfile", "--offline"], cwd=package,
                   check=True, timeout=60)
    out = root / "evidence"
    cmd = [sys.executable, "-m", "compatkit", "check-fix", str(manifest), "--toolchain",
           version, "--lint", "clippy::manual_repeat_n", "--out", str(out)]
    proc = subprocess.run(cmd, timeout=300)
    report = json.loads((out / "behavior.json").read_text())
    changed = ownership and not alias
    expected = "regression" if changed else "tests_passed"
    if (proc.returncode != int(changed) or report["status"] != expected
            or sorted(report["names"]) != (["ownership", "value"] if ownership else ["value"])
            or report["failed"] != (["ownership"] if changed else [])
            or not report["compiled"] or path.read_text() != code):
        raise RuntimeError(f"unexpected contract result: {report['status']}")
    return dict(ownership=ownership, retained=alias, status=expected, commit=report["commit"],
                sha256=report["edited_sha256"], failed=report["failed"])


if __name__ == "__main__":
    for alias in (False, True):
        for ownership in (False, True):
            with tempfile.TemporaryDirectory() as work:
                print("CONTRACT", json.dumps(experiment(Path(work), alias, ownership)), flush=True)
