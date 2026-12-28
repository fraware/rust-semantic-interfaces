"""Check both the original full-worklist oracle and public-kind root equivalence."""
from pathlib import Path
import json
import sys

EXPECTED={"fixture":6,"arrayvec":160,"smallvec":113,"num_traits":226}
def main(out):
    report={}
    for name,n in EXPECTED.items():
        lines=(out/(name+".tsv")).read_text().splitlines()
        reference=[r.split("\t") for r in lines if r.startswith("WORKLIST_ROOT\t")]
        public=[r.split("\t") for r in lines if r.startswith("PUBLIC_KIND_ROOT\t")]
        visited=[r.split("\t") for r in lines if r.startswith("PUBLIC_KIND_STEP\t")]
        assert len(reference)==len(public)==n
        assert len({r[1] for r in public})==n
        ref={r[1]:r[2] for r in reference}
        assert all(len(r)==4 and r[1] in ref and r[2]==r[3]==ref[r[1]] for r in public)
        assert all(len(r)==3 and r[2] in ("true","false") for r in visited)
        report[name]={"roots":n,"public_kind_visits":len(visited),
                     "positive_roots":sum(r[2]=="true" for r in public),"root_mismatches":0}
        print("PUBLIC_KIND_RESULT",name,json.dumps(report[name],sort_keys=True),sep="\t")
    (out/"public-kind-report.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":
    main(Path(sys.argv[1]))
