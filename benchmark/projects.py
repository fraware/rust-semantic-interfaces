"""Measure registered version decisions and two explicitly synthetic controls."""
import json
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
    print("STUDY", json.dumps(result), flush=True)
    if (mismatches != {"original": [], "one": PROJECTS[:1], "all": PROJECTS}[mode]
            or test.returncode != (101 if mode == "one" else 0)
            or ("test agreement ... FAILED" if mode == "one" else "test agreement ... ok") not in test.stdout):
        raise RuntimeError(test.stdout + test.stderr)


def main():
    for version in RELEASES:
        subprocess.run(["cargo", "+" + version, "fetch", "--locked"], cwd=ROOT / "projects",
                       check=True, timeout=120)
        with tempfile.TemporaryDirectory() as work:
            for mode in ("original", "one", "all"):
                study(version, mode, Path(work))


if __name__ == "__main__":
    main()
