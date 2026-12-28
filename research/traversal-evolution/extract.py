"""Extract exact pre-#4981 classifier after the provider repair, with reviewed pin adapters.
Hybrid traversals are explicit counterfactuals, not upstream historical implementations.
"""
from pathlib import Path
import subprocess
import sys

source,out=map(Path,sys.argv[1:3])
pin=sys.argv[3]
assert subprocess.check_output(["git","hash-object",str(source)],text=True).strip()=="9edc987da54521773ed371824d06e189cb4cceea"
text=source.read_text()
start="const CONST_PRECONDITION_SEARCH_LIMIT: usize = 1024;"
end="/// The nondet closure-model FnDefs"
assert text.count(start)==text.count(end)==1
old=text[text.index(start):text.index(end)]
header="// Copyright Kani Contributors\n// SPDX-License-Identifier: Apache-2.0 OR MIT\n"
(out/"old-verbatim.rs").write_text(header+old)
if pin=="a27f10be2667d9e20097e243fd5e9c25c6b5c7fe":
    for a,b in [("*const_op.const_.ty().kind()","const_op.const_.ty().kind()"),("*ty.kind()","ty.kind()")]:
        assert old.count(a)==1
        old=old.replace(a,b,1)
else:
    assert pin=="137d1d49458b73b7b85d2c1599d8730886d65e47"
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)
(out/"old-root.rs").write_text(header+old)
anchor="if body_has_const_param_block(body) {"
(out/"old-migrated.rs").write_text(header+replace(old,anchor,"if crate::old_public(tcx, rustc_internal::stable(def_id)).unwrap_or(true) {"))
(out/"oldwalk-newlocal.rs").write_text(header+replace(old,anchor,"if crate::classify_public(tcx, rustc_internal::stable(def_id), ty::GenericArgs::identity_for_item(tcx, def_id)).unwrap_or(true) {"))
new=(out/"original.rs").read_text()
(out/"newwalk-oldlocal.rs").write_text(replace(new,"if body_has_generic_const_block(tcx, body, args) {","if crate::old_public(tcx, rustc_internal::stable(def_id)).unwrap_or(true) {"))
