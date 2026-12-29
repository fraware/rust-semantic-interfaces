"""Require a passing and a behavior-changing machine edit in standalone packages."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

CASES = {
    "needless_return": ("tests_passed", """
pub fn answer() -> u32 { return 42; }
#[test]
fn value() { assert_eq!(answer(), 42); }
"""),
    "clone_on_copy": ("regression", """
use std::sync::atomic::{AtomicUsize, Ordering};
static CALLS: AtomicUsize = AtomicUsize::new(0);
#[derive(Copy)]
pub struct Token;
impl Clone for Token {
    fn clone(&self) -> Self {
        CALLS.fetch_add(1, Ordering::SeqCst);
        *self
    }
}
pub fn duplicate(x:Token) -> Token { x.clone() }
#[test]
fn records_clone() {
    let _ = duplicate(Token);
    assert_eq!(CALLS.load(Ordering::SeqCst), 1);
}
"""),
}


def main():
    for lint, (expected, source) in CASES.items():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            crate = root / "example"
            (crate / "src").mkdir(parents=True)
            (crate / "src/lib.rs").write_text(source)
            manifest = crate / "Cargo.toml"
            manifest.write_text('[package]\nname="edits"\nversion="0.1.0"\nedition="2021"\n')
            subprocess.run(["cargo", "+1.81.0", "generate-lockfile", "--offline"], cwd=crate, check=True)
            out = root / "evidence"
            result = subprocess.run([sys.executable, "-m", "compatkit", "check-fix", str(manifest),
                                     "--toolchain", "1.81.0", "--lint", "clippy::" + lint, "--out", str(out)])
            report = json.loads((out / "behavior.json").read_text())
            if (report["status"] != expected or result.returncode != int(expected == "regression")
                    or len(report["names"]) != 1 or (crate / "src/lib.rs").read_text() != source):
                raise RuntimeError(report["status"])
            print("EDIT", lint, report["status"], report["edited_sha256"], report["failed"])


if __name__ == "__main__":
    main()
