"""Extract the old local predicate from its exact upstream source blob.

Only the GenericArgsRef type alias is adapted to the two modern pins.
This is a transplanted predicate, not a reconstruction of historical Kani.
"""
import pathlib
import subprocess
import sys

source, out=map(pathlib.Path,sys.argv[1:])
assert subprocess.check_output(["git","hash-object",str(source)],text=True).strip()=="7ba57d2adf71920671d1d0e854bd468004573fa2"
text=source.read_text()
start="fn args_mention_const_param("
end="/// Collects the bodies that"
assert text.count(start)==text.count(end)==1
body=text[text.index(start):text.index(end)]
assert body.count("ty::GenericArgsRef<'_>")==1
(out/"historical-verbatim.rs").write_text(body)
(out/"historical.rs").write_text(body.replace("ty::GenericArgsRef<'_>","ty::GenericArgs<'_>",1))
p=out/"profiled.rs"
text=p.read_text()
assert text.count("crate::record_visit(tcx, def_id, body);")==1
p.write_text(text.replace("crate::record_visit(tcx, def_id, body);","crate::record_visit(tcx, def_id, body, args);"))
