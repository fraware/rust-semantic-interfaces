"""Report exactness and partiality separately; do not hide disagreements."""
from collections import Counter
import json
from pathlib import Path
import sys
out=Path(sys.argv[1])
base=json.loads((out/"evolution-summary.json").read_text())
report={}
for c in ("fixture","arrayvec","smallvec","num_traits"):
    rows=[line.split("\t") for line in (out/f"{c}.tsv").read_text().splitlines()]
    local=[r for r in rows if r[0]=="RESTRICTED"]
    roots=[r for r in rows if r[0]=="RESTRICTED_ROOT"]
    assert len(local)==base[c]["visits"] and len(roots)==base[c]["roots"]
    assert all(len(r)==3 and r[1] in ("true","false") and r[2] in ("Yes","No","Unknown","Unavailable") for r in local)
    assert all(len(r)==4 and all(x in ("true","false") for x in r[2:]) for r in roots)
    counts=Counter(r[1]+":"+r[2] for r in local)
    bad=[r for r in local if (r[1],r[2]) in (("true","No"),("false","Yes"))]
    root_bad=[r for r in roots if r[2]!=r[3]]
    report[c]={"visits":len(local),"counts":dict(counts),"known_mismatches":len(bad),
        "unknown_or_unavailable":sum(r[2] in ("Unknown","Unavailable") for r in local),
        "roots":len(roots),"root_disagreements":root_bad}
    print("RESTRICTED_RESULT",c,json.dumps(report[c],sort_keys=True),sep="\t")
(out/"restricted-report.json").write_text(json.dumps(report,indent=2)+"\n")
assert all(v["known_mismatches"]==0 and not v["root_disagreements"] for v in report.values()),"restricted consumer disagreement"
