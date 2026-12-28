"""Read-only pinned source audit of the proposed Kani #5344 toolchain upgrade.

Only source edit inventory is measured. No repair time, causal savings, or
successful compiler build can be inferred from this analysis.
"""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "model-checking/kani"
PR = 5344
BASE = "9bf41c80c4f6aa222b437f0bcf80d15c632b2867"
HEAD = "e5998cb6b4294dc57ae6c0f9fa95474832b7c632"
PATH = "kani-compiler/src/kani_middle/codegen_units.rs"
OLD = "6ba5c807d586e853891ffd2e1df2332e702c8085"
NEW = "fab0d810784566d9d11f235d2d2aedab290d444c"
ANCHOR = "fn body_has_generic_const_block<'tcx>("

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def request(endpoint):
    return json.loads(subprocess.check_output(
        ["gh", "api", "--method", "GET", endpoint], timeout=45))

def object_hash(contents):
    return hashlib.sha1(f"blob {len(contents)}\0".encode()+contents).hexdigest()

def fetch_blob(sha):
    obj = request(f"repos/{REPO}/git/blobs/{sha}")
    check(obj["encoding"]=="base64", "unexpected blob encoding")
    raw = base64.b64decode(obj["content"])
    check(obj["sha"]==sha and object_hash(raw)==sha, "wrong blob identity")
    return raw.decode("utf-8")

def function_slice(text):
    check(text.count(ANCHOR)==1, "missing or ambiguous function")
    start=text.index(ANCHOR)
    opening=text.find("{",start)
    check(start<opening<start+300,"unexpected signature")
    depth=0
    for end in range(opening,len(text)):
        if text[end]=="{":
            depth+=1
        elif text[end]=="}":
            depth-=1
            if depth==0:
                return text[start:end+1]
        check(depth>=0,"invalid brace sequence")
    raise ValueError("unclosed function")

def patch_changes(patch):
    old=[x[1:] for x in patch.splitlines() if x.startswith("-") and not x.startswith("---")]
    new=[x[1:] for x in patch.splitlines() if x.startswith("+") and not x.startswith("+++")]
    return old,new

def validate(pr,files,commits,old,new):
    check(pr["number"]==PR and pr["base"]["sha"]==BASE and pr["head"]["sha"]==HEAD,
          "upstream proposal drift; use a new snapshot")
    check(pr["changed_files"]==len(files)==32,"changed file inventory mismatch")
    check(pr["commits"]==len(commits)==25,"commit inventory mismatch")
    check(len(set(f["filename"] for f in files))==32,"duplicate paths")
    check(object_hash(old.encode())==OLD and object_hash(new.encode())==NEW,
          "unexpected source revisions")
    target=next((x for x in files if x["filename"]==PATH),None)
    check(target is not None and target.get("patch","").startswith("@@ "),"target patch missing")
    removed,added=patch_changes(target["patch"])
    check(len(removed)==len(added)==4,"changed target-line count drift")
    f1,f2=function_slice(old),function_slice(new)
    check(f1==f2,"classifier function changed")
    check("body.required_consts().iter()" in f1,"missing extraction in classifier")
    check("NonTypeSystemInline" in f1,"missing inline-kind classification")
    check(not any("required_consts" in x for x in removed+added),
          "direct extraction changed")
    check(any("OutputType" in x for x in removed+added) and
          any(".kind()" in x for x in removed+added),"expected non-extraction repairs absent")
    check(commits[0]["sha"]=="5937f2a2965acd0ccda363ac6f4bd8f880879c50" and
          commits[-1]["sha"]==HEAD,"commit sequence drift")
    return {
        "scope":"observed *proposed* upgrade source, not a landed repair, counterfactual, build or labor study",
        "pr":PR,"state_at_audit":pr["state"],"base":BASE,"head":HEAD,
        "commits":len(commits),"changed_files":len(files),
        "target_base_blob":OLD,"target_head_blob":NEW,
        "classifier_sha256":hashlib.sha256(f1.encode()).hexdigest(),
        "classifier_identical":True,"internal_extraction_present":True,
        "target_removed":removed,"target_added":added,
        "changed_direct_extraction_lines":0,"avoided_repair_established":False,
        "other_dependencies_remain":True,
        "limitations":["PR unmerged at freeze","source-only; no fresh Kani build",
                       "no independent human maintenance counterfactual",
                       "other files and internals affected; no upgrade labor inference"]
    }

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    pr=request(f"repos/{REPO}/pulls/{PR}")
    files=request(f"repos/{REPO}/pulls/{PR}/files?per_page=100")
    commits=request(f"repos/{REPO}/pulls/{PR}/commits?per_page=100")
    before=fetch_blob(OLD)
    after=fetch_blob(NEW)
    report=validate(pr,files,commits,before,after)
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    (out/"paths.json").write_text(json.dumps([
        {"path":f["filename"],"changes":f["changes"],"status":f["status"],
         "patch":f.get("patch")} for f in files],indent=2)+"\n")
    (out/"commits.json").write_text(json.dumps([
        {"sha":x["sha"],"date":x["commit"]["committer"]["date"],
         "title":x["commit"]["message"].splitlines()[0]} for x in commits],indent=2)+"\n")
    (out/"classifier-before.rs").write_text(function_slice(before)+"\n")
    (out/"classifier-after.rs").write_text(function_slice(after)+"\n")
    print("UPGRADE_AUDIT_RESULT",json.dumps(report,sort_keys=True),sep="\t")

if __name__=="__main__":
    check(len(sys.argv)==2,"output dir required")
    main(Path(sys.argv[1]))
