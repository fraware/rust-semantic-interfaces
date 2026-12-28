"""Conservative correspondence for pinned single-file, ASCII Rust fixtures."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

FIELDS = "file lo hi origin start end method declaration dispatch body args instance result".split()
CONTEXT = ("declaration", "body", "args", "instance", "result")


def load(source, evidence):
    """Bind the raw file to the source used by the trusted capture process."""
    data = source.read_bytes()
    if not data.isascii() or b"\r" in data:
        raise ValueError("use ASCII with LF for the byte-coordinate pilot")
    with evidence.open(newline="") as stream:
        table = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
        if table.fieldnames != FIELDS:
            raise ValueError("wrong observation schema")
        rows = {}
        for r in table:
            if None in r or None in r.values():
                raise ValueError("malformed record")
            if r["file"] != "case.rs" or r["origin"] != "case.rs":
                raise ValueError("non-local token location")
            site = tuple(int(r[k]) for k in ("lo", "hi", "start", "end"))
            if not all(0 <= a < b <= len(data) for a,b in (site[:2], site[2:])):
                raise ValueError("invalid span")
            if site in rows:
                raise ValueError("ambiguous site")
            for key in CONTEXT:
                for a,b in re.findall(r"D(\d+):(\d+)", r[key]):
                    if not 0 <= int(a) < int(b) <= len(data):
                        raise ValueError("invalid definition span")
            rows[site] = r
    return hashlib.sha256(data).hexdigest(), rows


def decision(a, b):
    """Compare local instances. External identity is deliberately not serialized."""
    if not a or not b or a["method"] != b["method"]:
        return "unknown"
    if a["dispatch"] != "item" or b["dispatch"] != "item":
        return "unknown"
    if {a["declaration"], b["declaration"]} & {"external"}:
        other = b if a["declaration"] == "external" else a
        return "provider_change" if re.fullmatch(r"D\d+:\d+", other["declaration"]) else "unknown"
    left, right = ([r[k] for k in CONTEXT] for r in (a, b))
    if any("?" in v or "external" in v for v in left+right):
        return "unknown"
    if any(not re.fullmatch(r"D\d+:\d+", r[k]) for r in (a,b) for k in ("body", "declaration")):
        return "unknown"
    return "match" if left == right else "changed"


def history(samples):
    if len(samples) < 2 or len({digest for digest,_ in samples}) != 1:
        raise ValueError("require two or more observations of identical source")
    rows = [r for _,r in samples]
    sites = set().union(*rows)
    if not sites:
        raise ValueError("empty observations")
    return [dict(site=site, edges=[decision(a.get(site), b.get(site))
                                  for a,b in zip(rows, rows[1:])],
                 endpoints=decision(rows[0].get(site), rows[-1].get(site)))
            for site in sorted(sites)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", nargs="+", type=Path)
    args = parser.parse_args()
    samples = []
    for path in args.captures:
        meta = json.loads((path/"capture.json").read_text())
        raw = path/"calls.tsv"
        sample = load(path/"case.rs", raw)
        if meta["source"] != sample[0] or meta["observations"] != hashlib.sha256(raw.read_bytes()).hexdigest():
            raise ValueError("capture digest mismatch")
        samples.append(sample)
    result = history(samples)
    print(json.dumps(result, indent=2))
    edges = [e for r in result for e in r["edges"]]
    return 2 if "unknown" in edges else int(any(e != "match" for e in edges))


if __name__ == "__main__":
    raise SystemExit(main())
