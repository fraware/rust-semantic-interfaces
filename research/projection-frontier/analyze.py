"""Finite-corpus collision audit for predeclared observation families.
An arbitrary decoder of each key exists on a sample iff its answer fibers
are homogeneous. This is a diagnostic of information loss, not a proof of
sufficiency outside the observed domain or a measure of API/runtime costs.
"""
from collections import defaultdict, Counter
import json
from pathlib import Path
import sys

FAMILIES = {
    "old_bit": lambda r: (r["old"],),
    "nonempty": lambda r: (r["n"] != 0,),
    "length": lambda r: (r["n"],),
    "old_bit_length": lambda r: (r["old"], r["n"]),
    "ordered_unevaluated_mask": lambda r: (r["kinds"],),
    "raw_parameter_flags": lambda r: (r["raw"],),
    "raw_flags_inline": lambda r: (r["raw_inline"],),
    "substituted_parameter_flags": lambda r: (r["sub"],),
    "contextual_flags_inline": lambda r: (r["context"],),
}
CRATES=("fixture","arrayvec","smallvec","num_traits")


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(path,crate):
    rows=[]
    pending=None
    for line in path.read_text().splitlines():
        p=line.split("\t")
        if p[0]=="EVOLVE":
            require(pending is None and len(p)==6,"malformed visit")
            pending=p
        elif p[0]=="PROJECTION":
            require(pending is not None and len(p)==9,"unmatched projection")
            require(p[1:4]==pending[3:6],"projection identity")
            require(p[1] in ("true","false") and p[2] in ("true","false"),"bad answer")
            n=int(p[3])
            require(n>=0 and all(len(s)==n for s in p[4:]),"descriptor length")
            require(all(c in "01" for c in p[4]),"kind mask")
            require(all(c in "01234" for s in (p[5],p[7]) for c in s),"flags")
            require(all(c in "012345678" for s in (p[6],p[8]) for c in s),"context flags")
            require(all((k=="0")==all(v=="0" for v in x) and (k=="0" or all(v!="0" for v in x))
                        for k,*x in zip(*p[4:])), "unevaluated mask mismatch")
            require(all(int(i)==0 or (int(i)-1)%4==int(r)-1 for r,i in zip(p[5],p[6])),"raw flag relation")
            require(all(int(i)==0 or (int(i)-1)%4==int(s)-1 for s,i in zip(p[7],p[8])),"context flag relation")
            rows.append(dict(crate=crate,owner=pending[1],args=pending[2],old=p[1]=="true",new=p[2]=="true",
                             n=n,kinds=p[4],raw=p[5],raw_inline=p[6],sub=p[7],context=p[8]))
            pending=None
    require(pending is None and bool(rows),"missing visits")
    return rows


def audit(rows,key,task):
    groups=defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    bad=[(k,g) for k,g in groups.items() if len({r[task] for r in g})>1]
    witnesses=[]
    for k,g in sorted(bad,key=lambda x:repr(x[0]))[:5]:
        witnesses.append({"key":k,"false":next(r for r in g if not r[task]),
                          "true":next(r for r in g if r[task])})
    return {"fibers":len(groups),"mixed_fibers":len(bad),
            "visits_in_mixed_fibers":sum(len(g) for k,g in bad),
            "opposite_answer_pairs":sum(sum(r[task] for r in g)*sum(not r[task] for r in g) for k,g in bad),
            "minimum_sample_errors":sum(min(sum(r[task] for r in g),sum(not r[task] for r in g)) for k,g in bad),
            "witnesses":witnesses}


def main(out):
    data={c:read(out/f"{c}.tsv",c) for c in CRATES}
    summary=json.loads((out/"evolution-summary.json").read_text())
    require(all(len(v)==summary[c]["visits"] for c,v in data.items()),"count mismatch")
    datasets={**data,"real_pooled":sum((data[c] for c in CRATES[1:]),[])}
    report={}
    for name,rows in datasets.items():
        report[name]={family:{task:audit(rows,key,task) for task in ("old","new")}
                      for family,key in FAMILIES.items()}
        require(report[name]["contextual_flags_inline"]["new"]["mixed_fibers"]==0,"context decoder mismatch")
        for family,v in report[name].items():
            print("FIBERS",name,family,*(f"{task}:{v[task]['mixed_fibers']}:{v[task]['minimum_sample_errors']}:{v[task]['opposite_answer_pairs']}" for task in ("old","new")),sep="\t")
    (out/"projection-report.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
