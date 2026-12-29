"""Explore actual default Clippy edits with independent value and effect checks."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from natural import single_edit

# Each expression returns a conventional value and an additional observation.
# Expected outputs are registered before consulting Clippy, including controls.
CASES = {
    "double_ended_iterator_last": ("""
    let mut trace = 0;
    let result = (1..=4).inspect(|x| trace = trace * 10 + x).last();
    (result.unwrap(), trace)""", 4, 1234),
    "unnecessary_fold": ("""
    let mut calls = 0;
    let found = (1..=4).inspect(|_| calls += 1).fold(false, |a, b| a || b == 2);
    (i32::from(found), calls)""", 1, 4),
    "manual_clamp": ("""
    fn clamp(x: f64) -> f64 { x.max(0.0).min(1.0) }
    (clamp(2.0) as i32, i32::from(clamp(f64::NAN).is_nan()))""", 1, 0),
    "manual_repeat_n": ("""
    use std::rc::Rc;
    use std::cell::Cell;
    struct Token(Rc<Cell<i32>>);
    impl Clone for Token {
        fn clone(&self) -> Self {
            self.0.set(self.0.get() + 1);
            Self(self.0.clone())
        }
    }
    let count = Rc::new(Cell::new(0));
    let tokens = std::iter::repeat(Token(count.clone())).take(3).collect::<Vec<_>>();
    (tokens.len() as i32, count.get())""", 3, 3),
    "unnecessary_sort_by": ("""
    let mut keys = [2_i32, 1];
    let mut order = 0;
    let mut key = |x: &i32| { order = order * 10 + *x; *x };
    keys.sort_by(|a, b| key(a).cmp(&key(b)));
    (keys[0], order)""", 1, 12),
    "filter_next": ("""
    let mut trace = 0;
    let first = (1..=4).inspect(|x| trace = trace * 10 + x).filter(|x| *x > 2).next();
    (first.unwrap(), trace)""", 3, 123),
    "skip_while_next": ("""
    let mut trace = 0;
    let first = (1..=4).inspect(|x| trace = trace * 10 + x).skip_while(|x| *x < 3).next();
    (first.unwrap(), trace)""", 3, 123),
    "needless_return": ("""
    let values = [1, 2, 3];
    return (values[0], values.len() as i32);""", 1, 3),
}


def run(root, *command):
    return subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=90)


def observe(root, version, path, source):
    path.write_bytes(source)
    command = ["cargo", "+" + version]
    test = run(root, *command, "test", "--lib", "--locked", "--offline")
    if test.returncode:
        if "test value ... FAILED" in test.stdout:
            return "value_failure"
        raise RuntimeError(test.stderr[-1200:])
    if "test value ... ok" not in test.stdout:
        raise RuntimeError("value test did not run")
    proc = run(root, *command, "run", "--quiet", "--locked", "--offline")
    proc.check_returncode()
    return int(proc.stdout)


def measure(root, version, name, case=None):
    body, value, extra = CASES[name] if case is None else case
    (root / "src").mkdir()
    (root / "Cargo.toml").write_text('[package]\nname="probe"\nversion="0.1.0"\nedition="2021"\n')
    (root / "src/main.rs").write_text('fn main(){println!("{}",probe::sample().1);}')
    path = root / "src/lib.rs"
    source = (f"pub fn sample() -> (i32, i32) {{{body}\n}}\n"
              f"#[test] fn value() {{ assert_eq!(sample().0, {value}); }}\n").encode()
    path.write_bytes(source)
    cargo = ["cargo", "+" + version]
    run(root, *cargo, "generate-lockfile", "--offline").check_returncode()
    original = observe(root, version, path, source)
    if original != extra:
        raise RuntimeError((name, version, "unexpected baseline", original, extra))
    lint = run(root, *cargo, "clippy", "--lib", "--offline", "--locked", "--message-format=json")
    lint.check_returncode()
    hits = [e["message"] for e in map(json.loads, lint.stdout.splitlines())
            if e["reason"] == "compiler-message"
            and (e["message"].get("code") or {}).get("code") == "clippy::" + name]
    row = dict(lint=name, version=version, original=original, hits=len(hits))
    edit = single_edit(hits, source)
    if edit is None:
        return dict(row, status="no_edit")
    changed, applicability = edit
    row.update(applicability=applicability, sha256=hashlib.sha256(changed).hexdigest(),
               replacement=[s["suggested_replacement"] for c in hits[0]["children"]
                            for s in c["spans"] if s.get("suggested_replacement") is not None])
    path.write_bytes(changed)
    build = run(root, *cargo, "check", "--all-targets", "--offline", "--locked", "--message-format=json")
    if build.returncode:
        errors = [e["message"]["message"] for e in map(json.loads, build.stdout.splitlines())
                  if e["reason"] == "compiler-message" and e["message"]["level"] == "error"]
        if not errors:
            raise RuntimeError(build.stderr)
        return dict(row, status="compile_failure", errors=errors)
    edited = observe(root, version, path, changed)
    if observe(root, version, path, changed) != edited or observe(root, version, path, source) != original:
        raise RuntimeError("unstable replay")
    status = "value_failure" if edited == "value_failure" else "changed" if edited != original else "same"
    return dict(row, status=status, edited=edited)


def verify(kind, records):
    """Match the full ordered trial list, including no-edit and negative controls."""
    data = json.loads(Path(__file__).with_name("effects-baseline.json").read_text())
    if records != data[kind]:
        raise RuntimeError(f"{kind} differs from effects-baseline.json. Review all emitted records.")


if __name__ == "__main__":
    rows = []
    for version in ("1.85.0", "1.91.0", "1.101.0"):
        identity = subprocess.check_output(["rustc", "+" + version, "-vV"], text=True)
        for name in CASES:
            with tempfile.TemporaryDirectory() as work:
                row = measure(Path(work), version, name)
                row["compiler"] = identity.split("commit-hash: ")[1].splitlines()[0]
                rows.append(row)
                print("EFFECT", json.dumps(row), flush=True)
    verify("EFFECT", rows)
