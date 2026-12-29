"""Measure Cargo and Clippy on an upstream-inspired clone decision (Clippy 10870)."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = """
#[derive(Clone)]
pub struct Label(pub &'static str);

pub fn merge(left: Label, other: Option<Label>) -> String {
    let right = if let Some(selected) = other { selected } else { left.clone() };
    let mut buffer = String::new();
    buffer.push_str(left.0);
    buffer.push_str(right.0);
    buffer
}
"""


def main():
    commits = json.loads(Path(__file__).with_name("baseline.json").read_text())["commits"]
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        crate = root / "labels"
        (crate / "src").mkdir(parents=True)
        manifest = crate / "Cargo.toml"
        manifest.write_text('[package]\nname="labels"\nversion="0.1.0"\nedition="2021"\n')
        lib = crate / "src/lib.rs"
        lib.write_text(SOURCE)
        subprocess.run(["cargo", "+1.69.0", "generate-lockfile", "--offline"], cwd=crate, check=True)
        for version in ("1.69.0", "1.70.0", "1.91.0"):
            # A rejected edit establishes why removing this clone is incorrect.
            proc = subprocess.run(["rustc", "+" + version, "--edition=2021", "--crate-type=lib",
                                   "--emit=metadata", "--error-format=json", "-"], cwd=crate,
                                  input=SOURCE.replace("left.clone()", "left").encode(),
                                  capture_output=True, timeout=30)
            errors = [m for m in map(json.loads, proc.stderr.splitlines())
                      if m["level"] == "error" and m["spans"]]
            codes = [(e.get("code") or {}).get("code") for e in errors]
            if proc.returncode != 1 or codes != ["E0382"]:
                raise RuntimeError("expected moved-value error after removing the clone")
        for before, after in (("1.69.0", "1.70.0"), ("1.70.0", "1.91.0")):
            out = root / before
            cli = [sys.executable, "-m", "compatkit"]
            proc = subprocess.run([*cli, "workspace", str(manifest), "--before", before,
                                   "--after", after, "--lint", "clippy::redundant_clone", "--out", str(out)])
            if proc.returncode != 1:
                raise RuntimeError("each pair should include the affected Clippy release")
            subprocess.run([*cli, "verify", str(out / "report")], check=True)
            data = json.loads((out / "report/report.json").read_text())
            for variant in data["variants"]:
                check, lint = variant["cases"]
                print("CLONE", variant["toolchain"], variant["probe"]["commit"], check["status"],
                      lint["status"], lint["observed"], flush=True)
                version = variant["toolchain"]
                affected = version == "1.70.0"
                expected = [["labels", "labels", "clippy::redundant_clone", "src/lib.rs", 6, 71]]
                if (variant["probe"]["commit"] != commits[version] or check["status"] != "pass"
                        or lint["status"] != ("semantic_regression" if affected else "pass")
                        or lint["observed"] != {"accepted": True, "diagnostics": expected if affected else []}):
                    raise RuntimeError(f"unexpected Clippy observation on {version}")


if __name__ == "__main__":
    main()
