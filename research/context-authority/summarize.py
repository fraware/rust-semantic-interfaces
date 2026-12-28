"""Exact same-session DefId groups; designed direct witness separate from natural visits."""
import json
from pathlib import Path
import sys
out=Path(sys.argv[1])
base=json.loads((out/"evolution-summary.json").read_text())
report={}
for c in ("fixture","arrayvec","smallvec","num_traits"):
    rows=[line.split("\t") for line in (out/f"{c}.tsv").read_text().splitlines()]
    summary=[r for r in rows if r[0]=="OWNER_SUMMARY"]
    assert len(summary)==1 and len(summary[0])==5
    owners,visits,mixed,errors=map(int,summary[0][1:])
    collisions=[r for r in rows if r[0]=="OWNER_COLLISION"]
    assert len(collisions)==mixed and len({r[2] for r in collisions})==mixed
    assert all(len(r)==7 and int(r[3])>0 and int(r[4])>0 for r in collisions)
    assert sum(min(int(r[3]),int(r[4])) for r in collisions)==errors
    assert visits==base[c]["visits"] and 0<owners<=visits
    controls=[r for r in rows if r[0]=="CONTEXT_CONTROL"]
    if c=="fixture":
        assert len(controls)==1 and controls[0][-2:]==["true","false"]
    else:
        assert not controls
    report[c]={"owners":owners,"visits":visits,"mixed_owners":mixed,"minimum_owner_only_errors":errors,
               "witnesses":collisions,"direct_controls":controls}
    print("OWNER_RESULTS",c,json.dumps(report[c],sort_keys=True),sep="\t")
(out/"owner-context-report.json").write_text(json.dumps(report,indent=2)+"\n")
