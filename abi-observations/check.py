"""Stock host ABI controls. Not an LLVM/GPU correctness or performance test."""
import json
from pathlib import Path
import sys

KEYS=("no_alias","non_null","read_only","no_free","no_undef","in_reg","writable",
      "captures_none","captures_address","captures_read_only","pointee_size","pointee_align","extension")
EXPECTED={(n,"direct") for n in ("shared","cell","raw_const","unique","pinned","raw_mut","nullable","zst","return")}
EXPECTED|={(n,p) for n in ("slice","slice_mut") for p in ("data","metadata")}|{("indirect","indirect")}


def read(path):
    rows={}
    lines=path.read_text().splitlines()
    for line in lines:
        if not line.startswith("ABI\t"):
            continue
        p=line.split("\t")
        assert len(p)==16 and tuple(p[1:3]) not in rows
        assert all(x in ("0","1") for x in p[3:13])
        values=[*map(int,p[3:14]),None if p[14]=="none" else int(p[14]),p[15]]
        rows[tuple(p[1:3])]=dict(zip(KEYS,values,strict=True))
    assert set(rows)==EXPECTED and lines.count("COMPLETE\t11")==1
    return rows


def main(out):
    report={}
    for opt in (0,1,3):
        rows=read(out/f"abi-{opt}.tsv")
        # These are controls inherited from upstream signature-level checks at opt=1.
        # Record opt=0 and opt=3 without asserting a universal optimizer contract.
        if opt==1:
            shared=rows["shared","direct"]; cell=rows["cell","direct"]; raw=rows["raw_const","direct"]
            assert all(shared[k]==1 for k in ("no_alias","non_null","read_only","no_free"))
            assert cell["non_null"]==1 and all(cell[k]==0 for k in ("no_alias","read_only","no_free"))
            assert all(raw[k]==0 for k in ("no_alias","non_null","read_only","no_free"))
            assert shared["pointee_size"]==4 and cell["pointee_size"]==0 and raw["pointee_size"]==0
            assert rows["slice","data"]["non_null"]==1 and rows["slice","metadata"]["non_null"]==0
        report[str(opt)]={f"{n}:{p}":a for (n,p),a in rows.items()}
        for (n,p),a in rows.items():
            print("OBS",opt,n,p,*(a[k] for k in KEYS),sep="\t")
    (out/"abi-summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Stock public ABI: 42 signature-component observations recorded; opt=1 controls passed")


if __name__=="__main__":
    main(Path(sys.argv[1]))
