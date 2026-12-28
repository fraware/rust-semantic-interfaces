"""Independent P13 integration gate. No production imports or private parser reuse."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
import tomllib

OUT = Path("diagnosis")
CRATE = Path("crate")
FLOOR = "1.86.0"
OLD = "1.89.0"
NEW = "1.90.0"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_files(root):
    data = json.loads((root / "diagnosis.json").read_text())
    check(data["status"] == "validated_candidate", "wrong status")
    check(data["inputs"] == {p.relative_to(CRATE).as_posix(): digest(p)
                             for p in CRATE.rglob("*") if p.is_file()}, "input mismatch")
    check(digest(root / "candidate.patch") == data["patch_sha256"], "patch mismatch")
    check((data["lint"], data["file"], data["line"], data["column"], data["floor_errors"])
          == ("clippy::manual_is_multiple_of", "src/lib.rs", 6, 8, ["E0658"]), "wrong site")
    expected = {"original-before": 0, "original-after": 101, "original-floor": 0,
                "suggestion-after": 0, "suggestion-floor": 101, "policy-before": 0,
                "policy-after": 0, "policy-floor": 0, "policy-new-tests": 0}
    check(data["registered"] == {OLD: False, NEW: True}, "wrong lint boundary")
    expected.update({"registry-" + OLD: 0, "registry-" + NEW: 0})
    for release in (FLOOR, OLD, NEW):
        expected["identity-" + release] = 0
    expected.update({"behavior-" + name: 0 for name in
                     ("original-1", "suggested-1", "suggested-2", "original-2")})
    check(data["behavior"]["status"] == "no_tests", "empty suite misclassified")
    check(set(expected) == set(data["commands"]), "unexpected command inventory")
    for key, result in data["commands"].items():
        check(result["exit_code"] == expected[key] and not result["timed_out"], key)
        for channel in ("stdout", "stderr"):
            check(digest(root / result[channel]) == result[channel + "_sha256"], key)
    print("Verified 18 commands, 36 streams, source inventory, site and patch digest.")


def exercise(root, floor, out, code, status):
    start = time.monotonic()
    proc = subprocess.run(["rust-semantic-compat", "diagnose", str(root / "Cargo.toml"),
                           "--floor", floor, "--before", OLD, "--after", NEW, "--out", str(out)],
                          timeout=180)
    print(status, "wall seconds", round(time.monotonic() - start, 3))
    check(proc.returncode == code, status)
    check(json.loads((out / "diagnosis.json").read_text())["status"] == status, status)
    check((out / "candidate.patch").exists() == (code == 0), "unexpected patch state")


def main():
    exercise(CRATE, FLOOR, OUT, 0, "validated_candidate")
    verify_files(OUT)
    with (OUT / "candidate.patch").open("rb") as patch:
        source = patch.read()
    (OUT / "candidate.patch").write_bytes(source + b"\n")
    try:
        verify_files(OUT)
    except ValueError as exc:
        check(str(exc) == "patch mismatch", exc)
    else:
        raise ValueError("tamper control accepted")
    finally:
        (OUT / "candidate.patch").write_bytes(source)

    exercise(CRATE, "1.87.0", OUT / "newer-floor", 1, "suggestion_compiles_at_floor")
    shutil.copytree(CRATE, "patched")
    subprocess.run(["git", "apply", "--directory=patched", str(OUT / "candidate.patch")], check=True)
    check(tomllib.loads(Path("patched/Cargo.toml").read_text()) ==
          tomllib.loads(Path("p12-evidence/work/msrv/Cargo.toml").read_text()), "policy mismatch")
    subprocess.run(["diff", "-r", "--exclude=Cargo.toml", "patched", "p12-evidence/work/msrv"], check=True)
    subprocess.run(["diff", "-r", "crate", "p12-evidence/work/exposed"], check=True)
    # Add behavioral checks only after matching the untouched historical source.
    with Path("patched/src/lib.rs").open("a") as f:
        f.write("""
#[test]
fn medians() {
    assert_eq!(median_in_place(&mut [0.0]), 0.0);
    assert_eq!(median_in_place(&mut [8.0, -3.0]), 2.5);
    assert_eq!(median_in_place(&mut [3.0, 3.0, 1.0]), 3.0);
    assert_eq!(median_in_place(&mut [3.0, 1.0, 4.0, 2.0]), 2.5);
}
""")
    for version in (FLOOR, "1.87.0", OLD, NEW):
        cmd = ["cargo", "+" + version, "test", "--offline", "--locked", "--lib"]
        subprocess.run(cmd, check=True, cwd="patched", timeout=90)
        if version in (OLD, NEW):
            subprocess.run(["cargo", "+" + version, "clippy", "--locked", "--offline",
                            "--all-targets", "--", "-D", "warnings"], cwd="patched",
                           check=True, timeout=90)
    print("Independent patch application, four Rust test runs and both Clippy gates passed.")


if __name__ == "__main__":
    main()
