"""Mutation controls for independent archived P8 raw-verifier parsing."""
import io
import json
import unittest
import zipfile

from p8_raw_replay import audit_zip, record_source, parse_arm
from trait_e2e_audit import verify_log


class P8ReplayControls(unittest.TestCase):
    def test_bad_zip_digest(self):
        with self.assertRaises(ValueError):
            audit_zip(b"no", source="november", expected_sha="0" * 64,
                      upstream="bad", compiler="bad")

    def test_reject_empty_zip(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w"):
            pass
        with zipfile.ZipFile(io.BytesIO(b.getvalue())) as z:
            with self.assertRaises(ValueError):
                parse_arm(z, "original", "upstream")

    def test_reject_wrong_source(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("original-fix-source.tsv", "wrong")
        with zipfile.ZipFile(io.BytesIO(b.getvalue())) as z:
            with self.assertRaises(ValueError):
                record_source(z, "original-fix-source.tsv", "original", "sha", "commit")

    def test_reject_unknown_arm(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w"):
            pass
        with zipfile.ZipFile(io.BytesIO(b.getvalue())) as z:
            with self.assertRaises(ValueError):
                parse_arm(z, "unknown", "k")

    def test_reject_no_property(self):
        with self.assertRaises(ValueError):
            verify_log("Checking harness raw_alpha_only...\nVERIFICATION:- SUCCESSFUL",
                       "raw_alpha_only", True, 0)

    def test_reject_negative_with_successful_verdict(self):
        with self.assertRaises(ValueError):
            verify_log(
                "Checking harness wrong_target_leak...\nCheck 1: a\n"
                " - Status: SUCCESS\nVERIFICATION:- SUCCESSFUL",
                "wrong_target_leak", False, 1
            )

    def test_reject_false_harness_selection(self):
        with self.assertRaises(ValueError):
            verify_log(
                "Checking harness other...\nCheck 1: a\n"
                " - Status: SUCCESS\nVERIFICATION:- SUCCESSFUL",
                "raw_alpha_only", True, 0
            )


if __name__ == "__main__":
    unittest.main()
