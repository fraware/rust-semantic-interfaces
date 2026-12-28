"""Exact outcome comparison to frozen stock feasibility; no failure is presumed a bug."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

ARMS=("stock","patched-original","patched-migrated")
HEADERS={
 ("Crate","Selected Function"):"selected",
 ("Crate","Skipped Function","Reason for Skipping"):"skipped",
 ("Crate","Selected Function","Kind of Automatic Harness","Verification Result"):"results"
}
SUMMARY="Complete - 11 successfully verified functions, 1 failures, 12 total."


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def observe(text):
    text=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",text)
    require(not re.search(r"panicked at|internal compiler error|Kani unexpectedly panicked",text,re.I),"panic/ICE")
    require(text.count(SUMMARY)==1,"missing/duplicate pinned summary")
    tables={}
    active=None
    for line in text.splitlines():
        s=line.strip()
        if re.fullmatch(r"\|-+(?:\+-+)+\|",s):
            continue
        if s.startswith("|"):
            row=tuple(" ".join(c.split()) for c in s.strip("|").split("|"))
            if row in HEADERS:
                active=HEADERS[row]
                require(active not in tables,"duplicate table")
                tables[active]=[]
            elif active:
                tables[active].append(row)
        elif not s.startswith("+"):
            active=None
    require(set(tables)==set(HEADERS.values()),"missing table")
    require(all(len(r)==n for k,n in (("selected",2),("skipped",3),("results",4)) for r in tables[k]),"row width")
    require(len(tables["selected"])==len(tables["results"])==12 and bool(tables["skipped"]),"coverage")
    require(Counter(r[3] for r in tables["results"])=={"Success":11,"Failure":1},"outcome categories")
    require(Counter(tables["selected"])==Counter(r[:2] for r in tables["results"]),"selection mismatch")
    parts=re.split(r"^Autoharness: Checking function (.*?) against all possible inputs\.\.\.$",text,flags=re.M)
    names=[s.removesuffix("'s contract") for s in parts[1::2]]
    require(Counter(names)==Counter(r[1] for r in tables["selected"]),"execution identity mismatch")
    failed=[(name,tuple(sorted(re.findall(r"^Failed Checks:[ \t]*(.+)$",body,re.M)))) for name,body in zip(names,parts[2::2]) if re.search(r"^Failed Checks:",body,re.M)]
    require(len(failed)==1 and failed[0][0]==next(r[1] for r in tables["results"] if r[3]=="Failure") and bool(failed[0][1]),"missing failure category")
    return {"tables":{k:sorted(v) for k,v in tables.items()},"failed_checks":failed,"summary":SUMMARY}


def main(out,baseline_only):
    base=observe((out/"smallvec-feasibility.log").read_text())
    (out/"baseline.json").write_text(json.dumps(base,indent=2)+"\n")
    print("SMALLVEC_BASELINE",json.dumps({"selected":len(base["tables"]["selected"]),"skipped":len(base["tables"]["skipped"]),"failure":base["failed_checks"]}))
    if baseline_only:
        return
    observations={}
    for arm in ARMS:
        require((out/f"{arm}-exit.txt").read_text().strip()=="1",arm+": unexpected exit")
        observations[arm]=observe((out/f"{arm}-verification.log").read_text())
        require(observations[arm]==base,arm+": mismatch against frozen stock")
    (out/"comparison.json").write_text(json.dumps(observations,indent=2)+"\n")
    print("Smallvec: all three arms match original stock selection, skips, outcomes and failure checks")


if __name__=="__main__":
    main(Path(sys.argv[1]),"--baseline-only" in sys.argv[2:])
