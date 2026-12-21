"""Confirm frozen observations across CI runs, excluding machine timings."""
import json
from pathlib import Path
import sys


def observations(root):
    records = json.loads((root / "results.json").read_text())
    return [{k: v for k, v in row.items() if k not in
             {"diagnose_s", "score_s", "autofix_s", "native_s"}} for row in records]


if __name__ == "__main__":
    first, repeat = map(Path, sys.argv[1:])
    if (first / "cases.json").read_bytes() != (repeat / "cases.json").read_bytes():
        raise ValueError("case definition drift")
    if observations(first) != observations(repeat):
        raise ValueError("P14 observations differ, review both raw runs")
    print("All recorded non-timing outcomes match the first completed run.")
