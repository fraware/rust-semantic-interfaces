"""Add an experimental lazy accessor to the existing eager baseline.
Each next() call releases the compiler tables before returning an operand.
"""
import pathlib
import subprocess
import sys
root=pathlib.Path(sys.argv[1])
pin=sys.argv[2]
if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=pin:
    raise SystemExit("wrong compiler checkout")
edits={
"compiler/rustc_public/src/crate_def.rs":(
    "impl DefId {\n",
    """impl DefId {
    /// Iterate over the selected MIR body's required constants, converting on demand.
    ///
    /// None means the body or list is unavailable; an empty iterator means the
    /// available list is empty. Like the other compiler handles, the iterator must
    /// only be used within its originating compiler session.
    /// No compiler table borrow is retained between successive calls to next.
    pub fn required_consts_iter(&self) -> Option<impl ExactSizeIterator<Item = crate::mir::ConstOperand> + use<>> {
        let owner = *self;
        let len = with(|cx| cx.mir_required_consts_len(owner))?;
        Some((0..len).map(move |index| with(|cx| cx.mir_required_const_at(owner, index))))
    }

"""),
"compiler/rustc_public/src/compiler_interface.rs":(
    "    /// Retrieve retained required constants for the selected body.\n",
    """    /// Obtain length without materializing public operands.
    pub(crate) fn mir_required_consts_len(&self, item: DefId) -> Option<usize> {
        self.with_cx(|tables, cx| {
            let did = tables[item];
            if !cx.has_body(did) {
                return None;
            }
            cx.mir_body(did).required_consts.as_ref().map(|list| list.len())
        })
    }

    /// Convert exactly one operand of an already available selected body.
    pub(crate) fn mir_required_const_at(&self, item: DefId, index: usize) -> mir::ConstOperand {
        self.with_cx(|tables, cx| {
            let did = tables[item];
            cx.mir_body(did).required_consts.as_ref()
                .expect("required constants disappeared within compiler session")[index]
                .stable(tables, cx)
        })
    }

    /// Retrieve retained required constants for the selected body.
""")}
for path,(old,new) in edits.items():
    p=root/path
    s=p.read_text(encoding="utf-8")
    if s.count(old)!=1: raise SystemExit(f"unexpected anchor {path}")
for path,(old,new) in edits.items():
    p=root/path
    p.write_text(p.read_text(encoding="utf-8").replace(old,new,1),encoding="utf-8")
