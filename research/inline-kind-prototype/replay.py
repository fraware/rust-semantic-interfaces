"""Read-only, digest-pinned replay of the two experimental inline-const CI ZIPs.

No archive member executes. Trusted checkers are imported from this checkout.
This validates recorded outcomes/provenance, not compiler semantics independently.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ARTIFACTS={
    "native":{"id":17299769398,"digest":"e5c485ec54a33a1212caf7fcbb96bbe77fcaf61d85cb09f20660718b133b8d50",
        "pin":"137d1d49458b73b7b85d2c1599d8730886d65e47","visits":1015},
    "december":{"id":17300405422,"digest":"07c11dcf856e6fe011ba32945e77edde6fb37623b22f2e708786ae8224952295",
        "pin":"a27f10be2667d9e20097e243fd5e9c25c6b5c7fe","visits":995},
}
REVISION="6e905e401d30ca1044e2f98aa8d1a31ebe8db5a1"
ROOT=Path(__file__).resolve().parents[1]
COUNTS={"fixture":6,"arrayvec":160,"smallvec":113,"num_traits":226}
POSITIVE={"fixture":4,"arrayvec":54,"smallvec":1,"num_traits":0}
ADDITIONAL={"fixture":0,"arrayvec":21,"smallvec":82,"num_traits":0}

def require(condition,message):
    if not condition: raise ValueError(message)

def unpack(source,destination,meta):
    data=source.read_bytes()
    require(hashlib.sha256(data).hexdigest()==meta["digest"],"original artifact SHA-256 mismatch")
    with zipfile.ZipFile(source) as z:
        require(z.testzip() is None,"corrupt ZIP")
        names=set()
        for item in z.infolist():
            if item.is_dir(): continue
            name=Path(item.filename).name
            require(bool(re.fullmatch(r"[a-zA-Z0-9_.-]+",name)) and name not in names and item.file_size<15_000_000,
                    f"unsafe, duplicated or oversized member: {item.filename}")
            names.add(name)
            (destination/name).write_bytes(z.read(item))
    require((destination/"revision.txt").read_text().strip()==REVISION,"wrong original revision")
    require("commit-hash: "+meta["pin"] in (destination/"compiler.txt").read_text(),"wrong compiler")
    patch=(destination/"full-experimental.patch").read_text()
    require("required_consts" in patch and "is_inline_const_block" in patch,"missing independent changes")
    require("compiler/rustc_public/src/ty/def.rs" in patch,"no typed wrapper")
    require((destination/"additional-inline-kind.patch").is_file(),"no experimental source diff")
    return sorted(names)

def run_checker(path,script):
    p=subprocess.run([sys.executable,str(ROOT/script),str(path)],text=True,capture_output=True)
    require(p.returncode==0,f"{script}: {p.stderr[-3000:]} {p.stdout[-3000:]}")

def collect(path,meta):
    run_checker(path,"contextual-worklist/check.py")
    run_checker(path,"inline-kind-prototype/check.py")
    first=json.loads((path/"contextual-root-report.json").read_text())
    second=json.loads((path/"public-kind-report.json").read_text())
    roots={}
    for name in COUNTS:
        lines=(path/(name+".tsv")).read_text().splitlines()
        reference=[line.split("\t") for line in lines if line.startswith("WORKLIST_ROOT\t")]
        public=[line.split("\t") for line in lines if line.startswith("PUBLIC_KIND_ROOT\t")]
        steps=[line.split("\t") for line in lines if line.startswith("PUBLIC_KIND_STEP\t")]
        require(len(reference)==len(public)==COUNTS[name],"wrong root completeness")
        require(all(r[2]==r[3] for r in public),"root mismatch")
        require(second[name]["positive_roots"]==POSITIVE[name],"positive root count wrong")
        require(first[name]["extra_conservative_skips"]==ADDITIONAL[name],"missing-kind decision drift")
        require(len(steps)==second[name]["public_kind_visits"],"local visit mismatch")
        roots[name]={"root_count":len(public),"positive":second[name]["positive_roots"],
                     "without_kind_additional_exclusions":first[name]["extra_conservative_skips"],
                     "public_kind_local_calls":len(steps),
                     "semantic_record_sha256":hashlib.sha256((path/(name+".tsv")).read_bytes()).hexdigest(),
                     "positive_roots":sorted(r[1] for r in public if r[2]=="true")}
    require(sum(v["public_kind_local_calls"] for v in roots.values())==meta["visits"]+6,"unexpected local count")
    return {"artifact_id":meta["id"],"sha256":meta["digest"],
            "compiler":meta["pin"],"roots":roots}

def main(native,dec,out):
    out.mkdir(exist_ok=True)
    report={}
    for name,source in (("native",native),("december",dec)):
        with tempfile.TemporaryDirectory() as d:
            location=Path(d)
            names=unpack(source,location,ARTIFACTS[name])
            report[name]=collect(location,ARTIFACTS[name])
            report[name]["archived_member_names"]=names
    for name in COUNTS:
        a,b=(report[x]["roots"][name] for x in ("native","december"))
        require(a["positive_roots"]==b["positive_roots"],"cross-pin classified roots changed")
        require(a["without_kind_additional_exclusions"]==b["without_kind_additional_exclusions"],
            "cross-pin extra skip mismatch")
    report["scope"]="offline ZIP digest, compiler-pin, exact 505 root identity and local-oracle replay per pin; not independent Rust execution"
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    for p in ("native","december"):
        for n in COUNTS:
            r=report[p]["roots"][n]
            print("REPLAY",p,n,r["root_count"],r["positive"],
                  r["without_kind_additional_exclusions"],r["public_kind_local_calls"],sep="\t")
    print("Both original experiments and all root identities reproduced from digest-checked ZIPs")

if __name__=="__main__":
    if len(sys.argv)!=4:raise SystemExit("usage: replay.py native.zip december.zip output-dir")
    main(*map(Path,sys.argv[1:]))
