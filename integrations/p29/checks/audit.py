"""Reparse the two development runs offline. No archive member is executed."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parents[1]
DATA = HERE.parents[1]/"evidence/p29"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def check_probe(z, commands, entry, result, guided=False):
    key = entry["key"] + ("_guided" if guided else "")
    if not guided:
        require(sha(z.read(key+".rs")) == entry["program"], key+" source")
    require(result["plain"] == result["traced"], key+" disagreement")
    record = result["plain"]
    for mode in ("plain", "traced"):
        label = key+"-"+mode
        cmd = commands[label]
        out = z.read(label+".out").decode()
        err = z.read(label+".err").decode()
        require(key+"::p28_challenge" in cmd["argv"] and "--locked" in cmd["argv"], label)
        if record["status"] == "command failure":
            require(cmd["rc"] == 101 and re.search(r"^error\[E04(?:25|33)\]", err, re.M)
                    and "running 1 test" not in out, label+" compiler diagnosis")
            continue
        require(cmd["rc"] == 0 and out.splitlines().count("running 1 test") == 1
                and key+"::p28_challenge ... ok" in out and "1 passed; 0 failed;" in out, label)
        markers = [line for line in out.splitlines() if line.startswith("P28 ")]
        require(markers == [f"P28 completed {record['trials']} hits {record['hits']}"], label+" hits")
        hits = record["hits"]
        require(record["trials"] > 0 and len(hits) == len(entry["sites"]) > 0
                and all(type(h) is int and h >= 0 for h in hits), label+" shape")
        require(record["status"] == ("sampled" if all(hits) else "missing coverage"), label)
    if "hits" not in record:
        require("functions" not in result, key+" false trace")
        return
    require(result["trace"] == "observed" and result["functions"], key+" trace")
    for step in ("merge","export"):
        require(commands[key+"-"+step]["rc"] == 0, key+" "+step)
    export = json.loads(gzip.decompress(z.read(key+"-export.json.gz")))
    positive = []
    for unit in export["data"]:
        for fn in unit["functions"]:
            if fn["count"] and fn["regions"]:
                line, _, _, _, count, index, *_ = fn["regions"][0]
                if count > 0:
                    positive.append((fn["filenames"][index], line))
    for loc in result["functions"]:
        require(any(p.endswith("/"+loc["path"]) and row == loc["line"]
                    for p,row in positive), key+" missing entry region")
    if "guided" in result:
        require(not guided and 0 in hits, key+" unexpected retry")
        check_probe(z, commands, entry, result["guided"], True)
        require(record["trials"] == result["guided"]["plain"]["trials"], key+" trial budget")


def check_run(z, case, name, previous):
    require(z.read("origin-head.out").decode().strip() == case["commit"], name+" revision")
    commands = json.loads(z.read("commands.json"))
    cmd = {c["label"]: c for c in commands}
    require(len(cmd) == len(commands), name+" duplicate command")
    if name == "first-hiroz":
        files = re.findall(rb"^diff --git a/(.*?) b/", z.read("clean.out"), re.M)
        require(cmd["clean"]["rc"] == 1 and files == [b"Cargo.lock"], name+" drift")
    else:
        prepared = z.read("prepared.out") if name.startswith("revised-") else b""
        require(cmd["clean"]["rc"] == 0 and z.read("clean.out") == prepared, name+" dirty")
        if name.startswith("revised-"):
            require(cmd["sources"]["rc"] == 0, name+" preparation")
    entries = json.loads(z.read("inventory.json"))
    results = json.loads(z.read("observations.json"))
    keys = [e["key"] for e in entries if "key" in e]
    require(len(keys) == len(set(keys)) and set(keys) == set(results), name+" inventory")
    for known in previous:
        matches = [e for e in entries if "key" in e and all(e[field] == known[field]
                   for field in ("package", "source", "harness")) and
                   e["host"] == known.get("host",known["source"])]
        require(len(matches) == 1, name+" prior binding")
    stats = Counter(harnesses=sum("harness" in e for e in entries), candidates=len(keys))
    for e in entries:
        if "key" not in e:
            require(e.get("unresolved"), name+" unclassified")
            continue
        r = results[e["key"]]
        check_probe(z, cmd, e, r)
        stats[r["plain"]["status"]] += 1
        stats["sites"] += len(e["sites"])
        hits = r["plain"].get("hits", [])
        stats["hit"] += sum(h > 0 for h in hits)
        if "guided" in r:
            other = r["guided"]["plain"]["hits"]
            stats["extra"] += sum(a == 0 and b > 0 for a,b in zip(hits,other))
            stats["lost"] += sum(a > 0 and b == 0 for a,b in zip(hits,other))
    return dict(stats)


def audit():
    cases = json.loads((HERE/"development.json").read_text())
    reference = json.loads((HERE.parent/"p28/external.json").read_text())
    calibration = json.loads((HERE.parent/"p28/calibration.json").read_text())
    manifest = json.loads((DATA/"manifest.json").read_text())
    names = {stage+"-"+project for project in cases for stage in ("first","revised")}
    require(names == set(manifest) == {p.stem for p in DATA.glob("*.zip")}, "missing archives")
    summary = {}
    first = {}
    for name in sorted(names):
        project = name.split("-")[1]
        path = DATA/(name+".zip")
        require(sha(path.read_bytes()) == manifest[name]["sha256"], name+" digest")
        previous = calibration.values() if project == "logical" else [reference[project]]
        with zipfile.ZipFile(path) as z:
            require(len(z.namelist()) == len(set(z.namelist())), name+" duplicate member")
            summary[name] = check_run(z, cases[project], name, previous)
            # Detect changing denominators or preparation drift across experiments.
            entries = json.loads(z.read("inventory.json"))
            snapshot = (z.read("compiler.txt"), z.read("Cargo.lock"), z.read("clean.out"),
                        [(e["source"], e.get("source_sha256"), e.get("harness"), e.get("sites"))
                         for e in entries])
            if name.startswith("first-"):
                first[project] = snapshot
            else:
                require(snapshot == first[project], name+" changed comparison context")
    return summary


if __name__ == "__main__":
    result = audit()
    if sys.argv[1:] == ["--print"]:
        print(json.dumps(result, indent=2))
    else:
        require(len(sys.argv) == 1 and result == json.loads((DATA/"results.json").read_text()),
                "summary mismatch")
        print("P29 development evidence agrees, including incomplete and failed attempts.")
