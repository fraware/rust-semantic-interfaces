"""Apply two exact anchored edits to the pinned rustc_public source, never upstream."""
import pathlib
import subprocess
import sys

PIN = "a27f10be2667d9e20097e243fd5e9c25c6b5c7fe"
ROOT = pathlib.Path(sys.argv[1]).resolve()
if subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip() != PIN:
    raise SystemExit("wrong upstream revision")
edits = {
    "compiler/rustc_public/src/ty/def.rs": (
        "2ce9c1d572c5333ac914083668ecd9876a342aa3",
        "    // Check if the function body is available.\n    pub fn has_body(&self) -> bool {",
        """    /// Return the constants retained as required by the compiler's selected MIR body.
    ///
    /// Returns `None` if the body or its required-constant list is unavailable, and
    /// `Some(vec![])` if the available list is empty. Operands are not evaluated by
    /// this query; they retain the selected body's generic arguments and source spans.
    /// The list is body-local (including obligations retained through MIR transforms),
    /// not a transitive inventory of callees or a guarantee of successful instantiation.
    /// Like other compiler handles, the returned operands belong to this session.
    pub fn required_consts(&self) -> Option<Vec<crate::mir::ConstOperand>> {
        with(|ctx| ctx.mir_required_consts(self.0))
    }

    // Check if the function body is available.
    pub fn has_body(&self) -> bool {"""
    ),
    "compiler/rustc_public/src/compiler_interface.rs": (
        "d8021447be79d0955876120bcc5481829eac68b4",
        "    /// Check whether the body of a function is available.\n    pub(crate) fn has_body",
        """    /// Retrieve the selected MIR body's retained required constants.
    pub(crate) fn mir_required_consts(&self, item: DefId) -> Option<Vec<mir::ConstOperand>> {
        self.with_cx(|tables, cx| {
            let did = tables[item];
            if !cx.has_body(did) {
                return None;
            }
            cx.mir_body(did)
                .required_consts
                .as_ref()
                .map(|list| list.iter().map(|op| op.stable(tables, cx)).collect())
        })
    }

    /// Check whether the body of a function is available.
    pub(crate) fn has_body"""
    ),
}
# Validate all files before mutating either.
for path, (expected, old, new) in edits.items():
    if subprocess.check_output(["git", "-C", str(ROOT), "hash-object", path], text=True).strip() != expected:
        raise SystemExit(f"unexpected blob {path}")
    content = (ROOT / path).read_text(encoding="utf-8")
    if content.count(old) != 1:
        raise SystemExit(f"nonunique patch anchor {path}")
for path, (_, old, new) in edits.items():
    p = ROOT / path
    p.write_text(p.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
