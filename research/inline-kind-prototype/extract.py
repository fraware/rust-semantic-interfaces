"""Create two experimental whole-worklist variants from the pinned Kani source.

The worklist, provider routing, search bound and eligibility remain identical.
Only the local predicate is replaced; no changes to the candidate accessor.
"""
from pathlib import Path
import sys

out=Path(sys.argv[1])
source=(out/"original.rs").read_text()
needle="if body_has_generic_const_block(tcx, body, args) {"
assert source.count(needle)==1, "unexpected classifier source"
for name,mode in (("without-kind", "false"),("with-kind","true")):
    replaced=f"if crate::local_contextual(tcx, def_id, body, args, {mode}) {{"
    (out/(name+".rs")).write_text(source.replace(needle,replaced,1))

# No internal inline-const oracle; uses the experimental typed public method.
assert source.count(needle)==1
(out/"public-kind.rs").write_text(source.replace(needle,
 "if crate::local_public_kind(tcx, def_id, body, args) {",1))
