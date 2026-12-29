"""Replay the ownership finding with Cargo's own fix command in fresh packages."""
import hashlib
import json
from pathlib import Path
import tempfile

from effects import verify, run
from ownership import probe


def source(kind, alias):
    body, _, _ = probe(kind, 1)
    if alias:
        ty = {"rc": "Rc", "arc": "Arc"}[kind]
        body = body.replace("let mut total", f"let retained = {ty}::new(7);\n    let mut total")
        body = body.replace(f"repeat({ty}::new(7))", "repeat(retained.clone())")
        body = body.replace("(total, recovered)", "drop(retained);\n    (total, recovered)")
    return (f"pub fn sample() -> (i32, i32) {{{body}\n}}\n"
            "#[test] fn value() { assert_eq!(sample().0, 7); }\n")


def replay(root, version, kind, alias):
    cargo = ["cargo", "+" + version]
    (root / "src").mkdir(parents=True)
    (root / "Cargo.toml").write_text('[package]\nname="probe"\nversion="0.1.0"\nedition="2021"\n')
    (root / "src/main.rs").write_text('fn main(){println!("{}",probe::sample().1);}')
    path = root / "src/lib.rs"
    before = source(kind, alias)
    path.write_text(before)
    run(root, *cargo, "generate-lockfile", "--offline").check_returncode()

    def observations(stage):
        results = []
        for profile in ("debug", "release"):
            flags = ["--offline", "--locked", "--target-dir", stage]
            if profile == "release":
                flags.append("--release")
            test = run(root, *cargo, "test", "--lib", *flags)
            if test.returncode or "test value ... ok" not in test.stdout:
                raise RuntimeError(test.stderr + test.stdout)
            value = run(root, *cargo, "run", "--quiet", *flags)
            value.check_returncode()
            results.append(int(value.stdout))
        if results[0] != results[1]:
            raise RuntimeError("profiles disagree")
        return results[0]

    original = observations("before")
    fix = run(root, *cargo, "clippy", "--fix", "--allow-no-vcs", "--offline", "--locked", "--lib")
    if fix.returncode:
        raise RuntimeError(fix.stderr)
    after = path.read_text()
    expected = before.replace("std::iter::repeat(", "std::iter::repeat_n(").replace(").take(1)", ", 1)")
    if after not in (before, expected):
        raise RuntimeError(f"unrelated edit: {after}")
    edited = observations("after")
    return dict(version=version, kind=kind, retained=alias, applied=after != before,
                original=original, edited=edited, sha256=hashlib.sha256(after.encode()).hexdigest())


if __name__ == "__main__":
    rows = []
    for version in ("1.85.0", "1.86.0", "1.91.0", "1.101.0"):
        with tempfile.TemporaryDirectory() as work:
            identity = run(work, "rustc", "+" + version, "-vV")
            identity.check_returncode()
            for kind in ("rc", "arc"):
                for alias in (False, True):
                    row = replay(Path(work) / f"{kind}-{alias}", version, kind, alias)
                    row["compiler"] = identity.stdout.split("commit-hash: ")[1].splitlines()[0]
                    rows.append(row)
                    print("NATIVE", json.dumps(row), flush=True)
    verify("NATIVE", rows)
