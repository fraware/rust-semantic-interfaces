"""Audit raw driver data; Rust validates exact identifiers in-session.

This parser checks coverage, both outcome classes and negative controls.
It does not establish semantic soundness.
"""
import json
from pathlib import Path
import sys


def check(text: str) -> dict[str, int]:
    cases, summary = [], None
    local, external = set(), set()
    for line in text.splitlines():
        fields = line.split("\t")
        if fields[0] == "CASE":
            if len(fields) != 7:
                raise ValueError(f"Malformed case: {line}")
            kind, trait, query, expected, actual, same = fields[1:]
            if same != "true" or expected != actual:
                raise ValueError(f"Different target: {line}")
            cases.append((kind, trait, query, expected))
            (local if kind == "local" else external).add(trait)
        elif fields[0] == "SUMMARY":
            if summary is not None or len(fields) != 9:
                raise ValueError(f"Malformed summary: {line}")
            names = ("traits", "external", "comparisons", "divergent",
                     "ambiguities", "found", "missing", "synthetic")
            summary = dict(zip(names, (int(x) for x in fields[1:]), strict=True))
    if summary is None:
        raise ValueError("Missing summary")
    if len(local) != 4 or len(external) < 1:
        raise ValueError("Insufficient independent trait coverage")
    if summary["comparisons"] != len(cases) or len(cases) < 70:
        raise ValueError("Missing observation rows")
    if summary["divergent"] or summary["ambiguities"]:
        raise ValueError("Reported mismatch or ambiguity")
    positives = sum(bool(row[3]) for row in cases)
    negatives = len(cases) - positives
    if (positives, negatives) != (summary["found"], summary["missing"]):
        raise ValueError("Result count inconsistent")
    if positives == 0 or negatives == 0:
        raise ValueError("Missing positive/negative controls")
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check.py observed.tsv report.json")
    result = check(Path(sys.argv[1]).read_text(encoding="utf-8"))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))
