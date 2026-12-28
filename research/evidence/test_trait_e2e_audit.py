"""Mutation controls for independent archived verifier outcome checking."""
import hashlib
import unittest

from trait_e2e_audit import verify_log, select, audit_zip
import io
import zipfile

SUCCESS = """Checking harness foo...
RESULTS:
Check 1: assertion failed
    - Status: SUCCESS
VERIFICATION:- SUCCESSFUL
"""
FAIL = """Checking harness foo...
RESULTS:
Check 1: assertion failed
    - Status: FAILURE
VERIFICATION:- FAILED
"""


class ReplayControls(unittest.TestCase):
    def test_positive(self):
        verify_log(SUCCESS, "foo", True, 0)

    def test_negative(self):
        verify_log(FAIL, "foo", False, 1)

    def test_reject_wrong_harness(self):
        with self.assertRaises(ValueError):
            verify_log(SUCCESS, "bar", True, 0)

    def test_reject_duplicate_harness(self):
        with self.assertRaises(ValueError):
            verify_log(SUCCESS + "Checking harness foo...\n", "foo", True, 0)

    def test_reject_missing_check(self):
        with self.assertRaises(ValueError):
            verify_log(SUCCESS.replace("Check 1:", "Not a check:"), "foo", True, 0)

    def test_reject_failed_positive(self):
        with self.assertRaises(ValueError):
            verify_log(FAIL, "foo", True, 0)

    def test_reject_missing_failed_control(self):
        with self.assertRaises(ValueError):
            verify_log(SUCCESS, "foo", False, 1)

    def test_reject_compiler_crash(self):
        with self.assertRaises(ValueError):
            verify_log(SUCCESS + "internal compiler error", "foo", True, 0)

    def test_reject_wrong_artifact_hash(self):
        with self.assertRaises(ValueError):
            audit_zip(b"garbage", experiment="P2", expected_sha="0" * 64,
                      kani_commit="k", rust_commit="r")

    def test_zip_member_ambiguity(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            z.writestr("a/original/results.json", "{}")
            z.writestr("b/original/results.json", "{}")
        with zipfile.ZipFile(io.BytesIO(data.getvalue())) as z:
            with self.assertRaises(ValueError):
                select(z, "original/results.json")


if __name__ == "__main__":
    unittest.main()
