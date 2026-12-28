"""Re-score all recorded schedules from the original CI archives, offline."""
from datetime import datetime
import json
from pathlib import Path
import re
import sys
import zipfile
from gate import decision, digest, proof

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1]/"evidence/p296"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verdict(raw,harness,rc):
    text = raw.decode(errors="replace")
    if proof(text,harness,rc):
        return "pass"
    if (rc==1 and "VERIFICATION:- FAILED" in text and "Failed Checks:" in text and
            "Checking harness "+harness+"..." in text and
            "Complete - 0 successfully verified harnesses, 1 failures, 1 total." in text):
        return "failed property"
    return "unresolved"


def score_run(z, name, commands):
    report = json.loads(z.read("report.json"))
    facts = report["binding"]
    config = report["config"]
    for key in ("compiler","verifier"):
        require(config[key]==z.read(key+".out").decode(),key)
    require({"kani","kani-driver","kani-compiler","cbmc","goto-cc","goto-instrument"} <=
            {Path(p).name for p,v in config["binaries"].items() if re.fullmatch("[a-f0-9]{64}",v)},
            "toolchain inventory")
    require(facts["old"]!=facts["new"] and facts["probe"]!=facts["old"],"unchanged")
    require([s["tag"] for s in facts["sites"]]==
            ["P296_SITE_"+str(i) for i in range(len(facts["sites"]))],"site inventory")
    schedule = json.loads((HERE/"native.json").read_text()).get({"repeat":"controls","edition":"sort","stubs":"sort"}.get(name,name))
    if schedule:
        require(schedule["scope"]==list(report["rows"]),name)
    rows = {}
    screened = facts["binding_seconds"]
    all_new = 0
    named = facts.get("selection_seconds",0)
    informed = 0
    for i,(harness,row) in enumerate(report["rows"].items()):
        args = ["kani","subject.rs","--harness",harness] + (["-Z","stubbing"] if name=="stubs" else [])
        ctx = digest(json.dumps([config,args],sort_keys=True,separators=(",",":")).encode())
        require(args==row["args"] and ctx==row["context"],"context")
        records = {}
        outcomes = {}
        times = {}
        for phase in ("old","probe","new"):
            info = row["runs"][phase]
            tag = f"{i}-{phase}"
            cmd = commands[tag]
            raw = z.read(tag+".out")
            require(info["tag"]==tag and cmd["args"]==args and cmd["rc"]==info["rc"],tag)
            require(info["sha"]==digest(raw) and info["sources"]==facts[phase] and
                    info["context"]==ctx,tag)
            records[phase] = dict(info,raw=raw)
            times[phase] = cmd["seconds"]
            outcomes[phase] = verdict(raw,harness,info["rc"])
        answer = decision(facts,harness,records,ctx,row["pin"])
        require(answer==row["decision"],harness)
        candidate = answer=="review:excluded"
        if candidate:
            require(all(v=="pass" for v in outcomes.values()),"unsafe shadow "+harness)
        all_new += times["new"]
        screened += times["probe"]+row["scoring"]+(0 if candidate else times["new"])
        if harness in facts.get("native",[]) or outcomes["old"]!="pass":
            named += times["new"]
        elif "native" in facts:
            require(outcomes["new"]=="pass","name baseline missed "+harness)
        if schedule and (harness in schedule["selection"] or outcomes["old"]!="pass"):
            informed += times["new"]
        elif schedule:
            require(outcomes["new"]=="pass","manual baseline missed "+harness)
        markers = re.findall(r' - Status: (\w+)\s+- Description: "(P296_SITE_\d+)"',
                             records["probe"]["raw"].decode(errors="replace"))
        rows[harness] = dict(verdicts=outcomes,seconds=times,markers=[list(pair) for pair in markers],decision=answer,
                             expensive=outcomes["old"]=="pass" and times["old"]>=10)
    require(rows and all(v>0 for v in (screened,all_new)),"empty schedule")
    return dict(rows=rows,seconds=dict(full=all_new,screen=screened,
                names=named if "native" in facts else None,
                informed_execution=informed if schedule else None))


def scan(z,retry=False):
    pins = json.loads((HERE/"pins.json").read_text())
    out = {}
    for i,(repo,rev) in enumerate(pins.items()):
        if retry and repo!="spareware-co-op/spareware":
            continue
        row = json.loads(z.read(f"scan-{i}.json"))
        require((row["repo"],row["rev"])==(repo,rev),repo)
        entries = row.get("results",{})
        out[repo] = dict(scanned=row.get("count"),error=row.get("error"),considered=len(entries),
                         bound=[k for k,v in entries.items() if "error" not in v])
    return out


def cargo(z,name,cmd):
    data = json.loads(z.read("cargo.json"))
    f = data["binding"]
    require(f["revision"]==name and len(f["sites"])==1,"revision")
    require(f["sites"][0]["function"]=="impl Epoch::maybe_from_gregorian","binding")
    require(data["context"]==digest(json.dumps([data["config"],data["args"]],
             sort_keys=True,separators=(",",":")).encode()),"context")
    numbers = {}
    for phase in ("old","probe","new"):
        r = data["runs"][phase]
        require(r["rc"]==cmd[phase]["rc"]==0 and r["lock"]==data["config"]["lock"],phase)
        require(cmd[phase]["args"]==data["args"] and r["source"]==f[phase]["src/epoch.rs"],phase)
        out = z.read(phase+".out").decode()
        require("Checking harness epoch::formal_epoch_reciprocity_tai..." in out and
                "VERIFICATION:- SUCCESSFUL" in out and "0 of 380 failed" in out and
                "P296_SITE_" not in out and re.search(
                    r"epoch::formal_epoch_reciprocity_tai\.assertion\.1\s+- Status: SUCCESS",out),phase)
        numbers[phase] = cmd[phase]["seconds"]
    for phase,line in (("old-native",735),("new-native",754)):
        numbers[phase] = cmd[phase]["seconds"]
        if name.startswith("2fdc"):
            raw = z.read(phase+".err").decode()
            require(cmd[phase]["rc"]==101 and "attempt to subtract with overflow" in raw
                    and f"src/epoch.rs:{line}:" in raw,phase)
        else:
            require(cmd[phase]["rc"]==0 and b"calendar returned, is_err=true" in z.read(phase+".out"),phase)
    require(f["native"]==[],"name baseline")
    numbers["screen"] = f["binding_seconds"]+numbers["probe"]+numbers["new"]
    numbers["name_selection"] = f["selection_seconds"]
    return dict(seconds=numbers,decision="rerun:missing marker",prior_expensive=numbers["old"]>=10,
                native_boundary="panic" if name.startswith("2fdc") else "returned error")
def boundary(z,commands):
    f = json.loads(z.read("boundary.json"))
    require([s["file"] for s in f["sites"]]==["src/epoch.rs","src/errors.rs"],"changed files")
    require(f["parent"]=="2fdc2c949726fef5b0f228a7d320c0de903bed4b" and
            f["revision"]=="509a79ae3482bd5644f3c3dfe48de45531f53e7b","history")
    for phase,line in (("initial",735),("old",754),("probe",754),("new",None)):
        out = z.read(phase+".out").decode()
        require(commands[phase]["args"]==["cargo","kani","--lib","--harness","p296_calendar_boundary"]
                and "Checking harness epoch::p296_calendar_boundary..." in out,phase)
        if line:
            require(commands[phase]["rc"]==1 and "VERIFICATION:- FAILED" in out
                    and "Failed Checks: attempt to subtract with overflow" in out
                    and f'File: "src/epoch.rs", line {line}, in epoch::Epoch::maybe_from_gregorian' in out,phase)
        else:
            require(commands[phase]["rc"]==0 and "VERIFICATION:- SUCCESSFUL" in out
                    and re.search(r"epoch::p296_calendar_boundary\.assertion\.1\s+- Status: SUCCESS",out),phase)
    require(b'P296_SITE_0' in z.read("probe.out") and b'P296_SITE_1' not in z.read("probe.out"),"sites")
    return dict(lines=[735,754],checked="Err(Errors::Overflow)",
                commands={k:commands[k]["seconds"] for k in ("initial","old","probe","new")})
def score():
    meta = json.loads((DATA/"manifest.json").read_text())
    results = {}
    for key,m in meta.items():
        name = key.removeprefix("uncut-")
        path = DATA/(key+".zip")
        require(digest(path.read_bytes())==m["digest"],key)
        with zipfile.ZipFile(path) as z:
            require(len(z.namelist())==len(set(z.namelist())),key)
            events = json.loads(z.read("commands.json"))
            commands = {r["tag"]:r for r in events}
            require(len(events)==len(commands) and all(r["seconds"]>0 for r in events),key)
            if name in ("inventory","retry"):
                result = dict(inventory=scan(z,name=="retry"))
            elif name=="boundary":
                result = boundary(z,commands)
            elif "cargo.json" in z.namelist():
                result = cargo(z,name,commands)
            elif "report.json" in z.namelist():
                result = score_run(z,name,commands)
            else:
                require(m["conclusion"]=="failure","missing report")
                result = dict(outcome="unresolved")
            def elapsed(a,b):
                return round((datetime.fromisoformat(m[b])-datetime.fromisoformat(m[a])).total_seconds(),3)
            result.update(job_seconds=elapsed("started","finished"), setup_seconds=elapsed("setup","ready"))
            results[name] = result
    controls = results["controls"]["rows"]
    for h in ("later_call","later_iteration"):
        require(controls[h]["verdicts"]["new"]=="failed property" and
                controls[h]["decision"]=="rerun:reachable",h)
    require(controls["restricted"]["decision"]=="review:excluded","restricted")
    return results


if __name__=="__main__":
    result = score()
    if sys.argv[1:]==["--print"]:
        print(json.dumps(result,indent=2))
    else:
        require(len(sys.argv)==1 and result==json.loads((DATA/"results.json").read_text()),"drift")
        print("P29.6 evidence agrees")
