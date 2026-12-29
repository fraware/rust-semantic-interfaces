"""Measure registered version decisions and two explicitly synthetic controls."""
import hashlib
import json
import sys
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
PROJECTS = ["autocfg", "version_check", "rustversion", "rustc_version", "rustc_version_runtime"]
RELEASES = ("1.80.0", "1.81.0", "1.82.0", "1.79.0")


def study(version, mode, root):
    work = root / mode
    shutil.copytree(ROOT / "projects", work, ignore=shutil.ignore_patterns("target"))
    path = work / "src/main.rs"
    if mode != "original":
        source = path.read_text().replace("fn observations()", "fn baseline()")
        source += """
fn observations() -> [bool; 5] {
    let mut result = baseline();
    for value in &mut result[..COUNT] { *value = !*value; }
    result
}
""".replace("COUNT", "1" if mode == "one" else "5")
        path.write_text(source)
    env = dict(os.environ, RUSTUP_TOOLCHAIN=version, CARGO_TARGET_DIR=str(root / "target"),
               CARGO_NET_OFFLINE="true")
    def cargo(action, *args):
        return subprocess.run(["cargo", action, "--offline", "--locked", *args], env=env,
                              cwd=work, capture_output=True, timeout=180, text=True)
    identity = subprocess.check_output(["rustc", "-vV"], env=env, text=True)
    if f"release: {version}\n" not in identity:
        raise RuntimeError(identity)
    check = cargo("check", "--all-targets")
    clippy = cargo("clippy", "--all-targets", "--message-format=json")
    test = cargo("test")
    run = cargo("run")
    for proc in (check, clippy, run):
        if proc.returncode:
            raise RuntimeError(proc.stderr + proc.stdout)
    warnings = [e["message"]["message"] for e in map(json.loads, clippy.stdout.splitlines())
                if e["reason"] == "compiler-message" and e["message"]["level"] == "warning"]
    values = json.loads(run.stdout)
    if len(values) != len(PROJECTS) or any(type(v) is not bool for v in values):
        raise RuntimeError(values)
    expected = tuple(map(int, version.split("."))) >= (1, 81, 0)
    mismatches = [n for n, value in zip(PROJECTS, values) if value != expected]
    result = dict(version=version, mode=mode, compiler=identity.splitlines()[0],
                  cargo=True, warnings=warnings, test_passed=test.returncode == 0,
                  decisions=dict(zip(PROJECTS, values)), mismatches=mismatches)
    print("STUDY", json.dumps(result), file=sys.stderr, flush=True)
    if (test.returncode != (101 if mode == "one" else 0)
            or ("test agreement ... FAILED" if mode == "one" else "test agreement ... ok") not in test.stdout):
        raise RuntimeError(test.stdout + test.stderr)
    print(json.dumps({"schema_version": 1, "unsupported": [],
                      "decisions": {n: value == expected for n, value in zip(PROJECTS, values)}}))


def evaluate(folder):
    """Run each consumer under the normal check protocol and independently replay."""
    paths = ["projects.py", "projects/Cargo.toml", "projects/Cargo.lock", "projects/src/main.rs"]
    modes = {"original": [], "one": PROJECTS[:1], "all": PROJECTS}
    plan = {
        "schema_version": 1, "project": "version-decisions", "timeout_seconds": 300,
        "inputs": [{"path": p, "sha256": hashlib.sha256((ROOT / p).read_bytes()).hexdigest()}
                   for p in paths],
        "variants": [{"id": "v" + v.replace(".", "_"), "toolchain": v} for v in RELEASES],
        "cases": [{"id": mode, "argv": [sys.executable, "-I", "projects.py", mode],
                   "expected": {"decisions": dict.fromkeys(PROJECTS, True)}} for mode in modes],
    }
    for path in paths:
        (folder / path).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / path, folder / path)
    for version in RELEASES:
        subprocess.run(["cargo", "+" + version, "fetch", "--locked"], cwd=folder / "projects",
                       check=True, timeout=120)
    manifest = folder / "plan.json"
    manifest.write_text(json.dumps(plan, indent=2))
    report = folder / "report"
    cli = [sys.executable, "-m", "compatkit"]
    check = subprocess.run([*cli, "check", str(manifest), "--out", str(report)])
    if check.returncode != 1:
        raise RuntimeError("expected failures from injected controls")
    subprocess.run([*cli, "verify", str(report)], check=True)
    data = json.loads((report / "report.json").read_text())
    for variant in data["variants"]:
        for case in variant["cases"]:
            mode = case["case"]
            expected = "semantic_regression" if modes[mode] else "pass"
            if case["status"] != expected or case["mismatched_keys"] != sorted(modes[mode]):
                raise RuntimeError((variant["id"], case["status"], case["mismatched_keys"]))
            raw = (report / case["execution"]["stderr"]).read_text()
            record, = [json.loads(line[6:]) for line in raw.splitlines() if line.startswith("STUDY ")]
            if record["warnings"] or record["mismatches"] != modes[mode]:
                raise RuntimeError(record)
            print("STUDY", json.dumps(record), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] in ("one", "all", "original"):
        with tempfile.TemporaryDirectory() as work:
            study(os.environ["RUSTUP_TOOLCHAIN"], sys.argv[1], Path(work))
    elif len(sys.argv) == 1:
        with tempfile.TemporaryDirectory() as work:
            evaluate(Path(work))
    elif len(sys.argv) == 3 and sys.argv[1] == "--out":
        folder = Path(sys.argv[2]).resolve()
        folder.mkdir(parents=True)
        evaluate(folder)
    else:
        sys.exit("usage: python3 benchmark/projects.py [--out NEW_DIRECTORY]")
