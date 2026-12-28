"""Replay locked parent and landed revisions on an isolated GitHub runner."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

OUT = Path("results").resolve()
PIN = "1.93.0"


def save():
    (OUT / "run.json").write_text(json.dumps(report, indent=2))


def run(arm, name, cwd, *args, limit=360):
    argv = list(map(str, args))
    event = dict(arm=arm, name=name, argv=argv, cwd=str(cwd))
    report["commands"].append(event)
    save()
    start = time.monotonic()
    with (OUT / (name + ".out")).open("wb") as out, (OUT / (name + ".err")).open("wb") as err:
        proc = subprocess.Popen(argv, cwd=cwd, stdout=out, stderr=err, start_new_session=True)
        try:
            rc = proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            rc = 124
    event.update(rc=rc, seconds=time.monotonic() - start)
    print(name, rc, round(event["seconds"], 4), flush=True)
    save()
    return rc


def inject(arm, name, module, body, root):
    """Ensure a fresh Cargo invocation even for identical repeated test bodies."""
    start = time.monotonic()
    before = module.read_bytes()
    try:
        module.write_bytes(before + body)
        elapsed = time.monotonic() - start
        return run(arm, name, root, "cargo", "+" + PIN, "test", "--offline", "--locked",
                   "--lib", "compatkit_contract", "--", "--nocapture", "--test-threads=1")
    finally:
        start = time.monotonic()
        module.write_bytes(before)
        report["writes"][name] = elapsed + time.monotonic() - start
        save()


def execute(base, case):
    repo = base / "upstream"
    repo.mkdir()
    contract = OUT / "contract.json"
    contract.write_text(json.dumps(case["contract"], separators=(",", ":")))
    (OUT / "native.rs").write_text(case["native"])
    installed = run("kit", "install", Path.cwd(), sys.executable, "-m", "pip",
                    "install", "./frozen", "--no-build-isolation") == 0
    if (run("shared", "toolchain", repo, "rustup", "toolchain", "install", PIN, "--profile", "minimal")
            or run("shared", "identity", repo, "rustc", "+" + PIN, "-vV")
            or run("shared", "init", repo, "git", "init")
            or run("shared", "fetch", repo, "git", "fetch", "--depth=2",
                   "https://github.com/" + case["repo"] + ".git", case["fix"])
            or run("shared", "parent", repo, "git", "rev-parse", case["fix"] + "^")
            or (OUT / "parent.out").read_text().strip() != case["rev"]):
        return "setup unresolved"
    run("shared", "repair", repo, "git", "diff", "--stat", case["rev"], case["fix"])
    for side in ("rev", "fix"):
        if run("shared", side + "-checkout", repo, "git", "checkout", "--detach", case[side]):
            return "checkout unresolved"
        root = repo / case["dir"]
        module = root / case["path"]
        report["sources"][side] = hashlib.sha256(module.read_bytes()).hexdigest()
        os.environ["CARGO_TARGET_DIR"] = str(base / side)
        cargo = ["cargo", "+" + PIN]
        if run("shared", side + "-deps", root, *cargo, "fetch"):
            return "dependencies unresolved"
        lock = next(p / "Cargo.lock" for p in (root, repo) if (p / "Cargo.lock").exists())
        shutil.copyfile(lock, OUT / (side + ".lock"))
        flags = ["--workspace"] if case["dir"] == "time-core" else []
        run("shared", side + "-suite", root, *cargo, "test", "--locked", "--offline",
            "--no-fail-fast", *flags, limit=480)
        test = OUT / (side + ".rs")
        bound = installed and run("kit", side + "-bind", root, "rust-semantic-compat",
                                  "bind-tests", module, contract, "--out", test) == 0
        order = ["native", "kit"] if case["first"] == "native" else ["kit", "native"]
        for index, arm in enumerate(order + order[::-1]):
            if arm == "kit" and not bound:
                arm = "fallback"
            body = test.read_bytes() if arm == "kit" else case["native"].encode()
            inject(arm, f"{side}-{index}-{arm}", module, body, root)
        if run("shared", side + "-clean", repo, "git", "diff", "--exit-code", "HEAD"):
            return "tracked drift"
    return "collected"


if __name__ == "__main__":
    case = json.loads(Path(__file__).with_name("cases.json").read_text())[int(sys.argv[1])]
    OUT.mkdir()
    report = dict(case=case, commands=[], writes={}, sources={})
    with tempfile.TemporaryDirectory() as folder:
        report["outcome"] = execute(Path(folder), case)
    save()
    print(report["outcome"])
