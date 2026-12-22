"""Recompute P23 from archived CI records. Does not execute archive programs."""
from collections import Counter
import hashlib
import math
import json
from pathlib import Path
import statistics
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from compatkit.identity import decision, history, load
from integrations.kani.probe import extract_verdict

DATA = ROOT / "evidence/p23"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_text())


def commands(path):
    entries = read(path / "commands.json")
    rows = {r["label"]: r for r in entries}
    require(len(entries) == len(rows) and all(r["seconds"] >= 0 for r in entries), path)
    return rows


def sample(path):
    meta = read(path / "capture.json")
    raw = path / "calls.tsv"
    digest, rows = load(path / "case.rs", raw)
    require(meta["source"] == digest and
            meta["observations"] == hashlib.sha256(raw.read_bytes()).hexdigest(), path)
    return digest, rows


def transitions(root, series):
    fixed = []
    summaries = []
    for month in ("03-01", "04-01", "05-01", "06-01", "07-15"):
        pin = "nightly-2025-" + month
        path = root / (series + "-" + pin)
        require(all(c["rc"] == 0 for c in commands(path).values()), pin)
        pair = []
        for mode, expected in (("fixed", "1 1 2 1 1 1 2"), ("changed", "2 2 3 2 2 1 2")):
            meta = read(path / mode / "capture.json")
            require(meta["pin"] == pin and meta["flags"] ==
                    ([] if mode == "fixed" else ["--cfg", "changed"]), pin)
            pair.append(sample(path / mode))
            require((path / (mode+"-run.out")).read_text().strip() == expected, pin)
            local = "04" <= month[:2] <= "06"
            require((path / (mode+"-run.err")).read_text().strip() ==
                    ("LOCAL" if local else ""), pin)
            symbols = (path / (mode+"-symbols.out")).read_text()
            for tag in ("Left", "Right"):
                require(f"case::monomorphic::<case::{tag}>" in symbols, pin)
        fixed.append(pair[0])
        counts = Counter(r["endpoints"] for r in history(pair))
        summaries.append(dict(counts))
        if series == "mono":
            require(counts == {"changed": 6, "match": 4, "unknown": 2}, pin)
    file_site, = [k for k,v in fixed[0][1].items() if v["method"] == "unlock"]
    trace, = [r for r in history(fixed) if r["site"] == file_site]
    require(trace["edges"] == ["provider_change", "unknown", "unknown", "provider_change"]
            and trace["endpoints"] == "unknown", series)
    return dict(unlock=trace, controls=summaries)


def consumer(path, focused):
    cmds = commands(path)
    rows = [v for k,v in sorted(sample(path)[1].items())]
    require(len(rows) == 4 and cmds["clippy"]["rc"] == 0 and
            cmds["clippy-control"]["rc"] == 1 and cmds["kani-build"]["rc"] == 0, path)
    errors = [json.loads(line) for line in (path / "clippy-control.err").read_text().splitlines()]
    require(any((r.get("code") or {}).get("code") == "clippy::len_zero" for r in errors), path)
    results = read(path / "decisions.json")
    total = Counter()
    costs = {}
    for i, label in enumerate(("reference", "same", "equivalent", "different")):
        row = results[label]
        accept = i < 2
        require(decision(rows[0], rows[i]) == row["identity"] ==
                ("match" if accept else "changed"), label)
        require(cmds["native-"+label]["rc"] == (0 if accept else 101) and
                row["kani_with_policy"] == row["clippy_with_policy"] == accept, label)
        for prop in (["broad", "exact", "policy"] if focused else ["broad", "exact"]):
            name = prop+"_"+label
            output = "\n".join((path / (name+"."+ext)).read_text() for ext in ("out", "err"))
            verdict, failed = extract_verdict(output, cmds[name]["rc"], name)
            require(verdict == row[prop] and failed ==
                    ((prop == "exact" and i == 3) or (prop == "policy" and not accept)), name)
            total[verdict] += 1
        if focused:
            require(row["triggered"] != accept and row["selective_accept"] == accept, label)
            costs[label] = cmds["policy_"+label]["seconds"]
    times = {key: cmds[key]["seconds"] for key in ("capture", "adapter", "kani-build")}
    if focused:
        times.update(all_policy=math.fsum(costs.values()),
                     selective_plus_capture=costs["equivalent"]+costs["different"]+times["capture"])
    return dict(verdicts=dict(total), seconds=times)


def machines(path, scorer):
    answers = read(path / "answers.json")
    scores = read(scorer / "scores.json")
    order = read(path / "order.json")
    require(len(scores) == 24 and scores.keys() == answers.keys() == order.keys(), path)
    cmds = commands(path)
    result = {}
    for arm in sorted(answers["t00"]):
        elapsed = []
        correct = unresolved = attempts = 0
        for task, row in answers.items():
            a,b = scores[task]["markers"]
            expected = "repair" if a != b else "preserve"
            answer = row[arm]
            data = scores[task][arm]
            require((path/task/arm/"0/case.rs").read_bytes() ==
                    (path/task/"native/0/case.rs").read_bytes(), task)
            direct = [v for k,v in sorted(sample(path/task/"direct/0")[1].items())]
            require(len(direct) == 2 and decision(*direct) == row["direct"]["attempts"][0], task)
            ok = answer["outcome"] == expected and data["final"] == [a,a]
            require(expected == scores[task]["expected"] and ok == data["correct"], task)
            if answer["outcome"] == "repair":
                require(answer["attempts"] == ["changed", "match"], task)
            correct += ok
            unresolved += answer["outcome"] == "unresolved"
            attempts += len(answer["attempts"])
            elapsed.append(answer["seconds"])
        result[arm] = dict(correct=correct, unresolved=unresolved, attempts=attempts,
                           total=math.fsum(elapsed), median=statistics.median(elapsed))
    result["setup"] = {k: cmds[k]["seconds"] for k in ("install", "adapter")}
    if "metadata" in answers["t00"]:
        result["direct_faster"] = sum(r["direct"]["seconds"] < r["metadata"]["seconds"]
                                      for r in answers.values())
    return result


def audit(root):
    manifest = read(DATA / "manifest.json")
    require({p.stem for p in DATA.glob("*.zip")} == set(manifest), "inventory")
    for name, info in manifest.items():
        path = DATA / (name + ".zip")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == info["sha256"], name)
        with zipfile.ZipFile(path) as archive:
            archive.extractall(root / name)
    result = {key: transitions(root, key) for key in ("history", "mono")}
    for pin in ("nightly-2026-11-23", "nightly-2026-12-18"):
        require(commands(root / ("consumer-"+pin))["kani-build"]["rc"] != 0, pin)
        for key in ("paired", "focused", "repeat-focused"):
            name = key+"-"+pin
            result[name] = consumer(root / name, key.endswith("focused"))
    for name, scoring in (("machine", "scores"), ("fresh", "adjudication")):
        result[name] = machines(root / name, root / scoring)
    return result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        report = audit(Path(tmp))
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if sys.argv[1:] == ["--write"]:
        (DATA / "results.json").write_text(rendered)
    else:
        require(json.loads(rendered) == read(DATA / "results.json"), "results drift")
    print(rendered)
