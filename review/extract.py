"""Preserve the exact Kani worklist and change only the local extraction call."""
import pathlib
import subprocess
import sys

source, out = map(pathlib.Path, sys.argv[1:3])
pin = sys.argv[3]
if subprocess.check_output(["git", "hash-object", str(source)], text=True).strip() != "6ba5c807d586e853891ffd2e1df2332e702c8085":
    raise SystemExit("Kani source blob mismatch")
text = source.read_text(encoding="utf-8")
start = "const CONST_PRECONDITION_SEARCH_LIMIT: usize = 1024;"
end = "/// The nondet closure-model FnDefs"
if text.count(start)!=1 or text.count(end)!=1:
    raise SystemExit("ambiguous extraction anchors")
original = text[text.index(start):text.index(end)]
header = "// Copyright Kani Contributors\n// SPDX-License-Identifier: Apache-2.0 OR MIT\n"
out.mkdir(parents=True, exist_ok=True)
(out/"verbatim.rs").write_text(header+original, encoding="utf-8")
if pin == "a27f10be2667d9e20097e243fd5e9c25c6b5c7fe":
    for old_expr, new_expr in [("*const_op.const_.ty().kind()", "const_op.const_.ty().kind()"), ("*ty.kind()", "ty.kind()")]:
        if original.count(old_expr) != 1:
            raise SystemExit("unexpected TyKind compatibility anchor")
        original = original.replace(old_expr,new_expr,1)
elif pin != "137d1d49458b73b7b85d2c1599d8730886d65e47":
    raise SystemExit("unreviewed compiler")
(out/"original.rs").write_text(header+original, encoding="utf-8")
old = "if body_has_generic_const_block(tcx, body, args) {"
new = "if crate::classify_public(tcx, rustc_internal::stable(def_id), args).unwrap_or(true) {"
if original.count(old)!=1:
    raise SystemExit("ambiguous migration anchor")
(out/"migrated.rs").write_text(header+original.replace(old,new,1), encoding="utf-8")
