"""Recheck one previously generated diff in a nested Cargo workspace per pin."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

HERE = Path(__file__).parent
OUT = Path("results").resolve()


def check(repo, side):
    case, = json.loads((HERE/"bundled.json").read_text())
    ledger = []
    package = repo/case["package"]

    def run(label, *args, cwd=repo, data=None):
        t = time.perf_counter()
        p = subprocess.run(args, cwd=cwd, input=data, capture_output=True, timeout=420)
        ledger.append(dict(label=label, args=args, rc=p.returncode, seconds=time.perf_counter()-t))
        (OUT/"timing.json").write_text(json.dumps(ledger, indent=2))
        (OUT/(label+".out")).write_bytes(p.stdout)
        (OUT/(label+".err")).write_bytes(p.stderr)
        print("P21", label, p.returncode, flush=True)
        p.check_returncode()
        return p.stdout

    with ZipFile("evidence/p21/bundled-0.zip") as z:
        patch = z.read("slot-shared.diff")
        lock = z.read("Cargo.lock")
    (OUT/"repair.diff").write_bytes(patch)
    pin = case[side]
    run("install", "rustup", "toolchain", "install", pin, "--profile", "minimal")
    run("identity", "rustc", "+"+pin, "-vV")
    run("init", "git", "init")
    run("fetch", "git", "fetch", "--depth=1", "https://github.com/"+case["repo"]+".git", case["rev"])
    run("checkout", "git", "checkout", "--detach", case["rev"])
    if run("head", "git", "rev-parse", "HEAD").decode().strip() != case["rev"]:
        raise ValueError("unexpected revision")
    cargo = ["cargo", "+"+pin]
    meta = json.loads(run("metadata", *cargo, "metadata", "--no-deps", "--format-version=1", cwd=package))
    root = Path(meta["workspace_root"])
    prefix = root.relative_to(repo)
    (root/"Cargo.lock").write_bytes(lock)
    (OUT/"Cargo.lock").write_bytes(lock)
    run("apply", "git", "apply", "--directory="+str(prefix), "-", data=patch)
    run("diff", "git", "diff")
    out = run("tests", *cargo, "test", "--lib", "--locked", "--", "--test-threads=1", cwd=package)
    if b"test result: ok. 606 passed; 0 failed" not in out:
        raise ValueError("suite incomplete")
    run("build", *cargo, "rustc", "--lib", "--locked", "--offline", "--", "--emit=mir", cwd=package)
    path, = (Path(meta["target_directory"])/"debug/deps").glob("sagascript_core*.mir")
    lines = [line.strip() for line in path.read_text().splitlines() if "::unlock(" in line]
    (OUT/"calls.json").write_text(json.dumps(lines))
    if len(lines) != 1 or "= <std::fs::File as fs2::FileExt>::unlock(" not in lines[0]:
        raise ValueError("target mismatch")


if __name__ == "__main__":
    OUT.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp), sys.argv[1])
