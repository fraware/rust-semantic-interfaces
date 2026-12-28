"""Check completeness and summarize paired warm classifier timings."""
import json
from pathlib import Path
from statistics import median
import sys
p=Path(sys.argv[1])
report={}
for opt in (0,3):
    rows=[l.split("\t") for l in (p/f"mir-{opt}.tsv").read_text().splitlines()]
    external=[r for r in rows if r[0]=="EXTERNAL"]
    cross=[r for r in rows if r[0]=="CROSS"]
    assert len(external)==6 and all(r[4]==r[5] for r in external)
    assert len(cross)==3 and all(r[2:]==["true","true"] for r in cross)
    assert ["UNAVAILABLE","method","ADT"] in rows
    bench=[r for r in rows if r[0]=="BENCH"]
    expected={"bench_0_none"}|{f"bench_{n}_{v}" for n in (1,16,128) for v in ("none","first","last")}
    assert len(bench)==70 and {r[1] for r in bench}==expected
    data=[]
    for name in sorted(expected):
        group=[r for r in bench if r[1]==name]
        assert {int(r[4]) for r in group}==set(range(7))
        assert len({(r[2],r[3]) for r in group})==1
        old=[int(r[6])/int(r[5]) for r in group]
        new=[int(r[7])/int(r[5]) for r in group]
        assert min(old+new)>0
        data.append({"name":name,"actual_operands":int(group[0][2]),"positive":group[0][3]=="true",
                     "old_median_ns":median(old),"new_median_ns":median(new),
                     "median_paired_ratio":median([b/a for a,b in zip(old,new)]),
                     "min_paired_ratio":min(b/a for a,b in zip(old,new)),
                     "max_paired_ratio":max(b/a for a,b in zip(old,new))})
    report[str(opt)]={"external":external,"cross":cross,"availability":[r for r in rows if r[0]=="AVAIL"],"benchmarks":data}
    print(f"MIR {opt}: {len(external)} external and {len(cross)} cross-root comparisons")
    for d in data: print(d)
(p/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
