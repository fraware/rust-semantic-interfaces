"""Apply a narrow DefId accessor to the checkout matching the installed compiler."""
import pathlib
import subprocess
import sys

root = pathlib.Path(sys.argv[1]).resolve()
pin = sys.argv[2]
def git(*args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()
if git("rev-parse", "HEAD") != pin:
    raise SystemExit("checkout does not match compiler")
edits = {
    "compiler/rustc_public/src/crate_def.rs": (
        "impl DefId {\n",
        """impl DefId {
    /// Return the required constants retained by the selected MIR body of this definition.
    ///
    /// Returns None when the public body or its required-constant list is unavailable.
    /// Some(empty) denotes an available empty list. This query does not evaluate the
    /// constants or establish transitive completeness or successful instantiation.
    /// Operands are tied to this compiler session and selected body.
    pub fn required_consts(&self) -> Option<Vec<crate::mir::ConstOperand>> {
        with(|cx| cx.mir_required_consts(*self))
    }

"""
    ),
    "compiler/rustc_public/src/compiler_interface.rs": (
        "    /// Check whether the body of a function is available.\n    pub(crate) fn has_body",
        """    /// Retrieve retained required constants for the selected body.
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
for path, (old, _) in edits.items():
    expected = git("rev-parse", f"HEAD:{path}")
    if git("hash-object", path) != expected:
        raise SystemExit(f"dirty original {path}")
    if (root/path).read_text(encoding="utf-8").count(old) != 1:
        raise SystemExit(f"unsupported source anchor in {path}")
    print(f"Original {path} {expected}")
for path, (old, new) in edits.items():
    p = root/path
    p.write_text(p.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
