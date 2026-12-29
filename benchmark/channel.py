"""Observe channel closure after Cargo edits a real standard-library sender loop."""
import hashlib
import json
from pathlib import Path
import tempfile

from effects import run

SOURCE = """use std::sync::mpsc::{channel, TryRecvError};

fn sample(n: usize, k: usize, retain: bool) -> (usize, bool, bool) {
    let (tx, rx) = channel::<usize>();
    let extra = retain.then(|| tx.clone());
    let mut sends = std::iter::repeat(tx).take(n);
    let mut received = 0;
    for i in 0..k {
        sends.next().unwrap().send(i).unwrap();
        assert_eq!(rx.recv().unwrap(), i);
        received += 1;
    }
    let before = rx.try_recv() == Err(TryRecvError::Disconnected);
    drop(sends);
    let after = rx.try_recv() == Err(TryRecvError::Disconnected);
    drop(extra);
    assert_eq!(rx.try_recv(), Err(TryRecvError::Disconnected));
    (received, before, after)
}

fn main() {
    for n in [0, 1, 2, 5] {
        for k in 0..=n {
            for retain in [false, true] {
                let (received, before, after) = sample(n, k, retain);
                println!("{n} {k} {retain} {received} {before} {after}");
            }
        }
    }
}
"""


def expected(edited):
    rows = []
    for n in (0, 1, 2, 5):
        for k in range(n + 1):
            for retain in (False, True):
                row = [n, k, retain, k, edited and n == k and not retain, not retain]
                rows.append(" ".join(map(str, row)).lower())
    return rows


def replay(root, version):
    (root / "src").mkdir()
    path = root / "src/main.rs"
    path.write_text(SOURCE)
    (root / "Cargo.toml").write_text('[package]\nname="channel_probe"\nversion="0.1.0"\nedition="2021"\n')
    cargo = ["cargo", "+" + version]
    run(root, *cargo, "generate-lockfile", "--offline").check_returncode()
    for stage in ("original", "edited"):
        if stage == "edited":
            fix = run(root, *cargo, "clippy", "--fix", "--offline", "--locked", "--allow-no-vcs")
            if fix.returncode:
                raise RuntimeError(fix.stderr)
            if path.read_text() != SOURCE.replace("repeat(tx).take(n)", "repeat_n(tx, n)"):
                raise RuntimeError(f"unexpected fix: {fix.stderr[-600:]}")
        for flags in ([], ["--release"]):
            result = run(root, *cargo, "run", "--quiet", "--offline", "--locked", "--target-dir", stage, *flags)
            result.check_returncode()
            observations = result.stdout.splitlines()
            if observations != expected(stage == "edited"):
                raise RuntimeError((version, stage, flags, observations))
            print("CHANNEL", json.dumps(dict(version=version, stage=stage, release=bool(flags),
                                             rows=len(observations), sha256=hashlib.sha256(
                                                 result.stdout.encode()).hexdigest())), flush=True)


if __name__ == "__main__":
    for tc in ("1.86.0", "1.101.0"):
        with tempfile.TemporaryDirectory() as work:
            replay(Path(work), tc)
