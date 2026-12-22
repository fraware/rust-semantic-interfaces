"""Compare trusted observations for the same source, features and target."""
import argparse
import csv
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote

FIELDS = "file lo hi origin start end owner method syntax declaration trait dispatch implementation receiver expanded".split()
GROUPS = {"site": ("file", "lo", "hi"), "origin": ("origin", "start", "end"),
          **{f: (f,) for f in FIELDS[6:]}}


def read(path, method):
    with path.open(encoding="utf-8", newline="") as stream:
        table = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
        if table.fieldnames != FIELDS:
            raise ValueError("unexpected adapter schema")
        rows = []
        for raw in table:
            if None in raw or None in raw.values():
                raise ValueError("truncated observation")
            row = {k: unquote(v, errors="strict") for k, v in raw.items()}
            if row["method"] == method:
                rows.append(row)
        return rows


def classify(a, b):
    if any(a.get(k) and b.get(k) and a[k] != b[k] for k in ("declaration", "implementation")):
        return "changed"
    if a.get("dispatch") != "item" or b.get("dispatch") != "item":
        return "indeterminate"
    if not a.get("implementation") or not b.get("implementation"):
        return "indeterminate"
    return "same_observed_target"


def compare(before, after, policy="review", omit=None):
    """Match without traversal order. Field omission is for sensitivity analysis."""
    if policy not in ("review", "preserve", "migrate"):
        raise ValueError("invalid policy")
    removed = set(GROUPS[omit]) if omit else set()
    index = defaultdict(lambda: [[], []])
    for side, records in enumerate((before, after)):
        for row in records:
            r = {k: v for k, v in row.items() if k not in removed}
            key = tuple(r.get(k, "") for k in FIELDS[:7])
            index[key][side].append(r)
    events, sites, rejected = [], {}, set()
    for key, (old, new) in sorted(index.items()):
        if len(old) != 1 or len(new) != 1:
            events.append(dict(site=key, status="unmatched", counts=[len(old), len(new)]))
            continue
        a, b = old[0], new[0]
        status = classify(a, b)
        events.append(dict(site=key, status=status, before=a, after=b))
        if policy != "preserve" or status != "changed" or a.get("syntax") != "dot":
            continue
        # A macro definition may affect other invocations. Never patch it automatically.
        if a.get("expanded") != "false" or b.get("expanded") != "false":
            continue
        path, method = a.get("trait"), a.get("method")
        if not path or not method or not re.fullmatch(r"(?:[a-zA-Z_]\w*::)*[a-zA-Z_]\w*", path):
            continue
        f, lo, hi = (("file", "lo", "hi") if "file" in a else ("origin", "start", "end"))
        site = (a[f], int(a[lo]), int(a[hi]))
        target = path+"::"+method
        if sites.setdefault(site, target) != target:
            rejected.add(site)
    return events, {k: v for k, v in sites.items() if k not in rejected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "root", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--method", required=True)
    parser.add_argument("--policy", choices=("review", "preserve", "migrate"), default="review")
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    report = dict(policy=args.policy, method=args.method, patches={})
    try:
        pair = [read(p, args.method) for p in (args.before, args.after)]
        report["inputs"] = [hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.before, args.after)]
        events, sites = compare(*pair, policy=args.policy)
        report["events"] = events
        if sites:
            from compatkit.repository import proposals
            for mode, patch in proposals(args.root, sites, args.method):
                data = patch.encode()
                (args.out/(mode+".diff")).write_bytes(data)
                report["patches"][mode] = hashlib.sha256(data).hexdigest()
        status = 2 if not events or any(e["status"] in ("indeterminate", "unmatched") for e in events) else int(
            any(e["status"] == "changed" for e in events))
    except (ValueError, KeyError, OSError, ImportError, csv.Error) as exc:
        report["error"] = str(exc)
        status = 2
    (args.out/"report.json").write_text(json.dumps(report, indent=2)+"\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
