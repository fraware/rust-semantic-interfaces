"""Post-selection follow-up on the observed unsigned method collision."""
import difflib
import json
import os
from pathlib import Path
import tempfile
import time

import run as trial


def evaluate(base, case):
    repo = base / "repo"
    repo.mkdir()
    out, run = trial.OUT, trial.run
    contract = out / "contract.json"
    contract.write_text(json.dumps(case["contract"], separators=(",", ":")))
    (out / "native.rs").write_text(case["native"])
    if (run("kit", "install", Path.cwd(), "python3", "-m", "pip", "install", "./frozen", "--no-build-isolation")
            or run("shared", "init", repo, "git", "init")
            or run("shared", "fetch", repo, "git", "fetch", "--depth=2",
                   "https://github.com/" + case["repo"] + ".git", case["fix"])
            or run("shared", "parent", repo, "git", "rev-parse", case["fix"] + "^")
            or (out / "parent.out").read_text().strip() != case["rev"]):
        raise ValueError("unavailable checkout")
    for pin in ("1.86.0", "1.87.0", trial.PIN):
        if (run("shared", pin + "-install", repo, "rustup", "toolchain", "install", pin, "--profile", "minimal")
                or run("shared", pin + "-identity", repo, "rustc", "+" + pin, "-vV")):
            raise ValueError(pin)
    for side in ("rev", "fix"):
        if run("shared", side + "-checkout", repo, "git", "checkout", "--detach", case[side]):
            raise ValueError(side)
        root = repo / case["dir"]
        source = root / case["path"]
        os.environ["CARGO_TARGET_DIR"] = str(base / side)
        if run("shared", side + "-lock", root, "cargo", "+1.86.0", "generate-lockfile", "--offline"):
            raise ValueError("lock")
        for pin in ("1.86.0", "1.87.0", trial.PIN):
            run("shared", side + "-raw-" + pin, root, "cargo", "+" + pin,
                "test", "--locked", "--offline", "--no-fail-fast")
        start = time.monotonic()
        old = source.read_text()
        token = "(6 as $T).is_multiple_of(&("
        if old.count(token) != 3:
            raise ValueError("unexpected source")
        new = old.replace(token, "Integer::is_multiple_of(&(6 as $T), &(")
        patch = difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                     "a/integer/src/lib.rs", "b/integer/src/lib.rs")
        (out / (side + ".patch")).write_text("".join(patch))
        source.write_text(new)
        trial.report["repair_seconds"][side] = time.monotonic() - start
        for pin in ("1.86.0", "1.87.0", trial.PIN):
            run("shared", side + "-qualified-" + pin, root, "cargo", "+" + pin,
                "test", "--locked", "--offline", "--no-fail-fast")
        test = out / (side + ".rs")
        if run("kit", side + "-bind", root, "rust-semantic-compat", "bind-tests", source, contract, "--out", test):
            raise ValueError("binding")
        for i, arm in enumerate(("native", "kit", "kit", "native")):
            body = test.read_bytes() if arm == "kit" else case["native"].encode()
            trial.inject(arm, f"{side}-{i}-{arm}", source, body, root)
        source.write_text(old)
        if run("shared", side + "-clean", repo, "git", "diff", "--exit-code", "HEAD"):
            raise ValueError("drift")


if __name__ == "__main__":
    case = json.loads(Path(__file__).with_name("cases.json").read_text())[0]
    trial.OUT.mkdir()
    trial.report = dict(case=case, commands=[], writes={}, repair_seconds={})
    with tempfile.TemporaryDirectory() as folder:
        evaluate(Path(folder), case)
    trial.report["outcome"] = "collected"
    trial.save()
