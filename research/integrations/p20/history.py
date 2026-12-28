"""Transfer the generated receiver form to locked downstream calls in disposable trees."""
import json
import difflib
from pathlib import Path
import subprocess
import sys
import tempfile
import time

OUT = Path("results").resolve()


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def apply(repo, case, patch):
    """Reviewed source mappings. Never search or edit another checkout."""
    site = case["id"]
    edits = {}
    if site in ("iron", "fs2"):
        receiver = case["old"].split(".")[0]
        edits[case["path"]] = [(case["old"], patch.replace("&file)", "&" + receiver + ")"), case["calls"])]
    elif site == "integer":
        edits[case["path"]] = [("(6 as $T).is_multiple_of(&(" + n + " as $T))",
                                patch.replace("&x,", "&(6 as $T),").replace("&2)", "&(" + n + " as $T))"), 1)
                               for n in ("6", "3", "1")]
    elif site == "ceil":
        def qualify(lhs, rhs):
            return patch.replace("&x,", "&" + lhs + ",").replace("&4)", "&" + rhs + ")")
        lhs = "(v.len() as u64)\n        .saturating_mul(bits.into())"
        edits["src/biguint/convert.rs"] = [
            (lhs + "\n        .div_ceil(&big_digit::BITS.into())", qualify(lhs, "big_digit::BITS.into()"), 1),
            ("u\n        .bits()\n        .div_ceil(&u64::from(bits))", qualify("u.bits()", "u64::from(bits)"), 2)]
        edits["src/biguint.rs"] = [("extra_bits.div_ceil(&n64)", qualify("extra_bits", "n64"), 1)]
    changes = []
    for path, replacements in edits.items():
        src = repo / path
        original = text = src.read_text()
        for old, new, count in replacements:
            need(text.count(old) == count and old != new, "unexpected call shape: " + old)
            text = text.replace(old, new)
        changes.extend(difflib.unified_diff(original.splitlines(True), text.splitlines(True),
                                            "a/" + path, "b/" + path))
    need(changes, "empty patch")
    (OUT / "repair.patch").write_text("".join(changes))


def replay(case, root, probe):
    ident = case["id"]
    repo = root / "checkout"
    repo.mkdir()
    commands = []

    def run(label, *args, cwd=repo):
        start = time.perf_counter()
        p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=360)
        commands.append(dict(label=label, args=list(map(str, args)), rc=p.returncode,
                             seconds=time.perf_counter()-start))
        (OUT / "commands.json").write_text(json.dumps(commands, indent=2))
        (OUT / (label + ".out")).write_bytes(p.stdout)
        (OUT / (label + ".err")).write_bytes(p.stderr)
        print("P20", label, p.returncode, round(commands[-1]["seconds"], 3), flush=True)
        return p

    for pin in (case["before"], case["after"]):
        need(run("install-" + pin, "rustup", "toolchain", "install", pin, "--profile", "minimal").returncode == 0, pin)
    need(run("init", "git", "init").returncode == 0, "init")
    need(run("fetch", "git", "fetch", "--depth=1", "https://github.com/" + case["repo"] + ".git",
             case["rev"]).returncode == 0, "fetch")
    need(run("checkout", "git", "checkout", "--detach", case["rev"]).returncode == 0, "checkout")
    need(run("head", "git", "rev-parse", "HEAD").stdout.decode().strip() == case["rev"], "wrong head")
    src = root / "probe.rs"
    src.write_text(probe["src"])
    p = run("resolve", "rust-semantic-compat", "resolve", src, "--before", case["before"],
            "--after", case["after"], "--trait", probe["trait"], "--expect", probe["expect"],
            "--out", OUT / "kit", cwd=root)
    need(p.returncode == 1, "no qualification")
    need(run("apply-probe", "git", "apply", OUT / "kit/candidate.patch", cwd=root).returncode == 0, "apply probe")
    edit = src.read_text().split("fn observe", 1)[1].split("{", 1)[1].split("}", 1)[0].strip()
    need(edit == probe["qualification"], "unexpected qualification")
    package = repo / "integer" if ident == "integer" else repo
    need(run("dependencies", "cargo", "+" + case["before"], "fetch", cwd=package).returncode == 0, "dependencies")
    (OUT / "Cargo.lock").write_bytes((package / "Cargo.lock").read_bytes())
    for phase in ("original", "patched"):
        if phase == "patched":
            apply(repo, case, edit)
            need(run("apply", "git", "apply", OUT / "repair.patch").returncode == 0, "apply")
        for side in ("before", "after"):
            label = phase + "-" + side
            target = root / label
            cargo = ["cargo", "+" + case[side]]
            flags = ["--lib", "--locked", "--offline", "--target-dir", target]
            if ident == "iron":
                result = run("mir-" + label, *cargo, "rustc", *flags, "--", "--emit=mir", cwd=package)
                if result.returncode == 0:
                    mir, = (target / "debug/deps").glob("ironbarrel*.mir")
                    calls = [l.strip() for l in mir.read_text().splitlines() if "::try_lock_shared(" in l]
                    (OUT / (label + ".calls")).write_text("\n".join(calls))
                    print("P20", label, calls, flush=True)
            run(label, *cargo, "test", *flags, "--", "--test-threads=1", cwd=package)


if __name__ == "__main__":
    folder = Path(__file__).parent
    case = json.loads((folder / "history.json").read_text())[int(sys.argv[1])]
    probe, = [c for c in json.loads((folder / "cases.json").read_text()) if c["id"] == case["id"]]
    OUT.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        replay(case, Path(tmp), probe)
