"""Measure added input coverage separately from the choice of test harness."""
import argparse
import hashlib
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from migrations import materialize, measure

BODIES = {
    "itoa": 'let x = line.parse::<i16>().unwrap(); println!("{}", itoa::Buffer::new().format(x));',
    "byteorder": """use byteorder::{ByteOrder, BigEndian};
        let data = [u8::from_str_radix(&line[..2], 16).unwrap(),
                    u8::from_str_radix(&line[2..], 16).unwrap()];
        println!("{}", BigEndian::read_u16(&data));""",
    "unicode-segmentation": """use unicode_segmentation::UnicodeSegmentation;
        println!("{}", line.graphemes(true).count());""",
}
MATCHED = """
#[test]
fn same_vectors() {
    let output = std::process::Command::new(env!("CARGO_BIN_EXE_client")).output().unwrap();
    assert!(output.status.success());
    assert!(output.stdout == include_bytes!("../expected").as_slice(), "vector mismatch");
}
"""
ADAPTER = """
import hashlib, json, subprocess, tempfile
with tempfile.TemporaryDirectory() as target:
    proc = subprocess.run(["cargo", "run", "--quiet", "--offline", "--locked", "--target-dir", target],
                      capture_output=True, check=True, timeout=120)
print(json.dumps({"schema_version": 1, "unsupported": [],
                  "decisions": {"output": hashlib.sha256(proc.stdout).hexdigest()}}))
"""


def vectors(name):
    """Use restricted domains with elementary reference answers independent of Rust."""
    if name == "itoa":
        for n in range(-32768, 32768):
            yield str(n), str(n)
    elif name == "byteorder":
        for a, b in product(range(256), repeat=2):
            yield f"{a:02x}{b:02x}", str(256 * a + b)
    elif name == "unicode-segmentation":
        for size in range(1, 8):
            for chars in product("ab\u0301", repeat=size):
                # Initial combining marks form one cluster. Each base starts another.
                yield "".join(chars), str(1 + sum(c != "\u0301" for c in chars[1:]))
    else:
        raise ValueError(name)


def prepare(root, name):
    materialize(root, name)
    inputs, answers = zip(*vectors(name))
    (root / "inputs").write_text("\n".join(inputs) + "\n", encoding="utf-8")
    (root / "expected").write_bytes(("\n".join(answers) + "\n").encode())
    (root / "src/main.rs").write_text(
        'fn main() { for line in include_str!("../inputs").lines() {\n' + BODIES[name] + '\n} }\n')
    (root / "adapter.py").write_text(ADAPTER)
    return len(inputs)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def trial(root, name, tc):
    size = prepare(root, name)
    controls = measure(name, tc, root)
    if any(controls[k]["exit"] for k in ("check", "clippy", "test")):
        return {"status": "blocked", "matched": None}
    files = ("Cargo.toml", "Cargo.lock", "src/lib.rs", "src/main.rs", "adapter.py", "inputs", "expected")
    expected = digest(root / "expected")
    plan = dict(schema_version=1, project=name, timeout_seconds=180,
                variants=[dict(id=k, toolchain=tc, rustc_commit=controls["commit"])
                          for k in ("first", "repeat")],
                inputs=[dict(path=f, sha256=digest(root / f)) for f in files],
                cases=[dict(id="vectors", argv=[sys.executable, "-I", "adapter.py"],
                            expected={"decisions": {"output": expected}})])
    manifest = root / "plan.json"
    manifest.write_text(json.dumps(plan))
    report = root / "report"
    cli = [sys.executable, "-m", "compatkit"]
    check = subprocess.run([*cli, "check", str(manifest), "--out", str(report)], timeout=240)
    subprocess.run([*cli, "verify", str(report)], check=True, timeout=60)
    first, repeat = json.loads((report / "report.json").read_text())["variants"]
    case, = first["cases"]
    repeated, = repeat["cases"]
    if (case["status"], case["observed"]) != (repeated["status"], repeated["observed"]):
        raise RuntimeError("inconsistent duplicate executions")
    status = case["status"]
    if status not in ("pass", "semantic_regression") or check.returncode != int(status != "pass"):
        raise RuntimeError(f"incomplete kit result: {case}")
    # Introduce the matched test only after the existing client and kit have run.
    (root / "tests").mkdir()
    (root / "tests/equal.rs").write_text(MATCHED)
    proc = subprocess.run(["cargo", "+" + tc, "test", "--test", "equal", "--locked", "--offline",
                           "--target-dir", "matched"], cwd=root, capture_output=True, timeout=180, text=True)
    if proc.returncode == 0 and "test same_vectors ... ok" in proc.stdout:
        matched = "pass"
    elif proc.returncode == 101 and "test same_vectors ... FAILED" in proc.stdout and "vector mismatch" in proc.stdout:
        matched = "mismatch"
    else:
        raise RuntimeError(proc.stderr[-600:] + proc.stdout[-600:])
    return dict(status=status, matched=matched, warnings=controls["clippy"]["warnings"],
                size=size, expected=expected, observed=case["observed"]["output"], commit=controls["commit"])


def classify(before, after):
    if any(row["status"] in ("blocked", "missing") for row in (before, after)):
        return "unevaluable"
    if before["status"] != "pass" or before["matched"] != "pass":
        return "baseline disagreement"
    if before["warnings"] or after["warnings"]:
        return "warning present"
    if after["status"] == "pass":
        return "stable" if after["matched"] == "pass" else "harness disagreement"
    return "added coverage" if after["matched"] == "mismatch" else "harness disagreement"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prospective", action="store_true")
    args = parser.parse_args()
    releases = ("1.101.0", "1.102.0") if args.prospective else ("1.80.0", "1.101.0")
    review = []
    for name in BODIES:
        pair = []
        for tc in releases:
            with tempfile.TemporaryDirectory() as work:
                try:
                    row = trial(Path(work), name, tc)
                except (RuntimeError, subprocess.SubprocessError, OSError, ValueError) as exc:
                    row = dict(status="missing", error=str(exc)[:800])
                print("VECTOR", json.dumps([name, tc, row]), flush=True)
                pair.append(row)
        outcome = classify(*pair)
        print("COMPARISON", name, outcome, flush=True)
        if outcome != "stable":
            review.append((name, outcome))
    if review:
        raise SystemExit(f"review required: {review}")


if __name__ == "__main__":
    main()
