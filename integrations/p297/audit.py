"""Verify original archives and reconstruct outcome counts. Never run upstream code."""
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1]/"evidence/p297"
ARMS = ("native","kit","property")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_native(out,err,cases,markers):
    statuses = {}
    for line in out.splitlines():
        if line.startswith("P297 "):
            _,idx,arm,row,value = line.split()
            key = (int(idx),arm,int(row))
            require(key not in statuses and value in ("true","false"),"duplicate or invalid result")
            statuses[key] = value=="true"
    failures, started = {}, []
    if markers:
        for record in err.split("P297_BEGIN ")[1:]:
            first,*body = record.splitlines()
            idx,arm,row = first.split()
            key = (int(idx),arm,int(row))
            started.append(key)
            m = re.search(r"panicked at ([^\n]+):\n([^\n]+)","\n".join(body))
            if m:
                failures[key] = list(m.groups())
        require(Counter(started)==Counter(statuses.keys()),"mismatched entries")
        require(set(failures)=={k for k,v in statuses.items() if not v},"panic attribution")
    expected = {(i,a,j) for i,c in enumerate(cases) for a in ARMS for j in range(len(c["rows"][a]))}
    require(expected and set(statuses)==expected,"trace inventory")
    require("test result: ok. "+str(len(cases))+" passed; 0 failed;" in out,"native completion")
    result = {}
    for arm in ARMS:
        hits = []
        unique = 0
        for i,c in enumerate(cases):
            rows = c["rows"][arm]
            require(0<len(rows)<=64 and all(len(r)==len(c["types"]) for r in rows),"budget")
            unique += len(set(map(tuple,rows)))
            for j,args in enumerate(rows):
                key = (i,arm,j)
                if not statuses[key]:
                    hits.append(dict(api=c["name"],index=j,args=args,panic=failures.get(key)))
        result[arm] = dict(calls=sum(k[1]==arm for k in statuses),unique=unique,hits=hits)
    return result


def verification(out,rc):
    if rc==124:
        return dict(state="timeout")
    if rc==0 and "VERIFICATION:- SUCCESSFUL" in out and "1 of 1 cover properties satisfied" in out:
        return dict(state="passed")
    checks = re.findall(r'Failed Checks: (.+)\n File: "(.+?)", line (\d+), in (.+)',out)
    if rc==1 and "VERIFICATION:- FAILED" in out and checks:
        return dict(state="failed",checks=[list(c) for c in checks])
    return dict(state="unresolved")


def read(z,name):
    def text(key):
        return z.read(key).decode(errors="replace")
    rows = json.loads(text("commands.json"))
    cmd = {row["tag"]:row for row in rows}
    require(len(cmd)==len(rows) and all(x["seconds"]>0 for x in rows),"commands")
    result = dict(revision=text("head.out").strip(),seconds={k:round(v["seconds"],5) for k,v in cmd.items()})
    if name in ("consumer","repair"):
        require(result["revision"]=="73193b7c836794c2a0ea7f73698fa65bb77bd8f5","consumer pin")
        if name=="repair":
            before,after = text("before.out"),text("after.out")
            require(cmd["before"]["rc"]==1 and "Failed Checks: attempt to add with overflow" in before,
                    "missing original overflow")
            require(cmd["after"]["rc"]==0 and "VERIFICATION:- SUCCESSFUL" in after and
                    "2 of 2 cover properties satisfied" in after and
                    len(re.findall(r"p297_december\.assertion\.\d+\s+- Status: SUCCESS",after))==2,
                    "repair assertions")
            require(cmd["unit"]["rc"]==0 and "30 passed; 0 failed" in text("unit.out"),"unit")
            result["assertions"] = 2
        else:
            require("attempt to add with overflow" in text("debug.err"),"consumer panic")
        for tag in ("debug","release"):
            require(cmd[tag]["rc"]==0,tag)
            observed = re.findall(r"^YEAR (-?\d+) (\w+)$",text(tag+".out"),re.M)
            require([int(i) for i,v in observed]==[2000,-2147483648,2147483647],tag)
            result[tag] = dict(observed)
        expected = {"2000":"accepted","-2147483648":"error","2147483647":"error"}
        require(result["release"]==expected,"release")
        if name=="consumer":
            expected["2147483647"] = "panic"
        require(result["debug"]==expected,"debug")
        return result
    if "plan.json" in z.namelist():
        d = json.loads(text("plan.json"))
        require((d["revision"],d["prior"])==(result["revision"],text("prev.out").strip()),"parent")
        cases = d["candidates"][:8]
        result.update(candidates=len(d["candidates"]),proofs=len(d["proofs"]),skipped=d["skipped"],
                      analysis_seconds=d["analysis_seconds"],apis=[c["name"] for c in cases])
        if not cases:
            return dict(result,state="no eligible API")
        phase = "discovery-test"
    else:
        phase = "reveal-test"
        key = name.split("-",1)[1]
        correction = {"chrono":"6adaa5240c26fecb7bd9077334a91f8f67f4f3fe",
                      "jiff":"afc23a269faadff5fb19bd91f42977db489fb73e"}
        require(result["revision"]==correction[key],"correction")
        message = ("attempt to subtract with overflow" if key=="chrono" else
                   "a Display implementation returned an error unexpectedly")
        require(cmd["parent-test"]["rc"]==101 and message in text("parent-test.err")
                and "post_disclosure ... FAILED" in text("parent-test.out"),"parent failure")
        cases = json.loads((HERE/"sealed"/(key+".json")).read_text())
        with zipfile.ZipFile(DATA/("trial-"+key+".zip")) as original:
            prior = json.loads(original.read("plan.json"))
        require(prior["revision"]==text("parent.out").strip(),"not a direct child")
        require(cases==[{k:c[k] for k in ("path","name","types","rows")}
                        for c in prior["candidates"][:8]],"schedule drift")
        if name.startswith("fixed-"):
            require(cmd["clean"]["rc"]==101 and "no matching package" in text("clean.err")
                    and "corrected-test" not in cmd,"unexpected interruption")
            return dict(result,state="incomplete following parent failure",stage="clean")
        require(cmd["clean"]["rc"]==0 and cmd["corrected-test"]["rc"]==0,"corrected test")
        result["informed"] = [cmd[tag]["rc"] for tag in ("parent-test","corrected-test")]
        require("test post_disclosure ... ok" in text("corrected-test.out"),"corrected execution")
    for tag in ("replay","symbolic"):
        if tag in cmd:
            require(cmd[tag]["args"]==["cargo","kani","--lib","--harness","p297_obligation"],tag)
            result[tag] = verification(text(tag+".out"),cmd[tag]["rc"])
    if cmd[phase]["rc"]!=0:
        return dict(result,state="unresolved native run",exit_code=cmd[phase]["rc"])
    result["native_runs"] = read_native(text(phase+".out"),text(phase+".err"),cases,
                                       name not in ("calendar","guards","checked"))
    return result


def score():
    manifest = json.loads((DATA/"manifest.json").read_text())
    expected = {"trial-"+n for n in ("calendar","checked","guards","finalcal","joined",
                                      "chrono","jiff","consumer","repair")}
    expected.update(prefix+repo for prefix in ("fixed-","rerun-") for repo in ("jiff","chrono"))
    require(set(manifest)==expected,"archive inventory")
    scores = {}
    for tag,m in manifest.items():
        path = DATA/(tag+".zip")
        require(sha(path.read_bytes())==m["digest"],tag)
        name = tag.removeprefix("trial-")
        with zipfile.ZipFile(path) as z:
            require(len(z.namelist())==len(set(z.namelist())),tag)
            result = read(z,name)
        def elapsed(a,b):
            return round((datetime.fromisoformat(m[b])-datetime.fromisoformat(m[a])).total_seconds(),3)
        result["command_seconds"] = round(sum(result["seconds"].values()),4)
        result.update(job_seconds=elapsed("started","finished"), setup_seconds=elapsed("setup","ready"))
        scores[name] = result
    for repo in ("chrono","jiff"):
        for run in (repo,"rerun-"+repo):
            require("native_runs" in scores[run] and all(r["calls"]==512 and not r["hits"]
                        for r in scores[run]["native_runs"].values()),run)
    require(scores["chrono"]["symbolic"]["state"]=="passed" and
            scores["jiff"]["symbolic"]["state"]=="timeout","symbolic controls")
    require({c[0] for c in scores["calendar"]["symbolic"]["checks"]}==
            {"attempt to add with overflow","attempt to subtract with overflow"},"initial discovery")
    for run in ("joined","finalcal"):
        hits = scores[run]["native_runs"]["kit"]["hits"]
        upper = [h for h in hits if h["panic"][1]=="attempt to add with overflow"]
        require(len(upper)==2 and all(h["index"]==16 and h["args"]==[2147483647,12,31,23,59,1,1]
                                     for h in upper),"December witness")
    return scores


if __name__=="__main__":
    result = score()
    if sys.argv[1:]==["--print"]:
        print(json.dumps(result,indent=2))
    else:
        require(len(sys.argv)==1 and result==json.loads((DATA/"results.json").read_text()),"drift")
        print("P29.7 evidence agrees")
