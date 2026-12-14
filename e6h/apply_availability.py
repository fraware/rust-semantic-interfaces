"""Change metadata availability only, after the E6b/E6e experimental patches."""
from pathlib import Path
import subprocess, sys
root=Path(sys.argv[1])
if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=sys.argv[2]:
    raise SystemExit("compiler pin mismatch")
path=root/"compiler/rustc_public/src/compiler_interface.rs"
text=path.read_text(encoding="utf-8")
for method in ("mir_required_consts_len","mir_required_consts"):
    anchor=f"    pub(crate) fn {method}("
    if text.count(anchor)!=1: raise SystemExit(f"ambiguous {method}")
    start=text.index(anchor)
    end=text.index("\n    }\n",start)+7
    block=text[start:end]
    old="if !cx.has_body(did) {"
    if block.count(old)!=1: raise SystemExit(f"unexpected guard in {method}")
    text=text[:start]+block.replace(old,"if !cx.tcx.is_mir_available(did) || cx.tcx.is_trivial_const(did) {",1)+text[end:]
path.write_text(text,encoding="utf-8")
path=root/"compiler/rustc_public/src/crate_def.rs"
text=path.read_text(encoding="utf-8")
edits=[
("    /// Returns None when the public body or its required-constant list is unavailable.",
 """    /// Returns None when the internal selected MIR or its required-constant list is unavailable.
    /// Trivial constants are excluded: their MIR provider is not supported here.
    /// The metadata may be available for a body excluded from public executable MIR,
    /// including an intrinsic placeholder. It describes that selected body only,
    /// not the intrinsic's execution semantics."""),
("    /// None means the body or list is unavailable; an empty iterator means the",
 """    /// Availability concerns the selected internal body, not public executable MIR.
    /// Trivial constants are excluded.
    /// For intrinsic placeholders this describes retained metadata, not runtime semantics.
    /// None means the internal body or list is unavailable; an empty iterator means the""")]
for old,new in edits:
    if text.count(old)!=1: raise SystemExit("unexpected documentation anchor")
    text=text.replace(old,new,1)
path.write_text(text,encoding="utf-8")
