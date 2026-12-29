"""Reconcile two runner logs per study without changing either frozen workflow."""
import argparse
import json
from pathlib import Path
import re

from holdout import BODIES, classify as coverage
from migrations import TESTS, classify as transition
from review import unique

ROOT = Path(__file__).parent
REFERENCE = {name: row for name, version, row in json.loads(
    (ROOT / "coverage-rehearsal.json").read_text()) if version == "1.101.0"}
BASE = REFERENCE["itoa"]["commit"]
REVISIONS = {"migration": "d4331cce013faa1906457fa78a88fae94e4ce3a2",
             "coverage": "4c1ebae3df4773ccaccb4d677f4cef82e1e5631e"}


def records(text, study, historical=False):
    """Read plain text job logs, ignoring command echoes and unrelated steps."""
    lines = [re.sub(r"^\d{4}-\d\d-\d\dT[0-9:.]+Z ", "", line).strip() for line in text.splitlines()]
    if not historical and REVISIONS[study] not in lines:
        raise ValueError("frozen checkout not present in runner log")
    if historical and study == "migration" and any(l.startswith("VECTOR ") for l in lines):
        # The combined historical job calls measure again for each coverage vector.
        boundaries = [i for i, line in enumerate(lines) if line.startswith("PAIR ")]
        if len(boundaries) != 2 * len(TESTS):
            raise ValueError("incomplete historical migration section")
        lines = lines[:boundaries[-1] + 1]
    out = {}
    clients = TESTS if study == "migration" else BODIES
    versions = ("1.80.0", "1.101.0") if historical else ("1.101.0", "1.102.0")
    prefix = "MIGRATION " if study == "migration" else "VECTOR "
    commits = {}
    for line in lines:
        if not line.startswith(prefix):
            continue
        data = json.loads(line[len(prefix):], object_pairs_hook=unique)
        if study == "migration":
            name, version, row = data["project"], data["version"], data
            if historical and version == "1.79.0":
                continue
            for key in ("check", "test", "clippy"):
                command = row[key]
                command.pop("seconds", None)
                if (type(command["exit"]) is not int or command["exit"] not in (0, 101)
                        or type(command["warnings"]) is not int or command["warnings"] < 0
                        or not isinstance(command["errors"], list)
                        or (not command["exit"] and command["errors"])
                        or (command["exit"] and key != "test" and not command["errors"])):
                    raise ValueError("invalid command outcome")
        else:
            name, version, row = data
            if row["status"] not in ("missing", "blocked"):
                if (row["status"] not in ("pass", "semantic_regression")
                        or row["matched"] not in ("pass", "mismatch")
                        or type(row["warnings"]) is not int or row["warnings"] < 0
                        or row["size"] != REFERENCE[name]["size"]
                        or row["expected"] != REFERENCE[name]["expected"]
                        or not re.fullmatch("[0-9a-f]{64}", row["observed"])
                        or (row["status"] == "pass") != (row["expected"] == row["observed"])):
                    raise ValueError("invalid coverage result")
        key = name, version
        if key in out or name not in clients or version not in versions:
            raise ValueError(f"duplicate or unregistered observation {key}")
        if row.get("status") not in ("missing", "blocked"):
            sha = row["commit"]
            if (not re.fullmatch("[0-9a-f]{40}", sha) or (version == "1.101.0" and sha != BASE)
                    or commits.setdefault(version, sha) != sha):
                raise ValueError("inconsistent compiler identity")
        out[key] = row
    if len(set(commits.values())) != len(commits):
        raise ValueError("two releases report the same commit")
    return {name: [out.get((name, v)) for v in versions] for name in clients}


def verdict(pair, study):
    if None in pair:
        return "missing"
    if study == "coverage":
        return coverage(*pair)
    return transition(*pair)


def reconcile(study, first, second, historical=False):
    left, right = [records(text, study, historical) for text in (first, second)]
    report = {}
    for name in left:
        a, b = left[name], right[name]
        results = [verdict(pair, study) for pair in (a, b)]
        incomplete = any(r in ("missing", "unevaluable") for r in results)
        report[name] = dict(runners=results, incomplete=incomplete, conflict=a != b,
                            records=[a, b])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=REVISIONS)
    parser.add_argument("logs", nargs=2, type=Path)
    parser.add_argument("--historical", action="store_true")
    args = parser.parse_args()
    if args.logs[0].samefile(args.logs[1]):
        parser.error("provide separate job logs")
    result = reconcile(args.study, *(p.read_text() for p in args.logs), historical=args.historical)
    print(json.dumps(result, indent=2))
    if any(entry["incomplete"] or entry["conflict"] for entry in result.values()):
        raise SystemExit(1)
