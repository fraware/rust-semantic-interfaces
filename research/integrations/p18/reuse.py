"""Bind earlier DataProf observations to P18 inputs after checking the actual P17 patch."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def replay(root):
    paths = sorted(Path("evidence/p17").glob("*-downstream-0-*.zip"))
    require(len(paths) == 2, "need original and repeat archives")
    start = time.perf_counter()
    report = root / "review.json"
    with ZipFile(paths[1]) as repeat:
        stream = root.parent / "diagnostics.jsonl"
        stream.write_bytes(repeat.read("diagnosis-1.90.0.out"))
        result = subprocess.run([sys.executable, "-m", "compatkit", "review-edits", stream, "--out", root],
                                capture_output=True, timeout=30)
        require(result.returncode == 1, "expected review")
    row, = json.loads(report.read_bytes())["findings"]
    require(row["risk"] == "zero_divisor", "unexpected finding")
    evidence = []
    for path in paths:
        with ZipFile(path) as archive:
            patch = archive.read("actual.out")
            require(patch == archive.read("historical.out") and row["file"].encode() in patch,
                    "historical source drift")
            lines = patch.decode().splitlines()
            before, = [s[1:] for s in lines if s.startswith("-") and not s.startswith("---")]
            after, = [s[1:] for s in lines if s.startswith("+") and not s.startswith("+++")]
            require(before.replace(row["original"], row["suggested"], 1) == after, "wrong diff")
            statuses = {c["name"]: c["rc"] for c in json.loads(archive.read("run.json"))["commands"]}
            for key in ("original", "edited"):
                label = "probe-" + key
                require(statuses[label] == 0, "missing probe")
                values = re.findall(r"P17 row=(\d+) interval=(\d+) result=(\S+)",
                                    archive.read(label + ".out").decode())
                binding = {"Some(true)": "1", "Some(false)": "0", "None": "panic"}
                require([[int(x), int(y)] for x, y, _ in values] == row["inputs"], "input mismatch")
                dest = root / str(len(evidence))
                dest.write_text("".join(f"{row['id']} {x} {y} {binding[v]}\n" for x, y, v in values))
                evidence.append(dest)
    # P17 ran AB and AB. Reorder stored records only for the comparison interface.
    a, b, d, c = evidence
    result = subprocess.run([sys.executable, "-m", "compatkit", "compare-edits",
                             report, row["id"], a, b, c, d], capture_output=True, timeout=30)
    require(result.returncode == 1, "missing difference")
    changes = json.loads(result.stdout)["changes"]
    require(changes == [dict(input=[i, 0], original="panic", edited=str(1-i)) for i in range(2)],
            "unexpected comparison")
    print(json.dumps(dict(seconds=time.perf_counter()-start, changes=changes)))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        replay(Path(folder) / "report")
