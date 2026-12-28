"""Negative mutation controls for Kani proof-result acceptance."""
import unittest

from e2e_compare import assess, compare
from e2e_cases import CASES, KANI_SHA

SUCCESS = """Checking harness checks::check_one...
RESULTS:
Check 1: checks.assertion.1
         - Status: SUCCESS
VERIFICATION:- SUCCESSFUL
"""
FAILURE = """Checking harness checks::check_one...
RESULTS:
Check 1: checks.assertion.1
         - Status: FAILURE
VERIFICATION:- FAILED
"""


def summary(arm: str) -> dict:
    rows = [
        {"case": c.label, "harness": c.harness, "expected_success": True,
         "source_hash": "src", "observed": "SUCCESSFUL"}
        for c in CASES
    ]
    rows.append({"case": "negative_stub_assertion",
                 "harness": "check_stub_trait_a_foo",
                 "expected_success": False,
                 "source_hash": "neg", "observed": "FAILED"})
    return {"arm": arm, "kani_commit": KANI_SHA,
            "compiler_binary_sha256": "sha256", "cases": rows}


class VerdictTests(unittest.TestCase):
    def test_positive(self):
        self.assertEqual(assess(SUCCESS, 0, "check_one", True), "SUCCESSFUL")

    def test_negative_control(self):
        self.assertEqual(assess(FAILURE, 1, "check_one", False), "FAILED")

    def test_ice(self):
        with self.assertRaises(ValueError):
            assess(SUCCESS + "internal compiler error", 0, "check_one", True)

    def test_missing_check(self):
        with self.assertRaises(ValueError):
            assess(SUCCESS.replace("Check 1:", "No check:"), 0, "check_one", True)

    def test_vacuous(self):
        with self.assertRaises(ValueError):
            assess(SUCCESS.replace("Status: SUCCESS", ""), 0, "check_one", True)

    def test_wrong_harness(self):
        with self.assertRaises(ValueError):
            assess(SUCCESS, 0, "different", True)

    def test_bad_exit(self):
        with self.assertRaises(ValueError):
            assess(SUCCESS, 1, "check_one", True)

    def test_negative_missing_failed_property(self):
        with self.assertRaises(ValueError):
            assess(FAILURE.replace("Status: FAILURE", "Status: SUCCESS"),
                   1, "check_one", False)

    def test_duplicate_verdict(self):
        with self.assertRaises(ValueError):
            assess(SUCCESS + "\nVERIFICATION:- SUCCESSFUL", 0, "check_one", True)

    def test_matched_manifest(self):
        self.assertEqual(compare(summary("original"), summary("public"))[
            "matched_verification_outcomes"], len(CASES) + 1)

    def test_missing_case(self):
        b = summary("public")
        b["cases"].pop()
        with self.assertRaises(ValueError):
            compare(summary("original"), b)

    def test_mismatched_target_source(self):
        b = summary("public")
        b["cases"][0]["source_hash"] = "different"
        with self.assertRaises(ValueError):
            compare(summary("original"), b)

    def test_mismatched_outcome(self):
        b = summary("public")
        b["cases"][0]["observed"] = "FAILED"
        with self.assertRaises(ValueError):
            compare(summary("original"), b)


if __name__ == "__main__":
    unittest.main()
