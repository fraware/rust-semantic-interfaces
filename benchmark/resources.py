"""Learn minimum contracts on Rc prefixes and score transfer to untouched Arc rows."""
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from compatkit.contracts import discover

FIELDS = ("value", "strong", "weak", "recover", "borrow", "early", "late")
TARGETS = ("recover", "borrow", "early")


def parse(raw):
    rows = {}
    for line in raw.decode("ascii").splitlines():
        kind, *numbers = line.split(",")
        n, k, other, weak, edit, *values = map(int, numbers)
        key = kind, n, k, other, weak, edit
        if key in rows:
            raise ValueError(f"duplicate {key}")
        rows[key] = dict(zip(FIELDS, values, strict=True))
    expected = {(kind, n, k, other, weak, edit)
                for kind, n, other, weak, edit in product(("Rc", "Arc"), (0, 1, 2, 4, 7),
                                                         range(3), range(3), range(2))
                for k in range(n + 1)}
    if set(rows) != expected:
        raise ValueError("unexpected resource grid")
    return rows


def examples(rows):
    for (kind, n, k, other, weak, edit), before in rows.items():
        if edit:
            continue
        after = rows[kind, n, k, other, weak, 1]
        if before["value"] != after["value"] or before["late"] != after["late"]:
            raise ValueError("value or post-iterator control changed")
        # No information from the replacement or the decision enters the features.
        obs = dict(empty=n == 0, exhausted=n == k, alias=other > 0, weak=weak > 0,
                   multiple=n > 1, many_steps=k > 1, zero_steps=k == 0)
        changes = {name: before[name] != after[name] for name in TARGETS}
        yield kind, n, obs, changes


def learn(data, labels):
    def sample(obs, changes):
        return dict(observations=obs, decision=[changes[k] for k in labels])
    train = [sample(o, c) for kind, n, o, c in data if kind == "Rc" and n <= 2]
    test = [sample(o, c) for kind, n, o, c in data if kind == "Arc" and n > 2]
    result = discover(train)
    if result["status"] != "finite":
        raise RuntimeError(result)
    scores = []
    for contract in result["contracts"]:
        keys = contract["keys"]
        def project(r):
            return tuple(r["observations"][key] for key in keys)
        lookup = {project(r): r["decision"] for r in train}
        missing = sum(project(r) not in lookup for r in test)
        errors = sum(project(r) in lookup and lookup[project(r)] != r["decision"] for r in test)
        scores.append(dict(keys=keys, errors=errors, missing=missing, patterns=len(lookup),
                           omissions=contract["omissions"]))
    return dict(training=len(train), transfer=len(test), contracts=scores)


def analyze(raw):
    rows = parse(raw)
    data = list(examples(rows))
    results = {label: learn(data, (label,)) for label in TARGETS}
    results["joint"] = learn(data, TARGETS)
    counts = Counter(k for _, _, _, changes in data for k, v in changes.items() if v)
    return dict(sha256=hashlib.sha256(raw).hexdigest(), pairs=len(data),
                changes=dict(counts), learned=results)


def check_model(raw):
    """Test the bridge from measured Rust rows to the mathematical assumptions."""
    for key, observed in parse(raw).items():
        kind, n, k, other, weak, edit = key
        release = bool(edit and k == n)
        early = release and not other
        owns = early and k > 0
        expected = dict(value=7*k, strong=(other + 2 - int(release)) if k else 0,
                        weak=weak if k else 0, recover=int(owns), borrow=int(owns and not weak),
                        early=int(early), late=int(other == 0))
        if expected != observed:
            raise RuntimeError((kind, key, expected, observed))


def main():
    with tempfile.TemporaryDirectory() as work:
        binary = Path(work) / "probe"
        baseline = None
        for version, level in product(("1.86.0", "1.101.0"), ("0", "3")):
            rustc = ["rustc", "+" + version]
            identification = subprocess.check_output(rustc + ["-vV"], text=True)
            subprocess.run(rustc + ["--edition=2021", "-Dwarnings", "-Copt-level=" + level,
                                    str(ROOT / "resource.rs"), "-o", str(binary)], check=True, timeout=90)
            raw = subprocess.check_output([binary], timeout=30)
            result = analyze(raw)
            print("RESOURCE", version, level, identification.split("commit-hash: ")[1].splitlines()[0],
                  json.dumps(result), flush=True)
            check_model(raw)
            if result != json.loads((ROOT / "resource-baseline.json").read_text()):
                raise RuntimeError("measurements or discovered contracts changed")
            if baseline is not None and raw != baseline:
                raise RuntimeError("profiles or releases disagree")
            baseline = raw


if __name__ == "__main__":
    main()
