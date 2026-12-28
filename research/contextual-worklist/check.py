"""Full Kani root classification: exact oracle and conservative missing-kind control.

Uses original root identities, preserves every negative control and enforces a
complete table across all original 499 library roots + six designed controls.
"""
from collections import Counter
import json
from pathlib import Path
import sys

CRATES=("fixture","arrayvec","smallvec","num_traits")
COUNTS={"fixture":6,"arrayvec":160,"smallvec":113,"num_traits":226}
def parse(path):
    records=[]
    for line in path.read_text().splitlines():
        p=line.split("\t")
        if not p or p[0]!="WORKLIST_ROOT":
            continue
        if len(p)!=14:
            raise ValueError(f"{path}: wrong worklist record width: {len(p)}")
        name,old,conservative,oracle=p[1:5]
        if old not in ("true","false") or conservative not in ("true","false") or oracle not in ("true","false"):
            raise ValueError("nonboolean root")
        counts=list(map(int,p[5:]))
        if len(counts)!=9 or min(counts)<0:
            raise ValueError("wrong counter list")
        nc,ny,nn,nu,na,wc,wy,wn,wu=counts
        if nc!=ny+nn+nu+na or wc!=wy+wn+wu or wu!=0:
            raise ValueError("invalid accounting")
        if oracle!=old or (old=="true" and conservative!="true"):
            raise ValueError("incorrect oracle or un-conservative root")
        records.append(dict(name=name,old=old,conservative=conservative,oracle=oracle,
             no_kind_calls=nc,no_kind_unknown=nu,no_kind_unavailable=na,
             with_kind_calls=wc,with_kind_yes=wy,with_kind_no=wn))
    if len(records)!=len({r["name"] for r in records}):
        raise ValueError("duplicate roots")
    return records

def main(out):
    result={}
    for c in CRATES:
        rows=parse(out/f"{c}.tsv")
        if len(rows)!=COUNTS[c]:
            raise ValueError(f"{c}: got {len(rows)}, expected {COUNTS[c]}")
        counts=Counter((r["old"],r["conservative"]) for r in rows)
        positive=[r["name"] for r in rows if r["old"]=="false" and r["conservative"]=="true"]
        result[c]={"roots":len(rows),"root_pairs":{a+":"+b:v for (a,b),v in counts.items()},
                   "extra_conservative_skips":len(positive),"extra_conservative_skip_roots":positive,
                   "no_kind_visits":sum(r["no_kind_calls"] for r in rows),
                   "unknown_or_unavailable_visited":sum(r["no_kind_unknown"]+r["no_kind_unavailable"] for r in rows),
                   "oracle_kind_visits":sum(r["with_kind_calls"] for r in rows)}
        print("ROOT_IMPACT",c,json.dumps(result[c],sort_keys=True),sep="\t")
    (out/"contextual-root-report.json").write_text(json.dumps(result,indent=2)+"\n")

if __name__=="__main__":
    main(Path(sys.argv[1]))
