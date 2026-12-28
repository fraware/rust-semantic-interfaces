"""Compare stable measurements and exact source bytes across P16 runs."""
import json
from pathlib import Path
import sys


def snapshot(root):
    rows = json.loads((root / "results.json").read_text())
    records = {}
    for row in rows:
        row.pop("seconds")
        key = row["lint"].split("::")[-1] + "-" + row["arm"]
        case = root / key
        report = json.loads((case / "kit/behavior.json").read_text())
        report.pop("commands")  # invocation paths and timing vary per execution
        records[key] = (row, report, (case / "original.rs").read_bytes(),
                        (case / "native.rs").read_bytes())
    if len(records) != 8 or len(rows) != 8:
        raise ValueError("expected eight distinct arms")
    return records


if __name__ == "__main__":
    first, replay = map(Path, sys.argv[1:])
    if snapshot(first) != snapshot(replay):
        raise SystemExit("P16 evidence drift")
    print("All eight P16 arms reproduced.")
