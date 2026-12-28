"""Fixture-scoped evidence graph for P25. No inference of general proof validity."""
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from integrations.kani.probe import extract_verdict
from compatkit.modelprobe import instrument


def require(ok, label):
    if not ok:
        raise ValueError(label)


def commands(path, key=None):
    rows = json.loads((path/"commands.json").read_text())
    selected = [r for r in rows if r.get("key")==key]
    result = {r["label"]:r for r in selected}
    require(result and len(result)==len(selected) and all(0<=r["seconds"]<1000 for r in selected),path)
    return result


def verdict(folder, events, label, harness=None, reason=None):
    """Treat an unexpected failure or a missing proof as an evidence error."""
    text = "\n".join((folder/(label+"."+ext)).read_text() for ext in ("out","err"))
    result, failed = extract_verdict(text,events[label]["rc"],harness or label)
    if failed:
        require(reason and re.search(r'^Failed Checks: "?'+re.escape(reason)+r'"?\s*$',text,re.M),label)
    return result


def table(folder):
    lines = (folder/"table.out").read_text().splitlines()
    require(len(lines)==256,"incomplete u8 domain")
    diff = [[],[]]
    for i,line in enumerate(lines):
        n,a,b,c,d = line.split()
        require(n==str(i) and a in ("true","false") and b=="false" and d=="1",line)
        if a!=b:
            diff[0].append(i)
        if c!=d:
            diff[1].append(i)
            require(int(c)==i,line)
    return diff


def target(mir, caller, method):
    """Extract the single diagnostic MIR edge for a known fixture, never a global path ID."""
    body, = re.findall(r"^fn "+caller+r"\(.*?^}",mir,re.M|re.S)
    name, = re.findall(r"^\s*_0 = (.+?::"+method+r")\(",body,re.M)
    return name


def graph(folder, mode=None):
    """Cross-check a modeled proof, sensitivity probe, native target and production property."""
    factor = mode is not None
    events = commands(folder.parent,mode) if factor else commands(folder)
    require(events["native"]["rc"]==events["table"]["rc"]==0,folder)
    mir = (folder/"case.mir").read_text()
    diff = table(folder)
    source = (HERE/"case.rs").read_text()
    ok = "SUCCESSFUL"
    report = {"edges":[],"observations":{}}

    def edge(a,kind,b,evidence):
        report["edges"].append([a,kind,b,evidence])

    for i,(suffix,caller,method,trait,reason) in enumerate((
        ("","dispatch","is_multiple_of","DivisorPolicy","zero divisor forbidden"),
        ("_error","collapse","flatten","ErrorPolicy","error normalization lost"))):
        weak = "weak"+suffix
        strict = "strict"+suffix
        mutation, original, model, marker = instrument(source, weak)
        require(verdict(folder,events,weak)==ok,weak)
        if factor:
            label = "probe_"+weak
            require((folder/(model+".rs")).read_text()==mutation,label)
            sensitivity = verdict(folder,events,label,weak,marker)
        else:
            label = "reach"+suffix
            marker = "entered error model" if i else "entered divisor model"
            sensitivity = verdict(folder,events,label,reason=marker)
            require(verdict(folder,events,"fixed"+suffix)==ok,weak)
            require(verdict(folder,events,"fixed_reach"+suffix,reason=marker)=="FAILED",weak)
            repair = "restore" if i else "repaired"
            require(" as "+trait+">" in target(mir,repair,method),repair)
            edge("fixed"+suffix,"checks",repair,"fixed"+suffix+".out")
            edge(repair,"qualified",trait+"::"+method,"case.mir")
        selected = target(mir,caller,method)
        local = " as "+trait+">" in selected
        require(local or ("Result::<" if i else "impl u8") in selected,selected)
        exact = verdict(folder,events,strict,reason=reason)
        reached = sensitivity=="FAILED"
        require(local==reached and (exact==ok)==(not diff[i]),weak)
        require(diff[i]==([] if local else ([j for j in range(256) if j!=1] if i else [0])),strict)
        edge(weak,"checks",caller,"case.rs")
        edge(weak,"declares replacement",original+" => "+model,"case.rs")
        edge(caller,"native selection",selected,"case.mir")
        if local:
            require(re.search(r"_0 = "+original+r"\(",mir),original)
            edge(selected,"calls",original,"case.mir")
        edge(weak,"probe reached" if reached else "probe not reached",model,label+".out")
        edge(strict,"checks without replacement",caller,strict+".out")
        edge(caller,"deviating inputs",str(len(diff[i]))+"/256","table.out")
        report["observations"][weak] = dict(target=selected, verdict=ok, model_reached=reached,
            strict=exact, discrepancies=len(diff[i]), first=next(iter(diff[i]),None),
            gate="review" if not reached or diff[i] else "no discrepancy observed")
    require(verdict(folder,events,"contract")==ok,"callee")
    caller = verdict(folder,events,"caller_contract",reason="caller lost contract")
    require(caller==report["observations"]["weak"]["strict"],"contract transfer")
    require("_0 = policy(" in mir,"policy")
    edge("contract","verifies","policy","contract.out")
    edge("rule","calls","policy","case.mir")
    edge("caller_contract","assumes verified contract","policy","case.rs")
    edge("caller_contract","checks dispatch",caller,"caller_contract.out")
    report["contract"] = dict(callee=ok,caller=caller)
    report["seconds"] = {k:round(v["seconds"],6) for k,v in events.items()}
    return report


if __name__=="__main__":
    print(json.dumps(graph(Path(sys.argv[1]),*sys.argv[2:]),indent=2))
