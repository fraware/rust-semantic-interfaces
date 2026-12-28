"""Reparse paired P29.3 executions. Never execute archived binaries or sources."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1]/"evidence/p293"
ARMS = ("original","uniform","guided","native")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_run(out, key, sites, helper=False):
    """Report one-based first entrances. Seeds in the raw log are zero-based."""
    lines = out.splitlines()
    require(lines.count("running 1 test") == 1 and
            len(re.findall(r"^test (?:\S+::)?"+re.escape(key)+r"::p28_challenge \.\.\. ok$",out,re.M)) == 1
            and "test result: ok. 1 passed; 0 failed;" in out, "test identity")
    records = [s for s in lines if s.startswith("P28 ")]
    require(len(records)==1 and records[0].startswith("P28 completed 512 hits "), "budget")
    hits = json.loads(records[0].split(" hits ")[1])
    require(len(hits)==sites and all(type(x) is int and x>=0 for x in hits), "hit vector")
    first = {}
    choices = []
    for line in lines:
        if not line.startswith("P293 "):
            continue
        if m := re.fullmatch(r"P293 first (\d+) (\d+)", line):
            site,seed = map(int,m.groups())
            require(site not in first and 0 <= seed < 512, "first occurrence")
            first[site] = seed+1
        elif m := re.fullmatch(r"P293 arm (\d+) (true|false)", line):
            require(helper and int(m[1]) == len(choices), "choice identity")
            choices.append(m[2])
        else:
            raise ValueError("unknown event")
    require(set(first) == {i for i,n in enumerate(hits) if n}, "first/hits mismatch")
    result = dict(hits=hits, first=[first.get(i) for i in range(sites)])
    if helper:
        require(len(choices)==512 and len(set(choices))==2, "one-sided helper")
        result["some"] = choices.count("true")
    return result


def compare(z, old, targets):
    for member in ("origin-head.out","Cargo.lock","prepared.out","compiler.txt","inventory.json"):
        require(old.read(member)==z.read(member), member+" drift")
    require(z.read("clean.out")==z.read("prepared.out"), "source drift")
    plan = json.loads(z.read("plan.json"))
    entries = json.loads(z.read("inventory.json"))
    events = json.loads(z.read("commands.json"))
    cmd = {e["label"]:e for e in events}
    require(len(cmd)==len(events) and all(e["rc"]==0 for e in events), "command failure")
    require("--locked" in cmd["compile"]["argv"], "unlocked build")
    exe, = [v["executable"] for v in map(json.loads,z.read("compile.out").splitlines())
            if v.get("executable") and v.get("profile",{}).get("test")]
    arms = ("guided",) if list(targets.values())==["helper"] else ARMS
    expected = [(name,arm) for name in targets for arm in arms]
    probes = plan["probes"]
    require([(r["name"],r["arm"]) for r in probes.values()] == expected, "arm inventory")
    order = [e["label"] for e in events if e["label"].startswith("run")]
    require(order == ["run0-"+k for k in probes]+["run1-"+k for k in reversed(probes)], "order")
    results = {}
    costs = Counter()
    coverage = Counter()
    for key,record in probes.items():
        name,arm,meta = record["name"], record["arm"],record["meta"]
        entry, = [e for e in entries if e.get("harness")==name]
        code = z.read(key+".rs")
        require(sha(code)==meta["sha256"] and meta["key"]==key and meta["trials"]==512, "source")
        require(len(meta["assertions"])==len(entry["sites"]) and
                all(x.encode() in code for x in meta["assertions"]), "assertion inventory")
        if arm=="original":
            require(meta["uninstrumented"]==entry["program"], "baseline program")
        if arm=="native":
            require((HERE/"native.rs").read_bytes() in code, "native comparator")
        if targets[name]!="helper":
            require(meta["assertions"]==probes[entry["key"]]["meta"]["assertions"], "oracle changed")
        else:
            require(len(meta["recovered"])==1 and "unresolved" in entry, "missing recovery")
        runs = []
        for i in range(2):
            label = f"run{i}-{key}"
            require(cmd[label]["argv"]==[exe,key+"::p28_challenge","--nocapture"], "different binary")
            runs.append(read_run(z.read(label+".out").decode(), key, len(entry["sites"]),
                                 targets[name]=="helper"))
            costs[arm] += cmd[label]["seconds"]
        require(runs[0]==runs[1], "reversal disagreement")
        if arm=="original":
            prior = json.loads(old.read("observations.json"))[key]["plain"]
            require(prior["hits"]==runs[0]["hits"] and prior["trials"]==512, "baseline observation")
        results.setdefault(name,{})[arm]=runs[0]
        coverage[arm] += sum(x>0 for x in runs[0]["hits"])
    return dict(coverage=dict(coverage), results=results, paired_seconds=dict(costs),
                build_seconds=cmd["compile"]["seconds"], discovery_seconds=plan["discovery_seconds"])


def audit():
    targets = json.loads((HERE/"targets.json").read_text())
    manifest = json.loads((DATA/"manifest.json").read_text())
    expected = {stage+"-"+project for project in targets for stage in ("initial","final")}
    require(expected == set(manifest) == {p.stem for p in DATA.glob("*.zip")}, "missing archives")
    records = {}
    for name in sorted(expected):
        project = name.split("-")[1]
        path = DATA/(name+".zip")
        require(sha(path.read_bytes())==manifest[name]["sha256"], name+" digest")
        with zipfile.ZipFile(path) as z, zipfile.ZipFile(DATA.parent/"p292"/("final-"+project+".zip")) as old:
            require(len(z.namelist())==len(set(z.namelist())), "duplicate member")
            records[name] = compare(z, old, targets[project])
    return records


if __name__=="__main__":
    result = audit()
    if sys.argv[1:] == ["--print"]:
        print(json.dumps(result, indent=2))
    else:
        require(len(sys.argv)==1 and result==json.loads((DATA/"results.json").read_text()),"summary drift")
        print("P29.3 paired evidence agrees.")
