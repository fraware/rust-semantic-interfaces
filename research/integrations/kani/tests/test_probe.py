"""Independent negative controls for exact real Kani+CBMC outcome extraction."""
from pathlib import Path
import tempfile
import unittest

from integrations.kani.probe import CASES, extract_verdict, selected_fixture

POSITIVE = """Checking harness demo::check_stub_trait_a_foo...
RESULTS:
Check 1: kani::assertion.1
    - Status: SUCCESS
VERIFICATION:- SUCCESSFUL
"""
NEGATIVE = """Checking harness demo::check_stub_trait_a_foo...
RESULTS:
Check 1: kani::assertion.1
    - Status: FAILURE
VERIFICATION:- FAILED
"""


class KaniNativeVerifierTests(unittest.TestCase):
    def test_correct_positive_proof(self):
        self.assertEqual(
            extract_verdict(POSITIVE, 0, "check_stub_trait_a_foo"),
            ("SUCCESSFUL", False),
        )

    def test_correct_intentionally_failed_proof(self):
        self.assertEqual(
            extract_verdict(NEGATIVE, 1, "check_stub_trait_a_foo"),
            ("FAILED", True),
        )

    def test_missing_individual_check_rejected(self):
        with self.assertRaises(ValueError):
            extract_verdict(POSITIVE.replace("Check 1:", "Check X:"), 0,
                            "check_stub_trait_a_foo")

    def test_duplicate_selected_harness_rejected(self):
        with self.assertRaises(ValueError):
            extract_verdict(POSITIVE + "Checking harness demo::other...\n", 0,
                            "check_stub_trait_a_foo")

    def test_substring_harness_name_rejected(self):
        with self.assertRaises(ValueError):
            extract_verdict(POSITIVE, 0, "foo")

    def test_compiler_crash_rejected(self):
        with self.assertRaises(ValueError):
            extract_verdict(POSITIVE + "internal compiler error\n", 0,
                            "check_stub_trait_a_foo")

    def test_failed_proof_without_failed_property_rejected(self):
        with self.assertRaises(ValueError):
            extract_verdict(NEGATIVE.replace("FAILURE", "SUCCESS"), 1,
                            "check_stub_trait_a_foo")

    def test_nonzero_success_verdict_rejected(self):
        with self.assertRaises(ValueError):
            extract_verdict(POSITIVE, 101, "check_stub_trait_a_foo")

    def test_zero_exit_failed_verdict_rejected(self):
        with self.assertRaises(ValueError):
            extract_verdict(NEGATIVE, 0, "check_stub_trait_a_foo")

    def test_missing_final_verdict_rejected(self):
        with self.assertRaises(ValueError):
            extract_verdict(POSITIVE.replace("VERIFICATION:- SUCCESSFUL", ""), 0,
                            "check_stub_trait_a_foo")

    def test_ansi_colored_native_output_is_accepted(self):
        value = POSITIVE.replace("VERIFICATION:-", "\x1b[32mVERIFICATION:-\x1b[0m")
        self.assertEqual(extract_verdict(value, 0, "check_stub_trait_a_foo"),
                         ("SUCCESSFUL", False))

    def test_registered_source_and_harness_identities(self):
        self.assertEqual(len(CASES), 7)
        self.assertEqual(CASES["wrong_assertion"][2], "check_stub_trait_a_foo")
        self.assertEqual(CASES["same_trait_bar"][2], "check_stub_trait_a_bar")
        self.assertEqual(CASES["other_trait_bar"][2], "check_stub_trait_b_bar")


if __name__ == "__main__":
    unittest.main()
