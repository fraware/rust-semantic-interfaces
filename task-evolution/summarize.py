"""Report historical/current local-predicate collisions, not historical whole-client equivalence."""
from collections import Counter
import json
from pathlib import Path
import sys

out=Path(sys.argv[1])
result={}
for crate in ("fixture","arrayvec","smallvec","num_traits"):
    rows=[line.split("\t") for line in (out/f"{crate}.tsv").read_text().splitlines()]
    pairs=[r for r in rows if r[0]=="EVOLVE"]
    profiles=[r for r in rows if r[0]=="PROFILE"]
    compares=[r for r in rows if r[0]=="COMPARE"]
    complete=[r for r in rows if r[0]=="COMPLETE"]
    assert len(complete)==1 and len(profiles)==len(compares)==int(complete[0][1])>0
    assert len({r[1] for r in compares})==len(compares)
    assert all(r[2]==r[3] for r in compares)
    assert len(pairs)==sum(int(r[3]) for r in profiles)
    assert all(len(r)==6 and r[3] in ("true","false") and r[4] in ("true","false") for r in pairs)
    counts=Counter(r[3]+":"+r[4] for r in pairs)
    witnesses={key:next(r[1:] for r in pairs if r[3]+":"+r[4]==key) for key in counts}
    collisions={v for v in ("false","true") if counts[v+":false"] and counts[v+":true"]}
    result[crate]={"roots":len(profiles),"visits":len(pairs),"table":dict(counts),
                   "old_bit_with_both_new_answers":sorted(collisions),"witnesses":witnesses}
    if crate=="fixture":
        assert "false" in collisions,"designed old-bit collision absent"
        assert any(r[1].endswith("type_guard") and r[3:5]==["false","true"] for r in pairs)
        assert any(r[1].endswith("clean") and r[3:5]==["false","false"] for r in pairs)
assert [result[c]["roots"] for c in ("arrayvec","smallvec","num_traits")]==[160,113,226]
(out/"evolution-summary.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
