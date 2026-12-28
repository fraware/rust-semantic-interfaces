"""Offline adjudication of P27. No execution of upstream programs or extraction to disk."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

BASE = Path(__file__).resolve().parents[2]/"evidence"
DB = "2bb4dc4564ff7aed7393ca7dbb4c3333513aca85"
H = "kani_harness_to_duration_since_j1900"
CODEC = "decode_is_total_and_reencode_reproduces_the_input"


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


class Run:
    def __init__(self, name, phase="p27"):
        self.name = name
        folder = BASE/phase
        ref = json.loads((folder/"manifest.json").read_text())[name]
        path = folder/(name+".zip")
        check(hashlib.sha256(path.read_bytes()).hexdigest()==ref["sha256"],name)
        with zipfile.ZipFile(path) as archive:
            self.data = {f:archive.read(f) for f in archive.namelist()}
            check(len(self.data)==len(archive.namelist()),"duplicate name")
        commands = json.loads(self.data["commands.json"])
        self.commands = {c["label"]:c for c in commands}
        check(len(self.commands)==len(commands),"duplicate command")
        check(b"8925ea358a0f265ca61026aadc7ecc506c545cbe" in self.data["compiler.txt"],"compiler")

    def out(self,tag):
        return self.data[tag+".out"].decode()

    def rc(self,tag):
        return self.commands[tag]["rc"]

    def head(self,tag,sha):
        check(tag+"-head.out" in self.data and self.out(tag+"-head").strip()==sha and self.rc(tag+"-head")==0,"revision "+self.name)

    def verify(self, tag, name, failure=None):
        log = self.out(tag)
        roots = re.findall(r"^Checking harness (.+?)\.\.\.$",log,re.M)
        check(len(roots)==1 and roots[0].split("::")[-1]==name,(tag,roots))
        check("Kani Rust Verifier 0.68.0" in log and "CBMC 6.11.0" in log,"verifier")
        expected = "FAILED" if failure else "SUCCESSFUL"
        check(self.rc(tag)==int(bool(failure)) and
              re.findall(r"^VERIFICATION:- (\w+)$",log,re.M)==[expected], (self.name,tag))
        if failure:
            check(log.count("- Status: FAILURE")==1 and 'Failed Checks: "'+failure+'"' in log,"wrong failure")
        else:
            check("Complete - 1 successfully verified harnesses, 0 failures, 1 total." in log
                  and "- Status: SUCCESS" in log and "- Status: FAILURE" not in log,"incomplete")
        return covers(log)

    def native(self, tag):
        log = self.out(tag)
        counts, = re.findall(r"^P27 counts (\d+) (\d+)$",log,re.M)
        accepted,violations = map(int,counts)
        check(accepted>0 and self.rc(tag)==(101 if violations else 0),tag)
        check(("test result: FAILED" if violations else "test result: ok.") in log,tag)
        if violations:
            line, = re.findall(r"^P27 mismatch (.+) consumed 19 output (.+)$",log,re.M)
            check(json.loads(line[0])==[1,2]+[0]*12+[1,0,0,0,0] and
                  json.loads(line[1])==[1,2]+[0]*16,"unexpected witness")
        return dict(accepted=accepted,mismatches=violations)


def covers(log):
    pairs = re.findall(r'\.cover\.\d+\n\s*- Status: (\w+)\n\s*- Description: "([^"\n]+)"',log)
    result = {k:s for s,k in pairs if k.startswith(("P27 ","domain "))}
    check(len(result)==sum(k.startswith(("P27 ","domain ")) for _,k in pairs),"duplicate witness")
    return result


def compare(r, era):
    prior = Run("domain-"+era,"p26")
    sha = {"old":"b81aa83f6d6d9870fc1e25087bb7598859fd218f","new":"f4f9e4a7ae0e4930fc345142be90dff0001c46af"}[era]
    for trial in (r,prior):
        trial.head(era,sha)
    check(r.data["Cargo.lock"]==prior.data["Cargo.lock"] and
          r.commands["delta"]["argv"]==r.commands["full"]["argv"]==prior.commands["domain"]["argv"],"inputs")
    plan = json.loads(r.data["plan.json"])
    cached = {"TimeScale::"+k.removeprefix("domain "):v for k,v in prior.verify("domain",H).items()}
    check(cached==plan["prior"],"cache")
    delta,full = [{k.removeprefix("P27 "):v for k,v in r.verify(tag,H).items()} for tag in ("delta","full")]
    check(len(delta)==4 and len(cached)==5 and not cached.keys()&delta.keys() and
          set(plan["pending"])==delta.keys() and full==cached|delta and full.keys()==plan["arms"].keys(),"reuse")
    check({k:v for k,v in plan["arms"].items() if v}==
          {"TimeScale::ET":["stub_delta_et_tai"],"TimeScale::TDB":["stub_inner_g"],"TimeScale::UTC":["stub_leap_seconds"]},"mapping")
    check(all(state==("SATISFIED" if era=="old" or k=="TimeScale::TAI" else "UNSATISFIABLE")
              for k,state in full.items()),"domain")
    return dict(plan=plan,states=full)


def report():
    runs = {k:Run(k) for k in json.loads((BASE/"p27/manifest.json").read_text())}
    result = {"seconds":{k:{t:round(e["seconds"],4) for t,e in r.commands.items()} for k,r in runs.items()}}
    for era in ("old","new"):
        result[era] = compare(runs["partitions-"+era],era)
        check(result[era]==compare(runs["reverse-"+era],era),"order")
    for mode,sha,counts,n in [
        ("prior","aabfa6e9db3c0d17592410768914e81dcda082d9",(46005,0),49),
        ("introduced","bd080033e258f935628d4380bb5803de00533ab2",(46025,10),60),
        ("candidate",DB,(46025,10),110)]:
        r = runs["trace-"+mode]
        r.head(mode,sha)
        result[mode] = r.native("native")
        check(tuple(result[mode].values())==counts and r.rc("suite")==0 and
              f"test result: ok. {n} passed; 0 failed" in r.out("suite"),mode)
    r.verify("family","p27_family","P27 family mismatch")
    check(r.verify("recheck","p27_family").get("P27 rejected")=="SATISFIED","reject")
    r.verify("valid",CODEC)
    result["strict"] = r.native("repaired")
    check(result["strict"]==dict(accepted=46015,mismatches=0),"strict")
    db = runs["replay-db-new"]
    db.head("new",DB)
    db.verify("original",CODEC)
    check(list(db.verify("observed",CODEC).values())==["SATISFIED"]*3,"assertions")
    db.verify("counterexample","p27_replay","P27 accepted prefix mismatch")
    result["expanded"] = db.native("native")
    check(db.rc("suite")==0 and "110 passed; 0 failed" in db.out("suite"),"library")
    meter = runs["replay-meter-new"]
    meter.head("new","3d5299e4dc27624ee61ffd5989c137f744410b00")
    meter.verify("original","verify_meter_roll")
    result["meter"] = meter.verify("observed","verify_meter_roll")
    check(list(result["meter"].values())==["SATISFIED"]*5 and meter.rc("suite")==0,"meter")
    for label in ("meter-old","retry-meter-old"):
        trial = runs[label]
        trial.head("old","cbd7417869519735bff2da4e22192ac6e188d34e")
        for stage in ("original","observed"):
            check(trial.rc(stage)!=0 and "Out of memory" in trial.out(stage),"solver limit")
        tag = "native" if label=="meter-old" else "roll-native"
        check(trial.rc(tag)==0 and b"P27 period reset" in trial.data[tag+".err"] and
              "1 passed" in trial.out(tag) and "5 passed" in trial.out("suite"),"native rollover")
    result["old_meter_contract"] = "unresolved: solver memory"
    module = runs["meter-new"]
    module.verify("original","verify_meter_roll")
    check(module.verify("observed","verify_meter_roll")==result["meter"],"scope mismatch")
    result["total_verification_seconds"] = {
        tag:round(sum(r.commands[tag]["seconds"] for r in runs.values() if tag in r.commands),4)
        for tag in ("delta","full")}
    old = runs["retry-db-old"]
    old.head("old","ad0601b4e4bf09fe65756beaf8140641641ab732")
    check(old.rc("original")==old.rc("observed")==124,"unresolved parent")
    old.verify("counterexample","p27_replay","P27 accepted prefix mismatch")
    check(old.native("native")==result["expanded"] and "110 passed" in old.out("suite"),"reproduction")
    result["old_codec_proof"] = "unresolved: timeout"
    projection = runs["projection-old"]
    projection.head("old","cbd7417869519735bff2da4e22192ac6e188d34e")
    check(projection.data["module.sha256"]==runs["meter-old"].data["module.sha256"],"source")
    result["old_meter_projection"] = projection.verify("observed","verify_meter_spent")
    check(result["old_meter_projection"]["P27 roll then 2654"]=="UNREACHABLE" and
          result["meter"]["P27 roll then 2654"]=="SATISFIED","roll")
    matrix = runs["matrix-codec"]
    check(matrix.out("origin-head").strip()==DB and matrix.rc("matrix")==0 and
          "P27 pairs 655360" in matrix.out("matrix") and "1 passed" in matrix.out("matrix"),"native pairs")
    check(matrix.rc("before")==matrix.rc("strict")==124,"combined symbolic limits")
    result["workspace_tests"] = sum(map(int,re.findall(r"test result: ok. (\d+) passed",matrix.out("suite"))))
    check(matrix.rc("suite")==0 and result["workspace_tests"]==119,"workspace")
    patch = Path(__file__).with_name("strict-delete.patch").read_text()
    check(patch.startswith("diff --git a/kernel/src/model.rs ") and
          patch==runs["trace-candidate"].out("proposal").split("diff --git a/kernel/src/verify.rs")[0],"candidate drift")
    split = runs["split-codec"]
    split.head("origin", DB)
    for mode in ("original","strict"):
        split.verify(mode+"-put","p27_put")
    split.verify("original-delete","p27_delete","P27 noncanonical deletion accepted")
    check(split.verify("strict-delete","p27_delete").get("P27 checked rejection")=="SATISFIED","negative branch")
    result["layout_20"] = {"original":{"put":"verified","delete":"counterexample"},
                           "strict":{"put":"verified","delete":"verified"},
                           "native_pairs":655360,"combined":"timeout"}
    return result


if __name__=="__main__":
    text = json.dumps(report(),indent=2,sort_keys=True)+"\n"
    if sys.argv[1:]==["--print"]:
        print(text,end="")
    else:
        check(text==(BASE/"p27/results.json").read_text(),"report drift")
        print("P27 evidence agrees")
