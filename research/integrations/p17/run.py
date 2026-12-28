"""Run one preselected historical maintenance comparison on an ephemeral runner."""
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
LINT = "clippy::manual_is_multiple_of"
FLAGS = ["--", "-A", "clippy::all", "-W", LINT]
OLD, NEW = "1.89.0", "1.90.0"


def save():
    (OUT / "run.json").write_text(json.dumps(report, indent=2) + "\n")


def run(arm, name, cwd, *args, limit=420):
    """Preserve both streams, including partial output from timed-out processes."""
    argv = list(map(str, args))
    row = dict(arm=arm, name=name, argv=argv, cwd=str(cwd))
    report["commands"].append(row)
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
    row.update(rc=rc, seconds=round(time.monotonic() - start, 4))
    save()
    print(name, rc, row["seconds"], flush=True)
    return rc


def output(name):
    return (OUT / (name + ".out")).read_text(errors="replace")


def warnings(name):
    sites = set()
    for line in output(name).splitlines():
        obj = json.loads(line).get("message") or {}
        if (obj.get("code") or {}).get("code") == LINT:
            for span in obj["spans"]:
                if span["is_primary"]:
                    sites.add((span["file_name"], span["line_start"], span["column_start"]))
    return sorted(sites)


def execute(base, case):
    src, edit = base / "src", base / "edit"
    src.mkdir()
    shared = lambda name, *args: run("shared", name, src, *args)
    installed = run("kit", "install", Path.cwd(), sys.executable, "-m", "pip",
                    "install", "./frozen", "--no-build-isolation") == 0
    if (shared("init", "git", "init") or
            shared("fetch", "git", "fetch", "--depth=2",
                   "https://github.com/" + case["repo"] + ".git", case["fix"]) or
            shared("checkout", "git", "checkout", "--detach", case["rev"]) or
            shared("parent", "git", "rev-parse", case["fix"] + "^") or
            output("parent").strip() != case["rev"]):
        return "checkout unresolved"
    for pin in (OLD, NEW):
        if (shared("install-" + pin, "rustup", "toolchain", "install", pin,
                   "--profile", "minimal", "-c", "clippy") or
                shared("identity-" + pin, "rustc", "+" + pin, "-vV") or
                shared("lint-" + pin, "cargo", "+" + pin, "clippy", "-V")):
            return "toolchain unresolved"
    if shared("dependencies", "cargo", "+" + NEW, "fetch", "--locked"):
        return "dependency fetch unresolved"
    flags = ["--locked", "--offline", "--all-targets", "--workspace"]
    cargo = ["cargo", "+" + NEW]
    for pin in (OLD, NEW):
        name = "diagnosis-" + pin
        rc = shared(name, "cargo", "+" + pin, "clippy", *flags, "--message-format=json",
                    "--target-dir", base / pin, *FLAGS)
        report[pin] = warnings(name)
        if rc:
            messages = [json.loads(line).get("message") or {} for line in output(name).splitlines()]
            errors = [(msg.get("code") or {}).get("code") for msg in messages
                      if msg.get("level") == "error"]
            if rc != 101 or pin != NEW or not report[pin] or set(errors) != {LINT}:
                return "diagnosis unresolved"
    diff = ["git", "diff", "--no-color", "--no-ext-diff", "--no-renames", "-U0"]
    run("grade", "historical", src, *diff, case["rev"], case["fix"], "--", "*.rs")

    def native():
        start = time.monotonic()
        shutil.copytree(src, edit)
        report["copy_seconds"] = time.monotonic() - start
        if run("native", "fix", edit, *cargo, "clippy", "--fix", "--allow-dirty",
               *flags, "--target-dir", base / "fix", *FLAGS):
            return "fix failed"
        run("grade", "actual", edit, *diff, "HEAD")
        report["exact"] = bool(output("historical")) and output("actual") == output("historical")
        check = run("native", "validation", edit, *cargo, "clippy", *flags,
                    "--message-format=json", "--target-dir", base / "fix", *FLAGS)
        report["remaining"] = None if check else warnings("validation")
        for label, root in (("original", src), ("edited", edit)):
            run("native", label, root, *cargo, "test", *flags, "--no-fail-fast",
                "--target-dir", base / label, "--", "--test-threads=1")
        return "attempted"

    def assisted():
        if not installed:
            return "installation failed"
        rc = run("kit", "candidate", base, "rust-semantic-compat", "check-fix",
                 src / "Cargo.toml", "--toolchain", NEW, "--lint", LINT,
                 "--out", OUT / "kit", limit=1150)
        if rc not in (0, 1) or not (OUT / "kit/edited.rs").is_file():
            return "unresolved"
        data = json.loads((OUT / "kit/behavior.json").read_text())
        path = data["site"][0]
        if not (src / path).resolve().is_relative_to(src):
            raise ValueError(path)
        start = time.monotonic()
        check = base / "review"
        shutil.copytree(src, check)
        shutil.copyfile(OUT / "kit/edited.rs", check / path)
        report["review_seconds"] = time.monotonic() - start
        run("grade", "kit-diff", check, *diff, "HEAD")
        rc = run("kit", "kit-validation", check, *cargo, "clippy", *flags,
                 "--message-format=json", "--target-dir", base / "review-build", *FLAGS)
        report["kit_remaining"] = None if rc else warnings("kit-validation")
        return data["status"]

    for arm in ([native, assisted] if case["first"] == "native" else [assisted, native]):
        report[arm.__name__] = arm()
        save()
    if report.get("exact"):
        floor_replay(base, src, edit)
    if case["repo"] == "AndreaBozzo/dataprof" and report.get("exact"):
        for label, root in (("original", src), ("edited", edit)):
            with (root / "src/core/sampling/strategies.rs").open("a") as source:
                source.write(PROBE)
            run("probe", "probe-" + label, root, *cargo, "test", "--offline", "--locked",
                "--lib", "--target-dir", base / label, "p17_boundary", "--", "--nocapture")
    return "collected"


def floor_replay(base, original, edited):
    """Separate compatibility observation, outside the two decision clocks."""
    for pin in ("1.86.0", "1.87.0"):
        if run("floor", "rust-" + pin, base, "rustup", "toolchain", "install", pin,
               "--profile", "minimal"):
            continue
        run("floor", "identity-" + pin, base, "rustc", "+" + pin, "-vV")
        for label, root in (("original", original), ("edited", edited)):
            run("floor", pin + "-" + label, root, "cargo", "+" + pin, "check",
                "--locked", "--offline", "--workspace", "--lib", "--message-format=json",
                "--target-dir", base / (pin + "-" + label))

PROBE = """
#[test]
fn p17_boundary() {
    for (row, interval) in [(0usize, 0usize), (1, 0), (4, 2), (5, 2)] {
        let strategy = SamplingStrategy::Systematic { interval };
        let observed = std::panic::catch_unwind(|| strategy.should_include(row, row + 1));
        println!("P17 row={row} interval={interval} result={:?}", observed.ok());
    }
}
"""


if __name__ == "__main__":
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    case = cases[int(sys.argv[1])]
    OUT.mkdir()
    report = dict(case=case, commands=[])
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as folder:
        report["collection"] = execute(Path(folder), case)
    report["wall_seconds"] = time.monotonic() - start
    save()
    for arm in ("shared", "native", "kit", "grade", "probe", "floor"):
        print(arm, round(sum(x["seconds"] for x in report["commands"] if x["arm"] == arm), 3))
    print({k: v for k, v in report.items() if k != "commands"})
    with (OUT / "SHA256SUMS").open("w") as sums:
        for path in sorted(OUT.rglob("*")):
            if path.is_file() and path.name != "SHA256SUMS":
                print(hashlib.sha256(path.read_bytes()).hexdigest(), " " + str(path.relative_to(OUT)), file=sums)
