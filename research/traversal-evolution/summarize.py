"""Root-level historical/current and hybrid comparisons, not full historic Kani execution."""
from collections import Counter
import json
from pathlib import Path
import sys

out=Path(sys.argv[1])
base=json.loads((out/"evolution-summary.json").read_text())
report={}
for c in ("fixture","arrayvec","smallvec","num_traits"):
    rows=[line.split("\t") for line in (out/f"{c}.tsv").read_text().splitlines() if line.startswith("FACTOR\t")]
    assert len(rows)==base[c]["roots"] and len({r[1] for r in rows})==len(rows)
    assert all(len(r)==8 and all(v in ("false","true") for v in r[2:]) and r[2]==r[3] and r[6]==r[7] for r in rows)
    # Axis 1: traversal policy; axis 2: local predicate. Old-walk/new-local
    # supplies identity arguments, because that walk has no substitution state.
    # This is not a clean factorial causal identification of substitution alone.
    patterns=Counter(tuple(r[i]=="true" for i in (2,4,5,6)) for r in rows)
    changes=Counter((r[2],r[6]) for r in rows)
    report[c]={"roots":len(rows),"patterns":[{"old_old":k[0],"old_new_identity":k[1],"new_old":k[2],"new_new":k[3],"count":v,
        "witness":next(r[1] for r in rows if tuple(r[i]=="true" for i in (2,4,5,6))==k)} for k,v in sorted(patterns.items())],
        "historical_to_current":{a+":"+b:v for (a,b),v in changes.items()}}
    if c=="fixture":
        for name,expected in {"clean":("false","false"),"type_guard":("false","true"),
                "type_forward":("false","true"),"const_guard":("true","true"),"concrete_forward":("false","false")}.items():
            matches=[r for r in rows if r[1].endswith("::"+name) or r[1]==name]
            assert len(matches)==1 and (matches[0][2],matches[0][6])==expected,(name,matches)
    print("ROOT_PATTERNS",c,json.dumps(report[c],sort_keys=True),sep="\t")
(out/"traversal-report.json").write_text(json.dumps(report,indent=2)+"\n")
