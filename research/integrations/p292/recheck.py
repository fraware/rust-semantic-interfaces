"""Verify the structured development cohort against the preserved P29.1 inventory."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1]/"evidence/p292"
BASE = DATA.parent/"p29"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def probe(z, commands, entry, obs):
    key = entry["key"]
    require(digest(z.read(key+".rs")) == entry["program"], key+" source")
    require(obs["plain"] == obs["traced"], key+" divergent runs")
    status = obs["plain"]["status"]
    for mode in ("plain", "traced"):
        label = key+"-"+mode
        cmd = commands[label]
        out = z.read(label+".out").decode()
        err = z.read(label+".err").decode()
        require(key+"::p28_challenge" in cmd["argv"] and "--locked" in cmd["argv"], label)
        if status == "command failure":
            require(cmd["rc"] == 101 and re.search(r"^error\[E\d+\]", err, re.M)
                    and "running 1 test" not in out, label+" compiler diagnosis")
            continue
        require(cmd["rc"] == 0 and out.splitlines().count("running 1 test") == 1
                and key+"::p28_challenge ... ok" in out and "1 passed; 0 failed;" in out, label)
        markers = [line for line in out.splitlines() if line.startswith("P28 ")]
        hits = obs[mode]["hits"]
        require(obs[mode]["trials"] == 512 and markers == [f"P28 completed 512 hits {hits}"],
                label+" wrong schedule")
        require(len(hits) == len(entry["sites"]) > 0 and all(type(h) is int and h >= 0 for h in hits),
                label+" shape")
        require(status == ("sampled" if all(hits) else "missing coverage"), label)
    if status == "command failure":
        require("functions" not in obs, key+" false trace")
        return
    require(obs["trace"] == ("observed" if obs["functions"] else "no mapped function"), key)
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
    for loc in obs["functions"]:
        require(any(p.endswith("/"+loc["path"]) and row == loc["line"]
                    for p,row in positive), key+" missing entry region")


def compare(z, old):
    for member in ("origin-head.out", "Cargo.lock", "compiler.txt", "prepared.out"):
        require(z.read(member) == old.read(member), member+" changed")
    rows = json.loads(z.read("commands.json"))
    cmd = {row["label"]: row for row in rows}
    require(len(cmd) == len(rows) and not cmd["clean"]["rc"] and not cmd["sources"]["rc"]
            and z.read("clean.out") == z.read("prepared.out"), "workspace drift")
    entries = json.loads(z.read("inventory.json"))
    baseline = json.loads(old.read("inventory.json"))
    results = json.loads(z.read("observations.json"))
    counts = Counter()
    seen = set()
    for prev, entry in zip(baseline, entries, strict=True):
        for field in ("source", "harness", "source_sha256", "package", "sites", "line"):
            require(prev.get(field) == entry.get(field), "inventory drift "+field)
        if "key" in prev:
            require(prev == entry, "original projection changed")
            counts["prior"] += 1
        elif "key" in entry:
            key = entry["key"]
            require("unresolved" in prev and entry.get("shapes") and key not in seen, key)
            seen.add(key)
            obs = results[key]
            probe(z, cmd, entry, obs)
            counts["new"] += 1
            counts[obs["plain"]["status"]] += 1
            counts["sites"] += len(entry["sites"])
            counts["hit"] += sum(h > 0 for h in obs["plain"].get("hits", []))
            counts["mapped"] += bool(obs.get("functions"))
        else:
            require(entry.get("unresolved"), "missing classification")
            counts["unsupported" if "harness" in entry else "unparsed"] += 1
    require(set(results) == seen, "incomplete replay")
    return dict(counts)


def control(z):
    raw = z.read("control.rs")
    require(raw == (HERE/"control.rs").read_bytes(), "changed control")
    meta = json.loads(z.read("probe/domain.json"))
    require(meta["source_sha256"] == digest(raw) and meta["generated"] ==
            digest(z.read("probe/challenge.rs")), "changed probe")
    require(meta["explicit_vec_bounds"] == {"1": 3}, "lost vector bound")
    native = z.read("native.log").decode()
    require("test result: ok. 1 passed; 0 failed;" in native, "control failed")
    hits, = re.findall(r"^P28 completed 512 hits (\[.*\])$", native, re.M)
    a,b,c,d = json.loads(hits)
    require(min(a,b,c,d) > 0 and a+b == c+d == 512, "control uncovered")
    kani = z.read("kani.log").decode()
    require("VERIFICATION:- SUCCESSFUL" in kani and "1 successfully verified harnesses, 0 failures"
            in kani, "Kani control failed")
    return json.loads(hits)


def audit():
    manifest = json.loads((DATA/"manifest.json").read_text())
    cases = json.loads((HERE.parent/"p29/development.json").read_text())
    expected = {stage+"-"+case for stage in ("first","boolean","final") for case in cases}
    require(expected | {"matched-control"} == set(manifest) == {p.stem for p in DATA.glob("*.zip")},
            "archive set")
    summary = {}
    for name in sorted(manifest):
        path = DATA/(name+".zip")
        require(digest(path.read_bytes()) == manifest[name]["sha256"], name+" digest")
        with zipfile.ZipFile(path) as z:
            require(len(z.namelist()) == len(set(z.namelist())), name+" duplicate member")
            if name == "matched-control":
                summary[name] = control(z)
            else:
                project = name.split("-")[1]
                with zipfile.ZipFile(BASE/("revised-"+project+".zip")) as old:
                    summary[name] = compare(z, old)
    return summary


if __name__ == "__main__":
    result = audit()
    if sys.argv[1:] == ["--print"]:
        print(json.dumps(result, indent=2))
    else:
        require(len(sys.argv) == 1 and result == json.loads((DATA/"results.json").read_text()),
                "summary mismatch")
        print("P29.2 structured evidence agrees.")
