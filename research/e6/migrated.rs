//! Extraction-only migration of Kani's pinned body_has_generic_const_block.
//! Existing classifier, substitution and type-flag semantics are intentionally retained.
use rustc_middle::ty::{self, TyCtxt, TypeVisitableExt};
use rustc_public::{CrateDef, rustc_internal};
use rustc_public::ty::{ConstantKind, FnDef};

pub fn body_has_generic_const_block_public<'tcx>(
    tcx: TyCtxt<'tcx>,
    function: FnDef,
    args: ty::GenericArgs<'tcx>,
) -> Option<bool> {
    let operands = function.required_consts()?;
    Some(operands.iter().any(|const_op| {
        let ConstantKind::Unevaluated(uneval) = const_op.const_.kind() else {
            return false;
        };
        let def = rustc_internal::internal(tcx, uneval.def.def_id());
        let raw_args = rustc_internal::internal(tcx, &uneval.args);
        let uneval_args = ty::EarlyBinder::bind(tcx, raw_args).instantiate(tcx, args);
        let is_const_block = tcx.def_kind(def) == rustc_hir::def::DefKind::AnonConst
            && tcx.anon_const_kind(def) == ty::AnonConstKind::NonTypeSystemInline;
        if is_const_block {
            uneval_args.skip_normalization().has_type_flags(
                ty::TypeFlags::HAS_TY_PARAM | ty::TypeFlags::HAS_CT_PARAM)
        } else {
            uneval_args.skip_normalization().has_type_flags(ty::TypeFlags::HAS_CT_PARAM)
        }
    }))
}
