"""Supplementary DataProf checkout. Keep outside automatic repair scores."""
from pathlib import Path
import json
import sys
import tempfile
import time

import run

case = json.loads(Path(__file__).with_name("cases.json").read_text())[0]
side = sys.argv[1]
rev = case[side]
run.OUT.mkdir()
run.report = dict(case=case, side=side, commands=[])
start = time.monotonic()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    src = root / "repo"
    src.mkdir()

    def invoke(label, *args):
        return run.run("supplement", label, src, *args, limit=600)

    if (invoke("init", "git", "init") or
            invoke("fetch", "git", "fetch", "--depth=1", "https://github.com/" + case["repo"] + ".git", rev) or
            invoke("checkout", "git", "checkout", "--detach", rev) or
            invoke("toolchain", "rustup", "toolchain", "install", run.NEW, "--profile", "minimal") or
            invoke("identity", "rustc", "+" + run.NEW, "-vV") or
            invoke("dependencies", "cargo", "+" + run.NEW, "fetch", "--locked")):
        raise SystemExit("setup failed")
    test = ["cargo", "+" + run.NEW, "test", "--offline", "--locked", "--target-dir", root / "build"]
    invoke("suite", *test, "--lib", "--bins", "--tests", "--no-fail-fast", "--", "--test-threads=1")
    if invoke("clean", "git", "diff", "--exit-code", "HEAD"):
        raise SystemExit("tracked source drift")
    with (src / "src/core/sampling/strategies.rs").open("a") as source:
        source.write(run.PROBE)
    rc = invoke("boundary", *test, "--lib", "p17_boundary", "--", "--nocapture")
    run.report["wall_seconds"] = time.monotonic() - start
    run.save()
    print(run.output("boundary"))
    if rc or run.output("boundary").count("P17 row=") != 4:
        raise SystemExit("missing boundary observations")
