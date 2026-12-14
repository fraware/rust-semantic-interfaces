"""Summarize matched three-way warm timings; preserve raw rounds."""
import json
from pathlib import Path
from statistics import median
import sys
p=Path(sys.argv[1])
report={}
names={"bench_0_none"}|{f"bench_{n}_{v}" for n in (1,16,128) for v in ("none","first","last")}
for opt in (0,3):
    rows=[l.split("\t") for l in (p/f"mir-{opt}.tsv").read_text().splitlines()]
    data={}
    for kind,expected,start in [("LOCAL",names,6),("ROOT",names|{"cross_root","cross_closure","cross_async"},4)]:
        subset=[r for r in rows if r[0]==kind]
        assert len(subset)==9*len(expected) and {r[1] for r in subset}==expected
        groups=[]
        for name in sorted(expected):
            group=[r for r in subset if r[1]==name]
            assert {int(r[start-1]) for r in group}==set(range(9))
            assert len({tuple(r[2:start-1]) for r in group})==1
            assert len(group)==9
            vals=[[int(r[j])/int(r[start]) for j in range(start+1,start+4)] for r in group]
            assert min(x for row in vals for x in row)>0
            item={"name":name,"original_ns":median(v[0] for v in vals),"eager_ns":median(v[1] for v in vals),
                  "lazy_ns":median(v[2] for v in vals),"eager_over_original":median(v[1]/v[0] for v in vals),
                  "lazy_over_original":median(v[2]/v[0] for v in vals),"eager_over_lazy":median(v[1]/v[2] for v in vals)}
            if kind=="LOCAL":
                item.update(operands=int(group[0][2]),demanded=int(group[0][3]))
                assert 0<=item["demanded"]<=item["operands"]
            groups.append(item)
            print(opt,kind,item)
        data[kind]=groups
    data["iterator_checks"]=[r for r in rows if r[0]=="ITER"]
    assert len(data["iterator_checks"])>=20
    assert ["UNAVAILABLE","ADT"] in rows
    report[str(opt)]=data
(p/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
