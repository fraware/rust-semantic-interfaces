"""Negative mutation tests for trace and fault-injection transform."""
import unittest
from unittest.mock import patch
from patch_kani import INTERNAL_BEFORE, STABLE_BEFORE
from p5_patch import (
    LEGACY_ENTRY, STABLE_ENTRY, FAULT_LEGACY, FAULT_STABLE,
    PROBE_LEGACY, PROBE_STABLE, variant,
)


def fixture():
    return (
        "use rustc_public::CrateDef;\n"
        "    AssocItem, FnDef, GenericArgKind, GenericArgs, RigidTy, TraitDef, Ty, TyKind,\n"
        + STABLE_ENTRY + "\n" + STABLE_BEFORE + "\n"
        + LEGACY_ENTRY + "\n" + INTERNAL_BEFORE + "\n"
    )


class TransformTests(unittest.TestCase):
    def test_trace_both(self):
        value = variant(fixture(), "probe")
        self.assertIn(PROBE_STABLE, value)
        self.assertIn(PROBE_LEGACY, value)
        self.assertEqual(value.count("P5_CALL"), 2)

    def test_fault_stable_only(self):
        value = variant(fixture(), "fault_stable")
        self.assertIn(FAULT_STABLE, value)
        self.assertNotIn(FAULT_LEGACY, value)

    def test_fault_legacy_only(self):
        value = variant(fixture(), "fault_legacy")
        self.assertIn(FAULT_LEGACY, value)
        self.assertNotIn(FAULT_STABLE, value)

    def test_reject_unknown_mode(self):
        with self.assertRaises(ValueError):
            variant(fixture(), "invalid")

    def test_reject_missing_function(self):
        with self.assertRaises(ValueError):
            variant(fixture().replace(LEGACY_ENTRY, ""), "probe")

    def test_reject_duplicate_function(self):
        with self.assertRaises(ValueError):
            variant(fixture() + STABLE_ENTRY, "probe")

    def test_reject_mutated_upstream_block(self):
        with self.assertRaises(ValueError):
            variant(fixture().replace(STABLE_BEFORE, ""), "probe")

    def test_reject_already_instrumented(self):
        with self.assertRaises(ValueError):
            variant(variant(fixture(), "probe"), "probe")


if __name__ == "__main__":
    unittest.main()
