"""Recompute the P26 report from pinned CI archives without running upstream code."""
from pathlib import Path
import hashlib
from datetime import datetime
import json
import re
import sys
import zipfile

from graph import graph, partition
from evidence import native, decision

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1]/"evidence/p26"
CLOCK = "kani_harness_to_duration_since_j1900"


def require(condition, context):
    if not condition:
        raise ValueError(context)


class Run:
    def __init__(self, path, digest):
        require(hashlib.sha256(path.read_bytes()).hexdigest()==digest, path)
        with zipfile.ZipFile(path) as z:
            self.files = {f:z.read(f) for f in z.namelist()}
            require(len(self.files)==len(z.namelist()), "duplicate archive entry")
        events = self.json("commands.json")
        self.commands = {e["label"]:e for e in events}
        require(len(self.commands)==len(events), "duplicate command")
        require("8925ea358a0f265ca61026aadc7ecc506c545cbe" in self.read("compiler.txt"), path)

    def read(self, file):
        return self.files[file].decode()

    def json(self, file):
        return json.loads(self.files[file])

    def log(self, tag):
        return self.read(tag+".out")

    def rc(self, tag):
        return self.commands[tag]["rc"]

    def proof(self, tag, name, spec, meta=None):
        metadata = [self.json(f) for f in self.files if re.fullmatch((meta or tag)+r"-\d+\.json", f)]
        return graph(self.log(tag), self.rc(tag), name, metadata, spec)


def score(run, case):
    """Use the actual upstream addition and raw post-change witness as scoring keys."""
    label = case["label"]
    require(run.log("after-head").strip()==case["commit"], "revision")
    require(any(l.startswith("+") and '"'+label+'"' in l for l in run.log("diff").splitlines()), "addition")
    require(label not in run.log("before"), "pre-existing witness")
    require(re.search(r'\.cover\.\d+\n\s*- Status: SATISFIED\n\s*- Description: "'+re.escape(label)+'"',
                      run.log("after")), "post witness")
    data = run.json("decisions.json")
    for tag,expected in (("before","require evidence"),("after","accept")):
        log = run.log(tag)
        require(run.rc(tag)==0 and log.count("VERIFICATION:- SUCCESSFUL")==1, tag)
        for reader in (native,decision):
            stored = data[tag][reader.__name__][0]
            require(stored==reader(log,0,case["harness"],label), "reader drift")
            data[tag][reader.__name__].append(stored==expected)
    return data


def report():
    runs = {k:Run(DATA/(k+".zip"),v["sha256"]) for k,v in json.loads((DATA/"manifest.json").read_text()).items()}
    output = {"elapsed_seconds":{k:{tag:round(e["seconds"],4) for tag,e in r.commands.items()}
                                for k,r in runs.items()}}
    cases = json.loads((HERE/"cases.json").read_text())
    output["paired"] = {k:score(runs["paired-"+k],v) for k,v in cases.items()}
    timing = json.loads((DATA/"paired-timing.json").read_text())
    output["setup_to_last_verification_seconds"] = {}
    for case,lines in timing.items():
        stamps = [datetime.fromisoformat(l.split()[0].replace("Z","+00:00")) for l in lines]
        output["setup_to_last_verification_seconds"][case] = [
            round((stamps[i]-stamps[0]).total_seconds(),4) for i in (1,4)]
    for key,tag,errors in [("pilot-fluids","after-",7),("initial-real-followup","",2)]:
        r = runs[key]
        require(r.rc(tag+"default")==0 and "No proof harnesses" in r.log(tag+"default"),key)
        require(r.rc(tag+"enabled")!=0 and r.log(tag+"enabled").count("error[E")==errors,key)
        output[key] = {"default_proofs":0,"enabled_errors":errors}
    r = runs["real-browser"]
    require(r.log("pinned-head").strip()=="0eb00fc17f0dae739b77432d873828c2ce74da6f","browser revision")
    inventory = r.json("inventory.json")
    require(r.rc("suite")==0 and re.findall(r"test result: ok. (\d+) passed",r.log("suite"))==["28","491"],"suite")
    for i,direction in enumerate(("back","forward")):
        prefix = str(i)+"-"
        name = "populated_"+direction+"_keeps_cursor_in_range"
        obs = {tag:r.proof(prefix+tag,name,inventory[name],prefix+"original")
               for tag in ("original","all","zero","one")}
        require(all(o["status"]=="verified" for o in obs.values()),name)
        obs["partition"] = {m:partition(obs["all"],obs["zero"],obs["one"],m) for _,m in inventory[name]["stubs"]}
        require(obs["partition"].get("stub_same_document")=="partial" and
                list(obs["partition"].values()).count("witness in each")==4, direction)
        output[direction] = obs
    require(r.rc("production")==0 and "P26 literal matches" in r.log("production"),"literal")
    extras = {}
    for line in r.log("production").splitlines():
        if line.startswith('P26 "'):
            _,url,values = line.split(" ",2)
            a,b = values.split(") Ok(")
            extras[url.strip('"')] = a[3:]!=b[:-1]
    require(len(extras)==4 and all(extras.values()),"outside domain")
    output["out_of_scope_debug_differences"] = extras
    for era in ("old","new"):
        r = runs["sibling-tai-"+era]
        revision = {"old":"b81aa83f6d6d9870fc1e25087bb7598859fd218f",
                    "new":"f4f9e4a7ae0e4930fc345142be90dff0001c46af"}[era]
        for stage in ("sibling-tai","sibling-intervention","scope","domain","intervention","tai","initial-tai"):
            require(runs[stage+"-"+era].log(era+"-head").strip()==revision,"timeline")
        spec = r.json("spec.json")
        h = {tag:r.proof(tag,CLOCK,spec if tag!="removed" else {"stubs":[]})
             for tag in ("observed","removed")}
        h["contract"] = r.proof("contract","kani_harness_Epoch_from_duration",{"stubs":[]})
        h["first_original"] = runs["initial-tai-"+era].proof("original",CLOCK,spec)
        t = runs["sibling-intervention-"+era]
        h["trap"] = t.proof("trap",CLOCK,spec)
        require(t.rc("production")==0 and "test epoch::p26::ranges ... ok" in t.log("production"),"ranges")
        require(t.log("patch").count('+ kani::assert(false, "P26 stub_')==3,"trap count")
        for tag in ("observed","trap","first_original","contract"):
            require(h[tag]["status"]=="verified",(era,tag,h[tag]))
        for tag in ("observed","trap"):
            require(h[tag]["covers"].get("P26 complete")==["SATISFIED"],tag)
        require(h["contract"]["kind"]["ProofForContract"]["target_fn"]=="crate::epoch::Epoch::from_duration","contract")
        require(r.files["Cargo.lock"]==runs["sibling-tai-new"].files["Cargo.lock"]==t.files["Cargo.lock"],"lock")
        require(r.log("original-patch")==r.log("removed-patch"),"mislabelled repeat")
        h["repeat_removal_rc"] = r.rc("original")
        for stage in ("domain","scope"):
            trial = runs[stage+"-"+era]
            require(trial.files["Cargo.lock"]==r.files["Cargo.lock"],stage)
            h[stage] = trial.proof(stage,CLOCK,spec)
            require(h[stage]["status"]=="verified",stage)
        require(h["domain"]["covers"]=={"domain "+scale:["SATISFIED" if era=="old" or scale=="TAI"
                else "UNSATISFIED"] for scale in ("TAI","UTC","TT","ET","TDB")},era)
        for edge in h["scope"]["edges"]:
            require(edge["probe"]=="local "+edge["replacement"],"scope")
            require(edge["reach"]==("SATISFIED" if era=="old" else "UNREACHABLE"),"reach")
        intervention = runs["intervention-"+era]
        body = intervention.log("trap")
        failures = re.findall(r'\.assertion\.\d+\n\s*- Status: (\w+)\n\s*- Description: "P26 (stub_\w+) at \d+"',body)
        failed = era=="old"
        require(intervention.rc("trap")==int(failed) and
                ("VERIFICATION:- FAILED" if failed else "VERIFICATION:- SUCCESSFUL") in body, "trap verdict")
        require(len(failures)==3 and {m for _,m in spec["stubs"]}=={m for _,m in failures} and
                all(state==("FAILURE" if failed else "UNREACHABLE") for state,_ in failures), "intervention")
        require(body.count("- Status: FAILURE")==3*int(failed),"unrelated failure")
        require(intervention.rc("production")==0 and "test epoch::p26::ranges ... ok" in intervention.log("production"),"native")
        h["all_candidate_assertions"] = {m:state for state,m in failures}
        h["sibling_only"] = {k:h.pop(k) for k in ("observed","trap","repeat_removal_rc","removed")}
        rerun = runs["tai-"+era]
        require(rerun.log("original-patch")=="" and rerun.log("contract-patch")=="","source reset")
        require(intervention.files["Cargo.lock"]==rerun.files["Cargo.lock"]==r.files["Cargo.lock"],"dependency change")
        h["replay"] = {tag:rerun.proof(tag,CLOCK,spec if tag!="removed" else {"stubs":[]})
                       for tag in ("original","observed","removed")}
        require(all(h["replay"][k]["status"]=="verified" for k in ("original","observed")),"final replay")
        require(rerun.rc("removed")== (124 if era=="old" else 0),"removal outcome")
        if era=="new":
            require(h["replay"]["removed"]["status"]=="verified","redundancy")
        if h["replay"]["observed"]["status"]=="verified":
            require([e["reach"] for e in h["replay"]["observed"]["edges"]]==
                    [e["reach"] for e in h["scope"]["edges"]],"candidate disagreement")
        output[era] = h
    direct = runs["scope-direct"].proof("scope",CLOCK,spec)
    require(len(direct["edges"])==3 and all(e["reach"]=="SATISFIED" for e in direct["edges"]),"positive")
    output["direct"] = direct
    return output


if __name__=="__main__":
    rendered = json.dumps(report(),indent=2,sort_keys=True)+"\n"
    if sys.argv[1:]==["--print"]:
        print(rendered,end="")
    else:
        require(rendered==(DATA/"results.json").read_text(),"report drift")
        print("P26 archive and derived observations agree")
