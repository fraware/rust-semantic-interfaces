"""Re-score CI output offline. The manifest and runner are trust anchors."""
import hashlib
import json
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path

DATA = Path(__file__).resolve().parents[2]/"evidence/p295"
FULL = "placed_npc_reference_scale_keeps_the_retail_grouping"
OTHER = "a_placed_reference_without_an_npc_base_keeps_its_scale"
FIX = "61e27c3d555263ccb3c7418b5107b20468f86e82"
REVISIONS = {
    "cases-math": ("81f2dc674b1b1fb22cb075d05edd91846cfba3c9", "e9782cecbb8b3c8a8fa7c816c8798597b8f69648"),
    "cases-width": ("452a567d8a756401d0939ac9c2aa424b110ca8f5", "6ba498420f69e4ef7cb1689ef889db2ef3571fea"),
}
DOMAINS = {"signed":65536, "unsigned":65536, "width":65536, "width_skip":32768, "width_clean":16384}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def status(text, marker):
    hits = re.findall(r' - Status: (\w+)\s+- Description: "{1,2}'+re.escape(marker)+r'"{1,2}\n', text)
    require(len(hits) == 1, "missing or ambiguous "+marker)
    return hits[0]


def classify(probe, pair):
    entry = status(probe, "P295_ENTER")
    comparison = status(pair, "P295_COMPARE")
    result = status(pair, "P295_DIFFERENT")
    require(entry == comparison, "reach disagreement")
    if entry == "UNREACHABLE" and result == "UNREACHABLE":
        return "excluded"
    require(entry == "SATISFIED" and result in ("SUCCESS","FAILURE"), "unknown outcome")
    return "different" if result == "FAILURE" else "equal on domain"


class Log:
    def __init__(self, name, pin):
        path = DATA/(name+".zip")
        require(hashlib.sha256(path.read_bytes()).hexdigest() == pin["digest"], name)
        self.z = zipfile.ZipFile(path)
        require(len(self.z.namelist()) == len(set(self.z.namelist())), name)
        rows = json.loads(self.read("commands.json"))
        self.cmd = {r["tag"]:r for r in rows}
        require(len(rows) == len(self.cmd), "duplicate command")
        require(pin["conclusion"] == ("failure" if name == "failed-native" else "success"), name)
        for tag,r in self.cmd.items():
            require(r["seconds"] > 0 and r["rc"] in (0,1,101), tag)
            if r["args"][0] in ("git","cargo","rustc") and name != "failed-native" and tag != "old-target":
                require(r["rc"] == 0, tag)
        name = name.replace("upstream-", "cases-")
        if name in REVISIONS:
            require(tuple(self.read(k+"-head.out").strip() for k in ("old","new")) == REVISIONS[name],name)
        else:
            require(self.read("after-head.out").strip() == FIX,name)
        if "facts.json" in self.z.namelist():
            self.facts = json.loads(self.read("facts.json"))

    def read(self, path):
        return self.z.read(path).decode()

    def elapsed(self, tag):
        return self.cmd[tag]["seconds"]

    def proof(self, tag, harness, sha, failed=False):
        row = self.cmd[tag]
        require(row["args"] == ["kani","scale.rs","--harness",harness],tag)
        require(self.read(tag+".sha256") == sha and re.fullmatch("[a-f0-9]{64}",sha),tag)
        out = self.read(tag+".out")
        require("Kani Rust Verifier 0.68.0" in out and "CBMC 6.11.0" in out
                and "Checking harness " in out and harness+"..." in out,tag)
        require(row["rc"] == int(failed) and
                re.findall("VERIFICATION:- (\\w+)",out) == ["FAILED" if failed else "SUCCESSFUL"],tag)
        if failed:
            require(out.count("Failed Checks:") == 1,tag)
        return out


def historical(log, key):
    facts = log.facts[key]
    require(not facts["cut"],key)
    old, new = (facts["shadow"][k] for k in ("old","new"))
    require(old["source"] != new["source"] and old["executable"] != new["executable"],key)
    errors = []
    for side, unit, field in (("old",old,"before"),("new",new,"after")):
        tag = key+"-"+side
        require(facts[field] == unit["source"] and unit["fresh"] is False,tag)
        messages = [json.loads(s) for s in log.read(tag+"-cargo.out").splitlines()]
        require([m["fresh"] for m in messages if m["reason"]=="compiler-artifact" and m["executable"]]
                == [False],tag)
        native = log.read(tag+"-native.out")
        counts = re.findall(r"^COUNTS (\d+) (\d+)$",native,re.M)
        require(len(counts)==1 and int(counts[0][0])==DOMAINS[key],tag)
        error = int(counts[0][1])
        errors.append(error)
        require(log.cmd[tag+"-native"]["rc"] == (101 if error else 0),tag)
        out = log.proof(tag,"check_domain",unit["source"],bool(error))
        require(status(out,"P295DOMAIN")=="SATISFIED" and
                status(out,"ORACLE")==("FAILURE" if error else "SUCCESS"),tag)
    require(errors[1] == 0,key)
    probe = log.proof(key+"-probe","check_domain",facts["probe"],bool(errors[0]))
    pair = log.proof(key+"-pair","check_domain",facts["paired"],bool(errors[0]))
    require(all(status(out,"P295DOMAIN")=="SATISFIED" for out in (probe,pair)),key)
    decision = classify(probe,pair)
    require((decision=="different")==bool(errors[0]),key)
    return dict(inputs=DOMAINS[key], errors=errors, result=decision,
                seconds={s:round(log.elapsed(key+"-"+s),5) for s in
                         ("probe","pair","new","new-native","new-cargo")},
                extraction_seconds=round(facts["seconds"],5))


def check_cut(log, tag, harness, info):
    require(info["cut"],tag)
    out = log.proof(tag,harness,info["probe"])
    expected = ("UNREACHABLE","SATISFIED") if harness==FULL else ("SATISFIED","UNREACHABLE")
    require((status(out,"P295_ENTER"),status(out,"P295_OTHER")) == expected,tag)


def controlled(logs):
    p = logs["path-probes"]
    info = p.facts["else"]
    require(not info["cut"], "original run")
    for tag,field in (("old","before"),("new","after")):
        out = logs["path-"+tag].proof(tag,FULL,info[field])
        require("2 of 2 cover properties satisfied" in out,tag)
    require(status(p.proof("whole-probe",FULL,info["probe"]),"P295_ENTER")=="UNREACHABLE","whole")
    p.proof("other-old",OTHER,info["before"])
    controls = {}
    for mode in ("else","then","neutral"):
        f = p.facts[mode]
        require(f["before"]==info["before"],mode)
        probe = p.proof(mode+"-probe",OTHER,f["probe"])
        pair = p.proof(mode+"-pair",OTHER,f["paired"],mode=="else")
        controls[mode] = classify(probe,pair)
        out = p.proof(mode+"-shadow",OTHER,f["after"],mode=="else")
        if mode=="else":
            require("Failed Checks: assertion failed: same(placed_reference_scale" in out,mode)
    require(controls=={"then":"excluded","else":"different","neutral":"equal on domain"},"controls")
    native = logs["path-native"]
    require(native.facts["probe"]["probe"]==info["probe"],"probe identity")
    rows = native.facts["results"]
    require(rows["old"]["binary"]==rows["warm"]["binary"]!=rows["new"]["binary"],"binary")
    for tag in ("old","warm","new"):
        require(rows[tag]["fresh"]==(tag=="warm") and
                rows[tag]["source"]==info["after" if tag=="new" else "before"],tag)
        require(native.cmd[tag+"-native"]["rc"]==(101 if tag=="new" else 0),tag)
    require("6 passed; 1 failed" in native.read("new-native.out"),"native control")
    failed = logs["failed-native"]
    require("believes it's in a workspace" in failed.read("old-cargo.err"),"failed attempt")
    cut = logs["path-cut"]
    require(len(cut.facts)==3,"cut trials")
    for i,f in enumerate(cut.facts):
        require((f["before"],f["after"])==(info["before"],info["after"]),"edit mismatch")
        for tag,harness in (("whole",FULL),("other",OTHER)):
            check_cut(cut,tag+str(i),harness,f)
    return dict(controls=controls,old=logs["path-old"].elapsed("old"),
                new=logs["path-new"].elapsed("new"),original_probe=p.elapsed("whole-probe"),
                first_call=[cut.elapsed("whole"+str(i)) for i in range(3)],
                native_build=native.elapsed("new-cargo"),native_test=native.elapsed("new-native"))


def matched(logs):
    log = logs["path-matched"]
    trial = logs["path-cut"].facts[0]
    rows = []
    require(len(log.facts)==2,"trial count")
    for number, row in enumerate(log.facts):
        i = str(number)
        info = row["info"]
        require(all(info[k]==trial[k] for k in ("before","after","probe")),"trial drift")
        check_cut(log,"probe-whole"+i,FULL,info)
        check_cut(log,"probe-other"+i,OTHER,info)
        require("2 of 2 cover properties satisfied" in
                log.proof("full-whole"+i,FULL,info["after"]),"full proof")
        for arm in ("full","screen"):
            out = log.proof(arm+"-other"+i,OTHER,info["after"],True)
            require("Failed Checks: assertion failed: same(placed_reference_scale" in out,arm)
        full = ["full-whole"+i,"full-other"+i]
        screen = ["probe-whole"+i,"probe-other"+i,"screen-other"+i]
        order = full+screen if number==0 else screen+full
        require([k for k in log.cmd if k in order]==order,"schedule")
        for arm,tags in (("full",full),("screen",screen)):
            require(row[arm] >= sum(log.elapsed(k) for k in tags),arm)
        rows.append(dict(full=row["full"],screen=row["screen"],difference=row["full"]-row["screen"]))
    return rows


def upstream(logs):
    results = {}
    for task, counts in (("math",[72,72]), ("width",[39,40])):
        log = logs["upstream-"+task]
        target = "p295_signed_distance" if task=="math" else "test_stacked_variation_selectors_before_ligature"
        for label, count in zip(("old","new"),counts):
            raw = log.read(label+"-suite.out")
            require(sum(map(int,re.findall(r"test result: ok. (\d+) passed",raw)))==count,label)
            tag = label+"-target"
            out = log.read(tag+".out")
            require(log.cmd[tag]["rc"]==(101 if label=="old" else 0),tag)
            require(target+" ... "+("FAILED" if label=="old" else "ok") in out,tag)
        old = log.read("old-target.out")
        require("left: 16256" in old if task=="math" else
                "left: 2" in old and "right: 3" in old,task)
        results[task] = dict(passing=counts, targeted=["failed","passed"],
                             seconds={tag:round(log.elapsed(tag),4) for tag in
                                      ("old-suite","old-target","new-suite","new-target")})
    return results


def score():
    manifest = json.loads((DATA/"manifest.json").read_text())
    logs = {k:Log(k,pin) for k,pin in manifest.items()}
    cases = {k:historical(logs["cases-width" if k.startswith("width") else "cases-math"],k)
             for k in DOMAINS}
    costs = {}
    for k,entry in manifest.items():
        def seconds(a,b):
            return round((datetime.fromisoformat(entry[b])-datetime.fromisoformat(entry[a])).total_seconds(),3)
        costs[k] = dict(job=seconds("started","finished"), setup=seconds("setup","ready"))
    return dict(cases=cases, upstream=upstream(logs), controlled=controlled(logs), matched=matched(logs), runner_seconds=costs)


if __name__=="__main__":
    result = score()
    if sys.argv[1:] == ["--print"]:
        print(json.dumps(result,indent=2))
    else:
        require(len(sys.argv)==1 and result==json.loads((DATA/"results.json").read_text()),"summary drift")
        print("P29.5 evidence agrees")
