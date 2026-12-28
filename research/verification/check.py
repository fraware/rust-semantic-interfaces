"""Check actual Kani outcomes, not simply return code or absence of panic."""
from pathlib import Path
import re
import sys
import json

mode, path, *single = sys.argv[1:]
out = Path(path)
variants = single or ["original", "migrated"]
report = {}
for variant in variants:
    if mode == "suite":
        text = (out / f"{variant}-suite.log").read_text()
        rows = re.findall(r"^test (\S+) \.\.\. (ok|FAILED|ignored)(?:,.*)?$", text, re.M)
        assert len(rows) == len(set(n for n, _ in rows)) == 50, rows
        assert all(result == "ok" for _, result in rows), rows
        assert re.search(r"^test result: ok\. 50 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;", text, re.M)
        report[variant] = sorted(rows)
    elif mode == "pipeline":
        text = (out / f"{variant}-verification.log").read_text()
        expected = (out / "expected.txt").read_text()
        assert int((out / f"{variant}-exit.txt").read_text()) == 1, "expected one failing verification harness"
        assert not re.search(r"internal compiler error|panicked at|Kani unexpectedly panicked", text, re.I)
        # Compare cells, not table padding, and require all expected entries.
        def cells(line):
            return tuple(" ".join(cell.split()) for cell in line.strip().strip("|").split("|"))
        expected_rows = [cells(l) for l in expected.splitlines() if l.startswith("|")]
        actual = [cells(l) for l in text.splitlines() if l.strip().startswith("|")]
        assert len(expected_rows) == 32, len(expected_rows)
        missing = [row for row in expected_rows if actual.count(row) != 1]
        assert not missing, f"missing or duplicate expected rows: {missing}"
        summary = "Complete - 22 successfully verified functions, 1 failures, 23 total."
        assert text.count(summary) == 1, "missing expected verification summary"
        report[variant] = {"expected_rows": sorted(expected_rows), "summary": summary, "exit": 1}
    else:
        raise SystemExit("unknown mode")
if len(variants) == 2:
    assert report["original"] == report["migrated"]
    (out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"E7c {mode}: both arms matched fixed expectations")
else:
    print(f"{mode}: {variants[0]} matched fixed expectations")
