"""Instrument the exact extracted worklist; keep original and migration unchanged."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=(p/"original.rs").read_text()
def replace(old,new):
    global s
    if s.count(old)!=1: raise SystemExit("unexpected profiling anchor")
    s=s.replace(old,new,1)
replace("body.required_consts().iter().any(|const_op| {","body.required_consts().iter().any(|const_op| {\n        crate::record_operand();")
replace("if body_has_generic_const_block(tcx, body, args) {","crate::record_visit(tcx, def_id, body);\n        let matched = body_has_generic_const_block(tcx, body, args);\n        crate::record_result(matched);\n        if matched {")
(p/"profiled.rs").write_text(s)
