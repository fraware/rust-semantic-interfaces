"""Mutation controls for the exact, minimal Kani raw-name resolver correction."""
import unittest

from patch_kani import (
    INTERNAL_BEFORE, STABLE_BEFORE,
)
from p8_raw_fix import (
    AFTER, BEFORE, PUBLIC_AFTER, PUBLIC_BEFORE, render,
)


def source():
    return (
        "use rustc_public::CrateDef;\n"
        "    AssocItem, FnDef, GenericArgKind, GenericArgs, RigidTy, TraitDef, Ty, TyKind,\n"
        + "\n" + STABLE_BEFORE + "\n"
        + INTERNAL_BEFORE + "\n"
        + BEFORE + "\n"
    )


class RawNameFixTests(unittest.TestCase):
    def test_exact_legacy(self):
        actual = render(source(), "original")
        self.assertIn(AFTER, actual)
        self.assertIn(STABLE_BEFORE, actual)
        self.assertIn(INTERNAL_BEFORE, actual)
        self.assertNotIn(PUBLIC_AFTER, actual)

    def test_exact_public(self):
        actual = render(source(), "public")
        self.assertIn(AFTER, actual)
        self.assertIn(PUBLIC_AFTER, actual)
        self.assertNotIn(STABLE_BEFORE, actual)
        self.assertNotIn(INTERNAL_BEFORE, actual)
        self.assertNotIn(PUBLIC_BEFORE, actual)

    def test_reject_legacy_drift(self):
        with self.assertRaises(ValueError):
            render(source().replace(BEFORE, ""), "original")

    def test_reject_duplicate_old_matcher(self):
        with self.assertRaises(ValueError):
            render(source() + BEFORE, "public")

    def test_reject_drift_in_stable(self):
        with self.assertRaises(ValueError):
            render(source().replace(STABLE_BEFORE, ""), "public")

    def test_reject_drift_in_internal(self):
        with self.assertRaises(ValueError):
            render(source().replace(INTERNAL_BEFORE, ""), "public")

    def test_reject_invalid_mode(self):
        with self.assertRaises(ValueError):
            render(source(), "mixed")

    def test_reject_repeat_application(self):
        with self.assertRaises(ValueError):
            render(render(source(), "original"), "original")
        with self.assertRaises(ValueError):
            render(render(source(), "public"), "public")


if __name__ == "__main__":
    unittest.main()
