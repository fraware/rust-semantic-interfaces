"""Run native controls on fresh copies. Compare observed tests and edited bytes."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

OUT = Path("p16-evidence").resolve()
PIN = "1.90.0"
SHA = "1159e78c4747b02ef996e55082b704c09b970588"


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def evaluate(case, arm):
    lint = case["lint"]
    log = OUT / (lint.split("::")[1] + "-" + arm)
    log.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        crate = base / "crate"
        (crate / "src").mkdir(parents=True)
        (crate / "Cargo.toml").write_text('[package]\nname="probe"\nversion="0.1.0"\nedition="2021"\n')
        src = crate / "src/lib.rs"
        src.write_text(case["source"].replace("ASSERT", case[arm]) + "\n")
        original = src.read_bytes()
        (log / "original.rs").write_bytes(original)

        def run(label, cwd, *args):
            start = time.monotonic()
            p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=300)
            elapsed = time.monotonic() - start
            (log / (label + ".stdout")).write_bytes(p.stdout)
            (log / (label + ".stderr")).write_bytes(p.stderr)
            with (log / "commands.jsonl").open("a") as f:
                print(json.dumps(dict(label=label, argv=args, exit=p.returncode, seconds=elapsed)), file=f)
            return p, elapsed

        def test(name):
            p, _ = run(name, native, "cargo", "+" + PIN, "test", "--offline", "--locked",
                       "--lib", "--target-dir", str(base / name), "--", "--test-threads=1")
            if p.returncode == 0 and b"test observed ... ok" in p.stdout:
                return "tests_passed"
            if p.returncode == 101 and b"test observed ... FAILED" in p.stdout:
                return "regression"
            return "incomplete"

        check(run("lock", crate, "cargo", "+" + PIN, "generate-lockfile", "--offline")[0].returncode == 0, lint)
        native = shutil.copytree(crate, base / "native")
        check(test("before") == "tests_passed", "baseline failed")
        fix, _ = run("native", native, "cargo", "+" + PIN, "clippy", "--fix", "--allow-no-vcs",
                     "--allow-dirty", "--offline", "--locked", "--all-targets", "--target-dir",
                     str(base / "build"), "--", "-A", "clippy::all", "-W", lint)
        check(fix.returncode == 0, fix.stderr[-300:])
        edited = (native / "src/lib.rs").read_bytes()
        (log / "native.rs").write_bytes(edited)
        observed = test("after") if original != edited else "unchanged"
        report = log / "kit"
        kit, seconds = run("candidate", base, "rust-semantic-compat", "check-fix",
                           str(crate / "Cargo.toml"), "--toolchain", PIN, "--lint", lint,
                           "--out", str(report))
        data = json.loads((report / "behavior.json").read_text())
        check(data["commit"] == SHA and src.read_bytes() == original, "identity drift")
        for cmd in data["commands"].values():
            for channel in ("stdout", "stderr"):
                check(hashlib.sha256((report / cmd[channel]).read_bytes()).hexdigest()
                      == cmd[channel + "_sha256"], "stream mismatch")
        if data["status"] in ("tests_passed", "regression"):
            check((report / "edited.rs").read_bytes() == edited and data["names"] == ["observed"],
                  "mismatched edit or inventory")
            check(data["status"] == observed and kit.returncode == int(observed == "regression"),
                  "incorrect verdict")
        else:
            check(kit.returncode == 2, "wrong refusal")
        return dict(lint=lint, arm=arm, native=observed, kit=data["status"],
                    detail=kit.stderr.decode().strip(), seconds=round(seconds, 4))


if __name__ == "__main__":
    OUT.mkdir()
    rows = []
    for case in json.loads(Path(__file__).with_name("cases.json").read_text()):
        for arm in ("challenge", "control"):
            try:
                row = evaluate(case, arm)
            except Exception as exc:
                row = dict(lint=case["lint"], arm=arm, error=str(exc))
            print("P16 " + json.dumps(row), flush=True)
            rows.append(row)
            (OUT / "results.json").write_text(json.dumps(rows, indent=2))
    check(len(rows) == 8 and all("error" not in r for r in rows), "review unresolved cases")
