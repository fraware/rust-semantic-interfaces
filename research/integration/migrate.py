"""Apply a small private migration to the actual pinned Kani source."""
from pathlib import Path
import subprocess,sys
root=Path(sys.argv[1])
mode=sys.argv[2]
path=root/"kani-compiler/src/kani_middle/codegen_units.rs"
original=subprocess.check_output(["git","-C",str(root),"show","HEAD:kani-compiler/src/kani_middle/codegen_units.rs"],text=True)
if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD:kani-compiler/src/kani_middle/codegen_units.rs"],text=True).strip()!="6ba5c807d586e853891ffd2e1df2332e702c8085":
    raise SystemExit("Kani source mismatch")
text=original
if mode=="migrated":
    start=text.index("fn body_has_generic_const_block<'tcx>(")
    end=text.index("\n}\n",start)+2
    previous=text[start:end]
    revised="""fn body_has_generic_const_block<'tcx>(
    tcx: TyCtxt<'tcx>,
    owner: rustc_public::DefId,
    args: ty::GenericArgs<'tcx>,
) -> bool {
    use rustc_middle::ty::TypeVisitableExt;
    let Some(operands) = owner.required_consts() else {
        return true;
    };
    operands.iter().any(|const_op| {
        let rustc_public::ty::ConstantKind::Unevaluated(uneval) = const_op.const_.kind() else {
            return false;
        };
        let def = rustc_internal::internal(tcx, uneval.def.def_id());
        let raw_args = rustc_internal::internal(tcx, &uneval.args);
        let uneval_args = ty::EarlyBinder::bind(tcx, raw_args).instantiate(tcx, args);
        let is_const_block = tcx.def_kind(def) == rustc_hir::def::DefKind::AnonConst
            && tcx.anon_const_kind(def) == ty::AnonConstKind::NonTypeSystemInline;
        if is_const_block {
            args_mention_param(uneval_args.skip_normalization())
        } else {
            uneval_args.skip_normalization().has_type_flags(ty::TypeFlags::HAS_CT_PARAM)
        }
    })
}"""
    assert previous.count("body.required_consts()")==1
    text=text[:start]+revised+text[end:]
    old="if body_has_generic_const_block(tcx, body, args) {"
    assert text.count(old)==1
    text=text.replace(old,"if body_has_generic_const_block(tcx, rustc_internal::stable(def_id), args) {",1)
elif mode!="original":
    raise SystemExit("unknown mode")
path.write_text(text+Path(sys.argv[3]).read_text(),encoding="utf-8")
