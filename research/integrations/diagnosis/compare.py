"""Paired machine-time comparison. Native script knows the historical answer."""
import json
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile
import time
import tomllib

from accept import CRATE, FLOOR, NEW, OLD, OUT, check, exercise, verify_files


def native(root):
    """Run the same endpoints with a case-specific Cargo recipe and real --fix."""
    crate = root / "crate"
    shutil.copytree(CRATE, crate)

    def invoke(label, pin, *args, failure=None):
        target = root / ("target-" + label)
        argv = ["cargo", "+" + pin, args[0], "--offline", "--locked", "--all-targets",
                "--target-dir", str(target), *args[1:]]
        proc = subprocess.run(argv, cwd=crate, capture_output=True, timeout=180)
        (root / f"{label}.out").write_bytes(proc.stdout)
        (root / f"{label}.err").write_bytes(proc.stderr)
        if failure:
            check(proc.returncode == 101 and failure in proc.stderr, (label, proc.stderr))
        else:
            check(proc.returncode == 0, (label, proc.stderr))

    deny = ("clippy", "--", "-D", "warnings")
    invoke("original-floor", FLOOR, "test")
    invoke("original-before", OLD, *deny)
    invoke("original-after", NEW, *deny, failure=b"manual_is_multiple_of")
    invoke("apply", NEW, "clippy", "--fix", "--allow-dirty", "--allow-no-vcs")
    check("n.is_multiple_of(2)" in (crate / "src/lib.rs").read_text(), "wrong auto-edit")
    invoke("suggestion-after", NEW, *deny)
    invoke("suggestion-floor", FLOOR, "check", failure=b"E0658")
    shutil.rmtree(crate)
    shutil.copytree(CRATE, crate)
    with (crate / "Cargo.toml").open("a") as f:
        f.write('rust-version = "1.86"\n')
    invoke("policy-floor", FLOOR, "test")
    invoke("policy-before", OLD, *deny)
    invoke("policy-after", NEW, *deny)
    invoke("policy-new-tests", NEW, "test")


def main():
    timings = []
    for i in range(4):
        order = ["native", "diagnose"] if i % 2 == 0 else ["diagnose", "native"]
        row = {"order": order}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in order:
                start = time.monotonic()
                if name == "native":
                    native(root)
                else:
                    exercise(CRATE, FLOOR, root / "answer", 0, "validated_candidate")
                row[name] = time.monotonic() - start
            verify_files(root / "answer")
            check((root / "answer/candidate.patch").read_bytes() == (OUT / "candidate.patch").read_bytes(),
                  "non-reproducible candidate")
            check(tomllib.loads((root / "crate/Cargo.toml").read_text()) ==
                  tomllib.loads(Path("patched/Cargo.toml").read_text()), "different endpoints")
            evidence = OUT / f"pair-{i}"
            evidence.mkdir()
            for item in root.iterdir():
                if item.is_file() or item.name == "answer":
                    shutil.move(item, evidence / item.name)
        row["delta"] = row["diagnose"] - row["native"]
        timings.append(row)
        print("P13 pair", json.dumps(row))
    print("P13 median paired delta", statistics.median(r["delta"] for r in timings))
    (OUT / "timings.json").write_text(json.dumps(timings, indent=2))


if __name__ == "__main__":
    main()
