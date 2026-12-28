"""Mutation controls for independent P9 original-Kani-log acceptance."""
import io
import unittest
import zipfile

from p9_typed_replay import (
    audit_zip, binary_sha, regression_cases, semantic_cases,
    source_line, verify_selection
)
from trait_e2e_audit import verify_log


def zip_with(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for path, content in entries.items():
            archive.writestr(path, content)
    return io.BytesIO(data.getvalue())


class TypedReplayControls(unittest.TestCase):
    def test_bad_original_digest(self):
        with self.assertRaises(ValueError):
            audit_zip(b"invalid", profile="november", checksum="0" * 64,
                      kani="wrong", rust="wrong")

    def test_missing_semantic_records(self):
        with zipfile.ZipFile(zip_with({})) as archive:
            with self.assertRaises(ValueError):
                semantic_cases(archive, "original", "Kani", "binary")

    def test_missing_regression_records(self):
        with zipfile.ZipFile(zip_with({})) as archive:
            with self.assertRaises(ValueError):
                regression_cases(archive, "public", "Kani", "binary")

    def test_source_record_mismatch(self):
        with zipfile.ZipFile(zip_with({"path-public.tsv": "wrong"})) as archive:
            with self.assertRaises(ValueError):
                source_line(archive, "path-public.tsv", ["expected"])

    def test_unknown_binary_variant(self):
        with zipfile.ZipFile(zip_with({})) as archive:
            with self.assertRaises(ValueError):
                binary_sha(archive, "unknown")

    def test_wrong_harness_selector(self):
        with self.assertRaises(ValueError):
            verify_selection(["kani", "--harness", "unqualified_default_contract",
                              "--exact"], "qualified_default_contract")

    def test_missing_exact_filter(self):
        with self.assertRaises(ValueError):
            verify_selection(["kani", "--harness", "raw_alpha_only"], "raw_alpha_only")

    def test_no_proof_check(self):
        with self.assertRaises(ValueError):
            verify_log("Checking harness raw_alpha_only...\nVERIFICATION:- SUCCESSFUL",
                       "raw_alpha_only", True, 0)

    def test_vacuous_negative(self):
        with self.assertRaises(ValueError):
            verify_log(
                "Checking harness wrong_target_leak...\nCheck 1: a\n"
                " - Status: SUCCESS\nVERIFICATION:- SUCCESSFUL",
                "wrong_target_leak", False, 1
            )

    def test_no_accepted_compiler_crash(self):
        with self.assertRaises(ValueError):
            verify_log(
                "Checking harness method_generics...\nCheck 1: a\n"
                " - Status: SUCCESS\nVERIFICATION:- SUCCESSFUL\ninternal compiler error",
                "method_generics", True, 0
            )


if __name__ == "__main__":
    unittest.main()
