"""Exact flag comparisons and partial current-predicate coverage."""
from collections import Counter
import json
from pathlib import Path
import sys
out=Path(sys.argv[1])
baseline=json.loads((out/"evolution-summary.json").read_text())
report={}
for c in ("fixture","arrayvec","smallvec","num_traits"):
    rows=[line.split("\t") for line in (out/f"{c}.tsv").read_text().splitlines()]
    flags=[r for r in rows if r[0]=="FLAG_RESULT"]
    local=[r for r in rows if r[0]=="CONTEXT_RESULT"]
    assert len(local)==baseline[c]["visits"]
    assert all(len(r)==3 and r[1] in ("0","1","2","3") and r[2] in ("None",*(f"Some({i})" for i in range(4))) for r in flags)
    assert all(len(r)==4 and r[1] in ("true","false") and all(v in ("Yes","No","Unknown","Unavailable") for v in r[2:]) for r in local)
    bad=[r for r in flags if r[2]!="None" and r[2]!=f"Some({r[1]})"]
    entry={"visits":len(local),"unevaluated_operands":len(flags),
           "flag_counts":dict(Counter(r[1]+":"+r[2] for r in flags)),
           "flag_unknown":sum(r[2]=="None" for r in flags),"flag_mismatch":len(bad)}
    for index,name in ((2,"no_kind_side_input"),(3,"with_kind_side_input")):
        entry[name]={"counts":dict(Counter(r[1]+":"+r[index] for r in local)),
                    "unknown":sum(r[index] in ("Unknown","Unavailable") for r in local),
                    "known_mismatch":sum((r[1],r[index]) in (("true","No"),("false","Yes")) for r in local)}
    report[c]=entry
    print("CONTEXTUAL_RESULT",c,json.dumps(entry,sort_keys=True),sep="\t")
(out/"contextual-consumer-report.json").write_text(json.dumps(report,indent=2)+"\n")
assert all(v["flag_mismatch"]==0 and v["no_kind_side_input"]["known_mismatch"]==0 and v["with_kind_side_input"]["known_mismatch"]==0 for v in report.values()),"public structural visitor diverges"
