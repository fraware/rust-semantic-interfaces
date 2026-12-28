"""Independent negative controls for exact typed-public-name Kani source replacement."""
import unittest

from patch_kani import STABLE_BEFORE, INTERNAL_BEFORE
from p8_raw_fix import BEFORE, PUBLIC_AFTER, render
from p9_typed_patch import (
    ANCHOR, HELPER, IMPORT_AFTER, IMPORT_BEFORE, MATCH_AFTER, typed_variant
)


def fixture() -> str:
    return (
        "use rustc_public::CrateDef;\n"
        + IMPORT_BEFORE + "\n"
        + STABLE_BEFORE + "\n"
        + INTERNAL_BEFORE + "\n"
        + BEFORE + "\n"
    )


class TypedContractTests(unittest.TestCase):
    def test_strict_conversion_of_p8_public(self):
        text = typed_variant(fixture())
        self.assertIn(IMPORT_AFTER, text)
        self.assertIn(MATCH_AFTER, text)
        self.assertIn(HELPER, text)
        self.assertNotIn(PUBLIC_AFTER, text)
        self.assertNotIn("item.def_id.name()", text)
        self.assertEqual(text.count("fn public_associated_semantic_name("), 1)
        self.assertEqual(text.count(ANCHOR), 1)

    def test_reject_public_import_drift(self):
        with self.assertRaises(ValueError):
            typed_variant(fixture().replace(IMPORT_BEFORE, ""))

    def test_reject_original_stable_drift(self):
        with self.assertRaises(ValueError):
            typed_variant(fixture().replace(STABLE_BEFORE, ""))

    def test_reject_original_internal_drift(self):
        with self.assertRaises(ValueError):
            typed_variant(fixture().replace(INTERNAL_BEFORE, ""))

    def test_reject_original_name_drift(self):
        with self.assertRaises(ValueError):
            typed_variant(fixture().replace(BEFORE, ""))

    def test_reject_duplicate_import(self):
        with self.assertRaises(ValueError):
            typed_variant(fixture() + IMPORT_BEFORE)

    def test_reject_duplicate_anchor(self):
        with self.assertRaises(ValueError):
            typed_variant(fixture() + ANCHOR)

    def test_reject_source_reuse(self):
        with self.assertRaises(ValueError):
            typed_variant(typed_variant(fixture()))

    def test_name_matching_policy_has_all_three_kinds(self):
        for kind in ("AssocKind::Fn", "AssocKind::Const", "AssocKind::Type"):
            self.assertIn(kind, HELPER)
        for named in ("AssocConstData::Named", "AssocTypeData::Normal"):
            self.assertIn(named, HELPER)
        self.assertIn('strip_prefix("r#")', MATCH_AFTER)


if __name__ == "__main__":
    unittest.main()
