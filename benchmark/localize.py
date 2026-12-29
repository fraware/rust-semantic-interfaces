"""Bisect a dated Rust regression and reduce its witness under the same predicate."""
import argparse
from datetime import date, timedelta
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import tempfile

from history import CASES, observe


def boundary(items, bad):
    """Bisect an ordered interval, then check every point for reversals."""
    lo, hi = 0, len(items) - 1
    if hi < 1 or bad(items[lo]) or not bad(items[hi]):
        raise ValueError("need a known good and a known affected endpoint")
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if bad(items[mid]):
            hi = mid
        else:
            lo = mid
    if any(bad(item) != (idx >= hi) for idx, item in enumerate(items)):
        raise ValueError("multiple transitions in this interval")
    return items[lo], items[hi]


def reduce_lines(source, preserves):
    """Delta-debug lines, including a final check for every single-line deletion."""
    lines = source.splitlines(keepends=True)
    if not preserves(source):
        raise ValueError("input does not exhibit the registered difference")
    width = max(1, len(lines) // 2)
    while width:
        for i in range(len(lines) - width + 1):
            smaller = lines[:i] + lines[i + width:]
            if smaller and preserves("".join(smaller)):
                lines = smaller
                break
        else:
            width //= 2
    return "".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2023, 4, 20))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2023, 4, 24))
    parser.add_argument("--source", type=Path, help="trusted standalone Rust library")
    parser.add_argument("--diagnostic", default="overflowing_literals",
                        help="single rustc error code to preserve on the rejecting side")
    parser.add_argument("--direction", choices=("lost-error", "new-error"), default="lost-error")
    parser.add_argument("--install", action="store_true")
    args = parser.parse_args()
    size = (args.end - args.start).days + 1
    if not 2 <= size <= 14:
        parser.error("select 2–14 consecutive dates")
    versions = ["nightly-" + str(args.start + timedelta(days=i)) for i in range(size)]
    source = args.source.read_text() if args.source else (
        "pub fn prefix() -> usize { 4 }\n" + CASES[115423] + "\npub struct Tail;\n")
    expected = ("error", "accepted") if args.direction == "lost-error" else ("accepted", "error")
    commits = {}
    with tempfile.TemporaryDirectory() as work:
        @lru_cache(None)
        def probe(version, text):
            if version not in commits:
                if args.install:
                    subprocess.run(["rustup", "toolchain", "install", version, "--profile", "minimal"],
                                   check=True, timeout=180)
                identity = subprocess.check_output(["rustc", "+" + version, "-vV"], text=True)
                commits[version] = next(s[13:] for s in identity.splitlines() if s.startswith("commit-hash: "))
            outcome = observe(version, text, Path(work))
            if outcome["accepted"]:
                return "accepted"
            codes = [d["code"] for d in outcome["diagnostics"] if d["level"] == "error"]
            return "error" if codes == [args.diagnostic] else "other"

        def bad(version):
            result = probe(version, source)
            print(version, commits[version], result, flush=True)
            if result == "other":
                raise ValueError("unexpected rejection")
            return result == expected[1]

        good, affected = boundary(versions, bad)
        def preserves(text):
            return (probe(good, text), probe(affected, text)) == expected

        reduced = reduce_lines(source, preserves)
        if not args.source and reduced.strip() != CASES[115423]:
            raise RuntimeError("unexpected reduction")
        result = dict(good=good, affected=affected, commits=commits, reduced=reduced)
        reference = json.loads(Path(__file__).with_name("nightlies.json").read_text())
        if not args.source and set(versions) == set(reference["commits"]) and result != reference:
            raise RuntimeError("nightly boundary, source or compiler identity changed")
        print(json.dumps(result))


if __name__ == "__main__":
    main()
