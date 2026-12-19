"""Install an experimental *separate* typed inline-const metadata method.

Do not change review/candidate.patch. Check exact native/December source blobs.
The existing candidate accessor is applied first; only then add this prototype.
"""
from pathlib import Path
import subprocess
import sys

repo,out,pin=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
assert pin in ("137d1d49458b73b7b85d2c1599d8730886d65e47",
               "a27f10be2667d9e20097e243fd5e9c25c6b5c7fe")
paths={
    "compiler/rustc_public/src/compiler_interface.rs":"d8021447be79d0955876120bcc5481829eac68b4",
    "compiler/rustc_public/src/ty/def.rs":"2ce9c1d572c5333ac914083668ecd9876a342aa3",
}
for path,hash in paths.items():
    p=repo/path
    assert subprocess.check_output(["git","-C",str(repo),"hash-object",path],text=True).strip()==hash, path

interface=repo/"compiler/rustc_public/src/compiler_interface.rs"
s=interface.read_text()
needle="    /// Returns the parent of the given `DefId`."
assert s.count(needle)==1
s=s.replace(needle,"""    /// Experimental semantic classification for an anonymous inline const.
    pub(crate) fn is_inline_const_block(&self, def: DefId) -> bool {
        self.with_cx(|tables, cx| {
            let internal = tables[def];
            cx.tcx.def_kind(internal) == DefKind::AnonConst
                && cx.tcx.anon_const_kind(internal)
                    == rustc_middle::ty::AnonConstKind::NonTypeSystemInline
        })
    }

"""+needle)
interface.write_text(s)

definition=repo/"compiler/rustc_public/src/ty/def.rs"
s=definition.read_text()
needle="impl ForeignModuleDef {"
assert s.count(needle)==1
s=s.replace(needle,"""impl ConstDef {
    /// Whether this definition is an anonymous inline `const { ... }` block.
    ///
    /// Distinct from other anonymous constants, and from ordinary named consts.
    /// Experimental private API; not a stable upstream contract.
    pub fn is_inline_const_block(&self) -> bool {
        with(|cx| cx.is_inline_const_block(self.0))
    }
}

"""+needle)
definition.write_text(s)
subprocess.run(["git","-C",str(repo),"diff","--check"],check=True)
diff=subprocess.check_output(["git","-C",str(repo),"diff","--",
      "compiler/rustc_public/src/compiler_interface.rs",
      "compiler/rustc_public/src/ty/def.rs"],text=True)
assert "is_inline_const_block" in diff and "required_consts" not in diff
(out/"additional-inline-kind.patch").write_text(diff)
