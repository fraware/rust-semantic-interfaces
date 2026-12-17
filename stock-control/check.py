"""Fail closed on mismatched complete tables and overflow control in A2."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

ARMS = ("stock", "patched-original", "patched-migrated")
HEADERS = {
    ("Crate", "Selected Function"): "selected",
    ("Crate", "Skipped Function", "Reason for Skipping"): "skipped",
    ("Crate", "Selected Function", "Kind of Automatic Harness", "Verification Result"): "results",
}
SUMMARY = "Complete - 22 successfully verified functions, 1 failures, 23 total."
BUG = "buggy_add::<i32>"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cells(line):
    return tuple(" ".join(cell.split()) for cell in line.strip().strip("|").split("|"))


def expected_tables(text):
    rows = [cells(line) for line in text.splitlines() if line.startswith("|")]
    skipped = [r for r in rows if len(r) == 3]
    results = [r for r in rows if len(r) == 4]
    require(len(rows) == 32 and len(skipped) == 9 and len(results) == 23,
            "unexpected pinned expectations")
    require(Counter(r[3] for r in results) == {"Success": 22, "Failure": 1},
            "unexpected expected result categories")
    require([r[1] for r in results if r[3] == "Failure"] == [BUG],
            "unexpected failing harness")
    return {"selected": [r[:2] for r in results], "skipped": skipped, "results": results}


def observe(text, expected):
    text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text)
    require(not re.search(r"internal compiler error|panicked at|Kani unexpectedly panicked", text, re.I),
            "compiler error or panic")
    require(text.count(SUMMARY) == 1, "missing or duplicated summary")
    tables = {}
    active = None
    for line in text.splitlines():
        stripped = line.strip()
        # Kani's non-TTY table renderer includes pipe-bounded horizontal rules.
        # Recognize only the actual rule grammar, never discard arbitrary rows.
        if re.fullmatch(r"\|-+(?:\+-+)+\|", stripped):
            continue
        if stripped.startswith("|"):
            row = cells(line)
            if row in HEADERS:
                active = HEADERS[row]
                require(active not in tables, "duplicated table: " + active)
                tables[active] = []
            elif active is not None:
                tables[active].append(row)
        elif not stripped.startswith("+"):
            active = None
    require(set(tables) == set(expected), "missing table")
    for kind, rows in expected.items():
        require(Counter(tables[kind]) == Counter(rows), "table mismatch: " + kind)
    blocks = re.split(r"^Autoharness: Checking function (.*?) against all possible inputs\.\.\.$",
                      text, flags=re.M)
    names = [name.removesuffix("'s contract") for name in blocks[1::2]]
    require(Counter(names) == Counter(r[1] for r in expected["selected"]),
            "per-harness execution identities differ")
    failed = []
    for name, body in zip(names, blocks[2::2]):
        checks = re.findall(r"^Failed Checks:[ \t]*(.+)$", body, re.M)
        if checks:
            failed.append((name, checks))
    require(failed == [(BUG, ["attempt to add with overflow"])],
            "unexpected failed-check identity or category: " + repr(failed))
    return {"tables": {k: sorted(v) for k, v in tables.items()},
            "failed_checks": failed, "summary": SUMMARY, "exit": 1}


def main(out):
    expected = expected_tables((out / "expected.txt").read_text())
    report = {}
    for arm in ARMS:
        require((out / f"{arm}-exit.txt").read_text().strip() == "1", arm + ": unexpected exit")
        report[arm] = observe((out / f"{arm}-verification.log").read_text(), expected)
    require(report[ARMS[0]] == report[ARMS[1]] == report[ARMS[2]], "arm mismatch")
    (out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print("A2: exact complete table and overflow-control equivalence across three arms")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
