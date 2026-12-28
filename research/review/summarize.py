"""Verify complete recorded observations and compute descriptive timing ratios."""
from pathlib import Path
from statistics import median
import json,sys
p=Path(sys.argv[1])
report={}
for name in ("arrayvec","smallvec","num_traits"):
    rows=[line.split("\t") for line in (p/f"{name}.tsv").read_text().splitlines()]
    profiles=[r for r in rows if r[0]=="PROFILE"]
    compares=[r for r in rows if r[0]=="COMPARE"]
    prof={r[1]:r for r in profiles}
    comp={r[1]:r for r in compares}
    times=[r for r in rows if r[0]=="TIME"]
    done=[r for r in rows if r[0]=="COMPLETE"]
    assert len(done)==1 and int(done[0][1])==len(prof)==len(comp)==len(profiles)==len(compares)>0
    assert set(prof)==set(comp) and len(times)==5*len(prof)
    assert all(r[2]==r[3]==prof[k][2] for k,r in comp.items())
    sums=[sum(int(r[i]) for r in prof.values()) for i in [3,4,5,6,8,9,10]]
    assert sums[1]<=sums[0] and sums[3]<=sums[2]
    old,new,ratios=[],[],[]
    for k in prof:
        group=[r for r in times if r[1]==k]
        assert len(group)==5 and {int(r[2]) for r in group}==set(range(5))
        assert all(int(r[3])==20 and int(r[4])>0 and int(r[5])>0 for r in group)
        old.append(median(int(r[4])/20 for r in group))
        new.append(median(int(r[5])/20 for r in group))
        ratios.append(median(int(r[5])/int(r[4]) for r in group))
    d=dict(zip(("visits","empty","operands","demanded","excluded_intrinsic","excluded_trivial","early"),sums))
    d.update(roots=len(prof),positive=sum(r[2]=="true" for r in comp.values()),
        max_list=max(int(r[7]) for r in prof.values()),operand_comparisons=sums[0],
        median_root_ratio=median(ratios),equal_root_sum_old_ns=sum(old),
        equal_root_sum_eager_ns=sum(new),equal_root_ratio=sum(new)/sum(old))
    report[name]=d
    print(name,json.dumps(d))
if "137d1d49458b73b7b85d2c1599d8730886d65e47" in (p/"compiler.txt").read_text():
    assert [report[n]["roots"] for n in ("arrayvec","smallvec","num_traits")]==[160,113,226]
    assert [report[n]["positive"] for n in ("arrayvec","smallvec","num_traits")]==[54,1,0]
(p/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
