"""Mutation tests for the pinned Kani source transform."""
import unittest
from patch_kani import (
    INTERNAL_AFTER, INTERNAL_BEFORE, STABLE_AFTER, STABLE_BEFORE, transform,
)


def fixture() -> str:
    return (
        "use rustc_public::CrateDef;\n"
        "    AssocItem, FnDef, GenericArgKind, GenericArgs, RigidTy, TraitDef, Ty, TyKind,\n"
        "first\n" + STABLE_BEFORE + "\nmiddle\n" + INTERNAL_BEFORE + "\nlast\n"
    )


class RewriteTests(unittest.TestCase):
    def test_exact_replacements(self) -> None:
        original = fixture()
        actual = transform(original)
        self.assertEqual(
            actual,
            original.replace(STABLE_BEFORE, STABLE_AFTER)
                    .replace(INTERNAL_BEFORE, INTERNAL_AFTER),
        )

    def test_reject_missing_stable(self) -> None:
        with self.assertRaises(ValueError):
            transform(fixture().replace(STABLE_BEFORE, ""))

    def test_reject_missing_internal(self) -> None:
        with self.assertRaises(ValueError):
            transform(fixture().replace(INTERNAL_BEFORE, ""))

    def test_reject_duplicate_stable(self) -> None:
        with self.assertRaises(ValueError):
            transform(fixture() + STABLE_BEFORE)

    def test_reject_duplicate_internal(self) -> None:
        with self.assertRaises(ValueError):
            transform(fixture() + INTERNAL_BEFORE)

    def test_reject_import_drift(self) -> None:
        with self.assertRaises(ValueError):
            transform(fixture().replace("use rustc_public::CrateDef;", ""))

    def test_reject_already_migrated(self) -> None:
        with self.assertRaises(ValueError):
            transform(transform(fixture()))


if __name__ == "__main__":
    unittest.main()
