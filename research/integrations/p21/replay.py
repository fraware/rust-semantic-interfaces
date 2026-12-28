"""Disposable, single-package history replay with shared setup and itemized costs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
OUT = Path("results").resolve()
PLANNER = HERE.parents[1] / "compatkit/repository.py"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def replay(case, tmp):
    checkout = tmp / "source"
    checkout.mkdir()
    root = checkout / case["package"]
    commands = []
    summary = {"case": case, "commands": commands, "attempts": {}}

    def save():
        (OUT / "ledger.json").write_text(json.dumps(summary, indent=2))

    def run(label, *args, cwd=None, check=True, stdin=None):
        t = time.perf_counter()
        p = subprocess.run(args, cwd=cwd or checkout, capture_output=True, timeout=420, input=stdin)
        commands.append(dict(label=label, args=list(map(str, args)), rc=p.returncode,
                             seconds=time.perf_counter()-t))
        (OUT / (label+".out")).write_bytes(p.stdout)
        (OUT / (label+".err")).write_bytes(p.stderr)
        save()
        print("P21", label, p.returncode, round(commands[-1]["seconds"], 2), flush=True)
        require(not check or p.returncode == 0, label)
        return p

    for side in ("old", "new"):
        run("install-"+side, "rustup", "toolchain", "install", case[side], "--profile", "minimal",
            "--component", "clippy")
        run("identity-"+side, "rustc", "+"+case[side], "-vV")
    if case.get("fixture"):
        (checkout/"src").mkdir()
        (checkout/"src/lib.rs").write_bytes((HERE/"fixture.rs").read_bytes())
        (checkout/"Cargo.toml").write_text('[package]\nname="fixture"\nversion="0.1.0"\nedition="2021"\n')
        run("init", "git", "init")
    else:
        run("init", "git", "init")
        run("fetch", "git", "fetch", "--depth=2", "https://github.com/"+case["repo"]+".git", case["fix"])
        run("checkout", "git", "checkout", "--detach", case["rev"])
        require(run("head", "git", "rev-parse", "HEAD").stdout.decode().strip() == case["rev"], "head")
    run("deps", "cargo", "+"+case["old"], "fetch", cwd=root)
    lock = next(p/"Cargo.lock" for p in (root, *root.parents) if (p/"Cargo.lock").exists())
    (OUT / "Cargo.lock").write_bytes(lock.read_bytes())
    # Freeze dependencies in a separate location from disposable targets.
    flags = ["--lib", "--offline", "--locked"]
    if case.get("name"):
        flags += ["-p", case["name"]]

    def cargo(label, side, command, *args):
        return run(label, "cargo", "+"+case[side], command, *flags, "--target-dir",
                   tmp / ("target-"+side), *args, cwd=root, check=False)

    def test(phase, side):
        p = cargo(phase+"-test-"+side, side, "test", "--", "--test-threads=1")
        return p.returncode == 0 and b"test result: ok." in p.stdout

    def observe(phase, side):
        label = phase+"-mir-"+side
        target = tmp / ("target-"+side) / "debug/deps"
        for path in target.glob("*.mir"):
            path.unlink()
        # A distinct metadata argument forces new emission on retries.
        p = cargo(label, side, "rustc", "--message-format=json", "--", "--emit=mir",
                  "-Cmetadata="+phase.replace("-", "_"))
        if p.returncode:
            return None
        path, = target.glob("*.mir")
        data = path.read_bytes()
        (OUT / (label+".mir")).write_bytes(data)
        return data.decode()

    summary["tests"] = {s: test("base", s) for s in ("old", "new")}
    for side in ("old", "new"):
        cargo("clippy-"+side, side, "clippy", "--message-format=json")
    old, new = (observe("base", s) for s in ("old", "new"))
    if old is None:
        summary["status"] = "missing_baseline"
        save()
        return
    run("install-parser", sys.executable, "-m", "pip", "install", "-r", HERE/"requirements.txt", cwd=HERE)
    import site
    site.addsitedir(site.getusersitepackages())
    sys.path.insert(0, str(PLANNER.parent))
    from repository import calls
    method = case["method"]
    expected = calls(old, method)
    summary["old"] = expected
    summary["new"] = None if new is None else calls(new, method)
    inputs = ["--root", lock.parent, "--messages", OUT/"base-mir-old.out",
              "--before", OUT/"base-mir-old.mir", "--method", method]
    inputs += ["--build-failed"] if new is None else ["--after", OUT/"base-mir-new.mir"]
    for policy in ("review", "migrate", "preserve"):
        run("plan-"+policy, sys.executable, PLANNER, *inputs, "--policy", policy,
            "--out", OUT/policy, check=False)
    plan = json.loads((OUT/"preserve/plan.json").read_text())
    summary["plan"] = plan
    save()

    def attempt(mode, patch):
        record = summary["attempts"][mode] = {"validated": False}
        (OUT / (mode+".diff")).write_bytes(patch)
        prefix = lock.parent.relative_to(checkout)
        opts = ["--directory="+str(prefix)] if mode != "native" and prefix.parts else []
        if run(mode+"-apply", "git", "apply", *opts, "-", stdin=patch, check=False).returncode:
            return
        try:
            targets = {}
            for side in ("old", "new"):
                mir = observe(mode, side)
                targets[side] = calls(mir, method) if mir is not None else None
            record["targets"] = targets
            if expected and all(v == expected for v in targets.values()):
                record["tests"] = {s: test(mode, s) for s in ("old", "new")}
                record["validated"] = all(record["tests"].values()) and all(
                    b"test result: ok. 0 passed" not in (OUT/(mode+"-test-"+s+".out")).read_bytes()
                    for s in ("old", "new"))
        finally:
            run(mode+"-undo", "git", "apply", *opts, "-R", "-", stdin=patch)
            save()

    def native():
        if case["native"]:
            patch = run("native-diff", "git", "diff", case["rev"], case["fix"], "--", "*.rs").stdout
            attempt("native", patch)

    def kit():
        for mode in plan["patches"]:
            attempt(mode, (OUT/"preserve"/(mode+".patch")).read_bytes())
            if summary["attempts"][mode]["validated"]:
                break

    for arm in ([native, kit] if case["native_first"] else [kit, native]):
        arm()
    if case.get("identity"):
        sys.path.insert(0, str(HERE.parents[1]))
        from infer import infer
        t = time.perf_counter()
        try:
            slot, variants = infer(lock.parent, (OUT/"base-mir-old.out").read_text(),
                                   old, new, method, "preserve")
            summary["slot"] = slot
        except ValueError as exc:
            summary["unresolved"] = str(exc)
            variants = {}
        summary["infer_seconds"] = time.perf_counter()-t
        for kind, variant in variants.items():
            attempt("slot-"+kind, variant.encode())
            if summary["attempts"]["slot-"+kind]["validated"]:
                break
    if case.get("migration"):
        run("switch", "git", "checkout", "--detach", case["fix"])
        run("migration-deps", "cargo", "+"+case["new"], "fetch", "--locked", cwd=root)
        (OUT/"migration.lock").write_bytes(lock.read_bytes())
        summary["migration"] = {s: test("migration", s) for s in ("old", "new")}
        migrated = observe("migration", "new")
        summary["migration_targets"] = calls(migrated, method) if migrated else None
    summary["status"] = "collected"
    save()


if __name__ == "__main__":
    OUT.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        replay(json.loads((HERE/sys.argv[1]).read_text())[int(sys.argv[2])], Path(tmp))
