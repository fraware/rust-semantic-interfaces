"""Recheck original artifacts and rebuild the P25 evidence graph without running Rust."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import zipfile

from graph import HERE, commands, graph, require, verdict

DATA = HERE.parents[1]/"evidence/p25"
PINS = {
    "0.58.0":("2025-01-07","243d2ca4db6f96d2d18aaf3a2381251d38eb6b0b"),
    "0.62.0":("2025-04-24","df35ff6c354f1f1fbf430b84e7dea37dfe997f34"),
    "0.65.0":("2025-08-06","ec7c02612527d185c379900b613311bc1dcbf7dc"),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stable(root):
    folder = root/"stable-cargo"
    baseline = folder/"base"
    result = {}
    files = ("src/lib.rs","adapter/src/lib.rs","adapter/leaf/src/lib.rs")
    for key in ("base","body","constant","dependency","config","neutral"):
        path = folder/key
        events = commands(folder,key)
        for k,r in events.items():
            require(r["flags"]==("--cfg=alternate" if key=="config" else ""),key)
            if k!="deployed":
                require(r["rc"]==0,(key,k))
        require("1 passed; 0 failed" in (path/"test.out").read_text(),key)
        require(digest(path/"Cargo.lock")==digest(baseline/"Cargo.lock"),key)
        require(" = adapter::read()" in (path/"subject.mir").read_text(),key)
        require(" = base()" in (path/"adapter.mir").read_text(),key)
        changed = [f for f in files if digest(path/f)!=digest(baseline/f)]
        mir = [f for f in ("subject","adapter","leaf") if
               digest(path/(f+".mir"))!=digest(baseline/(f+".mir"))]
        expected = {"body":["adapter"],"constant":["adapter"],"config":["adapter"],
                    "dependency":["leaf"],"neutral":["leaf"]}.get(key,[])
        require(mir==expected,key)
        require(changed==([] if key=="config" else [files[1 if m=="adapter" else 2] for m in mir]),key)
        actual = int((path/"native.out").read_text())
        modeled = verdict(path,events,"modeled")
        deployed = verdict(path,events,"deployed",reason="production drift")
        require(modeled=="SUCCESSFUL" and (deployed=="SUCCESSFUL")== (actual==7),key)
        require(actual == (7 if key in ("base","neutral") else 8),key)
        result[key] = dict(changed_source=changed,changed_mir=mir,output=actual,modeled=modeled,
                           deployed=deployed,flags=events["native"]["flags"],
                           seconds={k:round(r["seconds"],6) for k,r in events.items()})
    return dict(variants=result, edges=[
        ["modeled","checks","subject::decide","src/lib.rs"],
        ["modeled","replaces adapter::read","model = 7","src/lib.rs"],
        ["deployed","checks","subject::decide","src/lib.rs"],
        ["subject::decide","calls","adapter::read","subject.mir"],
        ["adapter::read","calls","leaf::base","adapter.mir"],
        ["adapter::read","reads","Policy::EXTRA","adapter/src/lib.rs"],
        ["adapter::read","uses","cfg(alternate)","adapter/src/lib.rs"]])


def diagnostics(path):
    for line in path.read_text().splitlines():
        obj = json.loads(line)
        if obj["reason"]=="compiler-message":
            yield obj["message"]


def history(root):
    summary = {}
    for folder, parent, repair in (
        ("history-snow","6c2031b7a2e0fe9b007e80ad1163850a1a5edc45","1b483eeb5ce93ff7fcc45f89460b9f664603adec"),
        ("history-redis","1eacd8a8b2229bd7cebb65476f6d254bcd69fa5b","219296f65bcc02fc650bd3346c2ea70614fc6b39"),
        ("legacy-redis","1eacd8a8b2229bd7cebb65476f6d254bcd69fa5b","219296f65bcc02fc650bd3346c2ea70614fc6b39")):
        path = root/folder
        rows = commands(path)
        cases = {}
        for stage,sha in (("parent",parent),("repair",repair)):
            require((path/(stage+"-head.out")).read_text().strip()==sha,stage)
            for edition in ("2021","2024"):
                key = stage+"-"+edition
                fails = stage=="parent" and (folder=="history-redis" or
                                            (folder=="legacy-redis" and edition=="2024"))
                for label in ("-mir","-test"):
                    require(rows[key+label]["rc"]==(101 if fails else 0),key)
                messages = list(diagnostics(path/(key+"-mir.out")))
                codes = [(m.get("code") or {}).get("code") for m in messages]
                if fails:
                    require(any("!: FromRedisValue" in m["message"] and
                                m["code"]["code"]=="E0277" for m in messages),key)
                else:
                    n = 1 if folder=="history-snow" else 0
                    require(f"{n} passed; 0 failed" in (path/(key+"-test.out")).read_text(),key)
                if folder=="history-snow":
                    require(("tail_expr_drop_order" in codes)==(edition=="2021"),key)
                if folder=="legacy-redis" and edition=="2021":
                    require(("dependency_on_unit_never_type_fallback" in codes)==(stage=="parent"),key)
                cases[key] = dict(build="failed" if fails else "passed",codes=sorted(set(filter(None,codes))))
        if folder=="legacy-redis":
            require(rows["newer"]["rc"]==101 and any("!: FromRedisValue" in m["message"]
                     for m in diagnostics(path/"newer.out")),folder)
            errors = [m["spans"][0] for m in diagnostics(path/"newer.out")
                      if "!: FromRedisValue" in m["message"]]
            require(sorted(s["line_start"] for s in errors if
                           s["file_name"].endswith("redis-0.23.3/src/script.rs"))==[150,176],folder)
            cases["same_lock_newer_check"] = "dependency redis-0.23.3 E0277"
        summary[folder] = dict(parent=parent,repair=repair,lock=digest(path/"Cargo.lock"),cases=cases)
    return summary


def matched(root):
    path = root/"matched-redis"
    events = commands(path)
    require('name = "redis"\nversion = "0.23.5"' in (path/"Cargo.lock").read_text(),"redis version")
    result = dict(lock=digest(path/"Cargo.lock"))
    for pin,compiler in (("nightly-2025-08-06",PINS["0.65.0"][1]),
                         ("nightly-2026-11-23","137d1d49458b73b7b85d2c1599d8730886d65e47")):
        require(compiler in (path/(pin+"-version.out")).read_text(),pin)
        for stage,sha in (("parent","1eacd8a8b2229bd7cebb65476f6d254bcd69fa5b"),
                          ("repair","219296f65bcc02fc650bd3346c2ea70614fc6b39")):
            key = pin+"-"+stage
            require((path/(key+"-head.out")).read_text().strip()==sha,key)
            failed = pin=="nightly-2026-11-23" and stage=="parent"
            require(events[key]["rc"]==(101 if failed else 0),key)
            messages = list(diagnostics(path/(key+".out")))
            lines = sorted(m["spans"][0]["line_start"] for m in messages if
                           "!: FromRedisValue" in m["message"] and m["code"]["code"]=="E0277"
                           and m["spans"][0]["file_name"]=="payjoin-directory/src/db.rs")
            require(lines==([41,42,78] if failed else []),key)
            warned = any((m["code"] or {}).get("code")=="dependency_on_unit_never_type_fallback"
                         for m in messages)
            require(warned==(stage=="parent" and not failed),key)
            result[key] = dict(failed=failed,lines=lines,warned=warned)
    return result


def ablation(summary):
    """Report within-family paired detection counts against executable observations."""
    def score(pairs):
        counts = {}
        for actual,alerts in pairs:
            for field,flag in alerts.items():
                values = counts.setdefault(field,dict(hit=0,miss=0,false_alarm=0,quiet=0))
                kind = ("hit" if flag else "miss") if actual else ("false_alarm" if flag else "quiet")
                values[kind] += 1
        return counts

    crossed = []
    versions = list(summary["versions"].values())
    for before,after in zip(versions,versions[1:]):
        for key in ("weak","weak_error"):
            x,y = (r["observations"][key] for r in (before,after))
            a,b = (r["contracts"]["coverage"][key] for r in (before,after))
            crossed.append((x["discrepancies"]!=y["discrepancies"],dict(
                broad=x["verdict"]!=y["verdict"], target=x["target"]!=y["target"],
                required_cover=a["accept"]!=b["accept"], sensitivity=x["model_reached"]!=y["model_reached"],
                strict=x["strict"]!=y["strict"])))
    stable = summary["stable"]["variants"]
    base = stable["base"]
    changes = [(v["output"]!=base["output"],dict(
        modeled=v["modeled"]!=base["modeled"], caller_mir="subject" in v["changed_mir"],
        immediate_mir="adapter" in v["changed_mir"], all_mir=bool(v["changed_mir"]),
        all_source=bool(v["changed_source"]), flags=v["flags"]!=base["flags"],
        deployed=v["deployed"]!=base["deployed"])) for k,v in stable.items() if k!="base"]
    return dict(consecutive=score(crossed),stable=score(changes))


def contract(path, baseline):
    from check import assess
    source = (path/"normal/case.rs").read_text()
    require(source.startswith((HERE/"case.rs").read_text()),"contract source")
    require((path/"restricted/case.rs").read_text()==source.replace("requires(d == 0)",
            "requires(d == 0 && n != 0)"),"unexpected intervention")
    result = {}
    reason = "d == 0 && n != 0"
    for key in ("normal","restricted"):
        events = commands(path,key)
        outcomes = {k:verdict(path/key,events,k,reason=reason)
                    for k in ("broad_contract","qualified_contract","contract")}
        require(outcomes["contract"]=="SUCCESSFUL","callee")
        for h in ("broad_contract","qualified_contract"):
            fail = key=="restricted" and (h=="qualified_contract" or
                                         baseline["observations"]["weak"]["model_reached"])
            require((outcomes[h]=="FAILED")==fail,h)
        result[key] = outcomes
    result["coverage"] = {}
    events = commands(path,"coverage")
    for h,label in (("weak","P25 divisor reached"), ("weak_error","P25 error reached")):
        log = "\n".join((path/"coverage"/(h+"."+e)).read_text() for e in ("out","err"))
        item = assess(log,events[h]["rc"],h,[label])
        reached = baseline["observations"][h]["model_reached"]
        require(item["proof"]=="SUCCESSFUL" and item["covers"][label]==
                ("SATISFIED" if reached else "MISSING"),label)
        result["coverage"][h] = item
        baseline["edges"].append([h,"cover "+item["covers"][label],label,"coverage/"+h+".out"])
    result["seconds"] = {k:round(sum(r["seconds"] for r in commands(path,k).values()),6)
                         for k in ("normal","restricted","coverage")}
    return result


def audit(root):
    manifest = json.loads((DATA/"manifest.json").read_text())
    require(len(manifest)==15 and set(manifest)=={p.stem for p in DATA.glob("*.zip")},"inventory")
    for name,row in manifest.items():
        archive = DATA/(name+".zip")
        require(digest(archive)==row["sha256"],name)
        with zipfile.ZipFile(archive) as z:
            z.extractall(root/name)
    summary = {"versions":{}, "factor":{}, "stable":stable(root), "history":history(root),"matched":matched(root)}
    totals = {}
    for i,(release,(pin,sha)) in enumerate(PINS.items()):
        path = root/("proofs-"+release)
        require(sha in (path/"compiler.out").read_text() and
                "nightly-"+pin in (path/"setup.log").read_text(),release)
        item = graph(path)
        require([v["model_reached"] for v in item["observations"].values()]==[i==0,i<2],release)
        item["contracts"] = contract(root/("contract-"+release),item)
        summary["versions"][release] = item
        for group,labels in {"baseline":["weak","weak_error"],"reach":["reach","reach_error"],
                            "strict":["strict","strict_error"],"native":["native","table"]}.items():
            totals[group] = totals.get(group,0)+sum(item["seconds"][k] for k in labels)
        totals["with_cover"] = totals.get("with_cover",0)+item["contracts"]["seconds"]["coverage"]
    factor = root/"factor-features"
    require(PINS["0.58.0"][1] in (factor/"compiler.out").read_text(),"factor compiler")
    for key in ("none","div","err","both"):
        item = graph(factor/key,key)
        expected = [key in ("none","err"),key in ("none","div")]
        flags = ["-Zcrate-attr=feature("+n+")" for n,local in
                 zip(("unsigned_is_multiple_of","result_flattening"),expected) if not local]
        require(all(r["flags"]==flags for r in commands(factor,key).values()),key)
        require([v["model_reached"] for v in item["observations"].values()]==expected,key)
        summary["factor"][key] = item
    summary["seconds"] = {k:round(v,6) for k,v in totals.items()}
    for release,harness in (("0.58.0","weak"),("0.65.0","fixed_reach")):
        path = root/("initial-proofs-"+release)
        require("Failed to find contract closure" in (path/(harness+".err")).read_text(),release)
    require("multiple input filenames" in (root/"initial-stable-cargo/base/modeled.err").read_text(),
            "initial flags failure")
    summary["ablation"] = ablation(summary)
    return summary


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        report = audit(Path(tmp))
    rendered = json.dumps(report,indent=2,sort_keys=True)+"\n"
    if sys.argv[1:]==["--write"]:
        (DATA/"results.json").write_text(rendered)
    else:
        require(json.loads(rendered)==json.loads((DATA/"results.json").read_text()),"results drift")
    print("Validated P25", report["seconds"])
