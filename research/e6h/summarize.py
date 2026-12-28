"""Aggregate observed visits and compare semantic outcomes; no population extrapolation."""
from pathlib import Path
from statistics import median
import json,sys
p=Path(sys.argv[1]); report={}
for name in ("arrayvec","smallvec","num_traits"):
    rows=[l.split("\t") for l in (p/f"{name}.tsv").read_text().splitlines()]
    prof={r[1]:r for r in rows if r[0]=="PROFILE"}
    comp={r[1]:r for r in rows if r[0]=="COMPARE"}
    times=[r for r in rows if r[0]=="TIME"]
    done=[r for r in rows if r[0]=="COMPLETE"]
    assert len(done)==1 and int(done[0][1])==len(prof)==len(comp)>0
    assert set(prof)==set(comp) and len(times)==5*len(prof)
    sums=[sum(int(r[i]) for r in prof.values()) for i in [3,4,5,6,8,9,10]]
    diffs=[r for r in comp.values() if r[2]!=r[3]]
    assert not diffs, diffs
    assert all(r[2]==comp[k][2] for k,r in prof.items())
    assert sums[1]<=sums[0] and sums[3]<=sums[2]
    ratios=[]
    for k in prof:
        group=[r for r in times if r[1]==k]
        assert {int(r[2]) for r in group}==set(range(5))
        ratios.append(median(int(r[5])/int(r[4]) for r in group))
    # Sum per-root median duration, equal root weight, not actual usage weighting.
    total_old=sum(median(int(r[4])/int(r[3]) for r in times if r[1]==k) for k in prof)
    total_new=sum(median(int(r[5])/int(r[3]) for r in times if r[1]==k) for k in prof)
    d=dict(zip(("visits","empty","operands","demanded","excluded_intrinsic","excluded_trivial","early"),sums))
    hybrid=[r for r in rows if r[0]=="HYBRID"]
    assert len(hybrid)==len(prof) and {r[1] for r in hybrid}==set(prof)
    assert all(r[2]==r[4] and r[2:4]==comp[r[1]][2:4] for r in hybrid)
    exclusions=[r for r in rows if r[0]=="EXCLUSION"]
    assert len(exclusions)==sums[4]+sums[5]  # no overlap in observed sample
    d.update(operand_checks=sums[0],hybrid_matches=len(hybrid),excluded_definitions=sorted({r[1] for r in exclusions}))
    d.update(roots=len(prof),max_list=max(int(r[7]) for r in prof.values()),original_positive=sum(r[2]=="true" for r in comp.values()),lazy_positive=sum(r[3]=="true" for r in comp.values()),disagreements=diffs,median_root_ratio=median(ratios),equal_root_sum_old_ns=total_old,equal_root_sum_lazy_ns=total_new,equal_root_ratio=total_new/total_old)
    report[name]=d
    print(name,json.dumps(d))
(p/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
