"""Compare maintenance proxies on adjacent, evaluable Clippy releases."""
import json
from pathlib import Path
import tempfile
from outcomes import verify
from lints import VERSIONS, measure


def compare(series):
    counts = dict(pairs=0, excluded=0, full=0, compact=0, reduced=0, edit_changes_hidden=0)
    for before, after in zip(series, series[1:]):
        for key in before:
            a, b = before[key], after[key]
            if a is None or b is None:
                counts["excluded"] += 1
                continue
            counts["pairs"] += 1
            counts["full"] += int(a != b)
            counts["compact"] += int(a["edits"] != b["edits"])
            counts["reduced"] += int(a["present"] != b["present"])
            counts["edit_changes_hidden"] += int(a["present"] == b["present"] and a["edits"] != b["edits"])
    return counts


if __name__ == "__main__":
    traces = []
    with tempfile.TemporaryDirectory() as work:
        for version in VERSIONS:
            detail = {}
            measure(version, Path(work), detail)
            traces.append(detail)
    result = compare(traces)
    print("BURDEN", json.dumps(result))
    verify("BURDEN", [result])
