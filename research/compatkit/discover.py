"""Inventory static target changes without preselecting a method or desired target."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import tomllib

FIELDS = "file line column caller name declaration body macro".split()


def read(path):
    with path.open(newline="") as f:
        rows = csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        if rows.fieldnames != FIELDS:
            raise ValueError("invalid collector header")
        data = list(rows)
    if not data:
        raise ValueError("empty call inventory")
    for row in data:
        if (set(row) != set(FIELDS) or not all(row.values()) or row["macro"] not in ("true","false")
                or int(row["line"]) < 1 or int(row["column"]) < 0):
            raise ValueError("invalid observation")
    return data


def packages(lock):
    """Conservative package candidates. Rust crate and Cargo package names can differ."""
    index = defaultdict(set)
    if lock:
        for p in tomllib.loads(lock.read_text())["package"]:
            index[p["name"].replace("-", "_")].add((p.get("source","local"),
                                                    p["version"], p.get("checksum","")))
    return index


def callers(reverse, start):
    reached = {start}
    pending = [start]
    while pending:
        for parent in reverse.get(pending.pop(), ()):
            if parent not in reached:
                pending.append(parent)
                reached.add(parent)
    return sorted(reached)


def compare(left, right, before=None, after=None, *, fixed_source=False):
    """A same-family result confers no proof reuse or implementation equivalence."""
    reverse = defaultdict(set)
    sides = []
    for records in (left,right):
        grouped = defaultdict(list)
        for r in records:
            key = (r["caller"], r["name"])
            if fixed_source:
                key += (r["file"], r["line"], r["column"])
            grouped[key].append(r)
            if "?" not in r["body"] + r["caller"]:
                reverse[r["body"]].add(r["caller"])
        sides.append(grouped)
    a,b = sides
    counts = Counter()
    changes = []
    for site in sorted(set(a) | set(b)):
        caller, name = site[:2]
        if not a[site] or not b[site]:
            status = "unpaired"
        elif len(a[site]) != 1 or len(b[site]) != 1:
            status = "ambiguous"
        else:
            x,y = a[site][0], b[site][0]
            old,new = [(r["declaration"], r["body"]) for r in (x,y)]
            crates = {s.split("/")[0] for s in old+new}
            if "?" in "".join(old+new)+caller or "true" in (x["macro"],y["macro"]):
                status = "unknown"
            elif any(len(lock.get(c,())) > 1 for lock in (before,after) if lock for c in crates):
                status = "ambiguous_package"
            elif old != new:
                status = "target_change"
            elif before is not None and after is not None and any(
                    before.get(c) != after.get(c) for c in crates):
                status = "dependency_review"
            else:
                status = "same_family"
        counts[status] += 1
        if status != "same_family":
            changes.append(dict(status=status,caller=caller,method=name,
                                before=a[site],after=b[site],
                                review=callers(reverse,caller) if status in
                                ("target_change","dependency_review") else []))
    return dict(records=[len(left),len(right)],groups=dict(counts),findings=changes)


def affected_tests(report, listing):
    """Intersect the reverse graph with a native libtest listing, flat free functions only."""
    registered = {s[:-6] for s in listing.splitlines() if s.endswith(": test")}
    if not registered:
        raise ValueError("no test names")
    reached = set()
    for item in report["findings"]:
        for caller in item["review"]:
            parts = caller.split("/")
            if len(parts) == 2 and parts[1].startswith("Fn="):
                reached.add(parts[1][3:])
    return sorted(registered & reached)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--locks", type=Path, nargs=2)
    parser.add_argument('--tests', type=Path, help='native libtest --list output for one flat test crate')
    parser.add_argument("--fixed-source", action="store_true",
                        help="also join by position, only for independently verified identical trees")
    args = parser.parse_args()
    locks = [packages(p) for p in args.locks] if args.locks else []
    report = compare(read(args.left), read(args.right), *locks, fixed_source=args.fixed_source)
    if args.tests:
        report["candidate_tests"] = affected_tests(report, args.tests.read_text())
    print(json.dumps(report, indent=2))
