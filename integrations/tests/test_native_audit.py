"""Independent native-result audit mutation controls for Kani and Clippy."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from integrations.native_audit import (
    NativeEvidenceError, extract_clippy_native, extract_kani_native, native_replay,
)


def clippy_event(reason, **options):
    return json.dumps({"reason": reason, **options})


def native_clippy(*, hits=1, package="pkg-a", site=5):
    events = [
        clippy_event(
            "compiler-message",
            package_id=package,
            message={
                "code": {"code": "clippy::len_zero"},
                "level": "warning",
                "spans": [{
                    "file_name": "src/lib.rs",
                    "line_start": site,
                    "column_start": 3,
                    "is_primary": True,
                }],
            },
        ) for _ in range(hits)
    ]
    events += [clippy_event("compiler-artifact"),
               clippy_event("build-finished", success=True)]
    return ("CARGO_CLIPPY_EXIT 0\n"
            "CARGO_CLIPPY_NATIVE_STDOUT_BEGIN\n"
            + "\n".join(events) + "\n"
            "CARGO_CLIPPY_NATIVE_STDERR_BEGIN\n")


def native_kani(*, verdict="SUCCESSFUL", status="SUCCESS", exit_code=0,
                harness="check_stub_trait_a_foo", source="83f4f74cbb13282c4353ba4413275dce918f98f2"):
    return (
        "KANI_NATIVE_COMMAND " +
        repr(["/tmp/kani", "/tmp/input.rs", "--harness", harness, "--exact"]) +
        "\nKANI_SOURCE_BLOB " + source +
        "\nKANI_NATIVE_EXIT " + str(exit_code) +
        "\nKANI_NATIVE_OUTPUT_BEGIN\n"
        "Checking harness test::" + harness + "...\n"
        "RESULTS:\nCheck 1: foo.assertion.1\n"
        "  - Status: " + status + "\n"
        "VERIFICATION:- " + verdict + "\n"
    )


class ClippyIndependentTests(unittest.TestCase):
    def replay(self, args, observed):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            logs = root / "logs" / "pin"
            logs.mkdir(parents=True)
            data = native_clippy(hits=2).replace("len_zero", "needless_return").encode()
            (logs / "case-check.stderr.txt").write_bytes(data)
            case = {"case": "check", "observed": observed, "execution": {
                "argv": ["python3", "probe.py", *args],
                "stderr_sha256": hashlib.sha256(data).hexdigest(),
            }}
            report = {"schema_version": 1, "variants": [{"id": "pin", "cases": [case]}]}
            (root / "report.json").write_text(json.dumps(report))
            return native_replay("clippy", root)

    def test_custom_lint_and_deduplicated_location(self):
        result = self.replay(["crate/Cargo.toml", "clippy::needless_return"], {
            "clippy::needless_return.present": True, "clippy::needless_return.count": 1})
        self.assertEqual(result["clippy_findings"][0]["sites"], [
            dict(package="pkg-a", file="src/lib.rs", line=5, column=3)])

    def test_cannot_substitute_an_absent_lint(self):
        with self.assertRaises(NativeEvidenceError):
            self.replay(["Cargo.toml", "clippy::needless_return"], {
                "clippy::len_zero.present": False, "clippy::len_zero.count": 0})

    def test_reject_unknown_alias(self):
        with self.assertRaises(NativeEvidenceError):
            self.replay(["other"], {"clippy::len_zero.present": False, "clippy::len_zero.count": 0})

    def test_alias_and_typed_counts(self):
        values = {"clippy::len_zero.present": False, "clippy::len_zero.count": 0}
        self.assertTrue(self.replay(["good"], values)["native_verified"])
        values["clippy::len_zero.count"] = False
        with self.assertRaises(NativeEvidenceError):
            self.replay(["good"], values)

    def test_numeric_success_rejected(self):
        with self.assertRaises(NativeEvidenceError):
            extract_clippy_native(native_clippy().replace('"success": true', '"success": 1'),
                                  "clippy::len_zero")

    def test_native_single_warning(self):
        self.assertEqual(extract_clippy_native(native_clippy(), "clippy::len_zero"), {
            "clippy::len_zero.present": True, "clippy::len_zero.count": 1,
        })

    def test_duplicates_from_two_cargo_targets_are_one_source_site(self):
        self.assertEqual(extract_clippy_native(native_clippy(hits=2), "clippy::len_zero")[
            "clippy::len_zero.count"], 1)

    def test_different_source_lines_count_as_two(self):
        a = native_clippy(hits=1)
        b = clippy_event("compiler-message", package_id="pkg-a", message={
            "code": {"code": "clippy::len_zero"}, "level": "warning",
            "spans": [{"file_name": "src/lib.rs", "line_start": 7,
                       "column_start": 3, "is_primary": True}],
        })
        changed = a.replace('{"reason": "compiler-artifact"', b + '\n{"reason": "compiler-artifact"')
        self.assertEqual(extract_clippy_native(changed, "clippy::len_zero")[
            "clippy::len_zero.count"], 2)

    def test_wrong_exit_is_not_a_valid_lint_result(self):
        with self.assertRaises(NativeEvidenceError):
            extract_clippy_native(native_clippy().replace("CARGO_CLIPPY_EXIT 0",
                                                          "CARGO_CLIPPY_EXIT 101"),
                                  "clippy::len_zero")

    def test_duplicate_native_boundaries_rejected(self):
        with self.assertRaises(NativeEvidenceError):
            extract_clippy_native(native_clippy() +
                                  "CARGO_CLIPPY_NATIVE_STDOUT_BEGIN\n", "clippy::len_zero")

    def test_missing_package_id_rejected(self):
        text = native_clippy().replace('"package_id": "pkg-a", ', "")
        with self.assertRaises(NativeEvidenceError):
            extract_clippy_native(text, "clippy::len_zero")

    def test_malformed_cargo_json_rejected(self):
        text = native_clippy().replace('{"reason": "compiler-artifact"}', "bad native JSON")
        with self.assertRaises(NativeEvidenceError):
            extract_clippy_native(text, "clippy::len_zero")


class KaniIndependentTests(unittest.TestCase):
    def test_native_passing_proof(self):
        self.assertEqual(extract_kani_native(native_kani(), "same_trait_foo"), {
            "kani.verification": "SUCCESSFUL", "kani.failed_property_present": False,
        })

    def test_actual_false_assertion_is_a_valid_failed_verification(self):
        text = native_kani(
            verdict="FAILED", status="FAILURE", exit_code=1,
            source="a" * 64,
        )
        self.assertEqual(extract_kani_native(text, "wrong_assertion"), {
            "kani.verification": "FAILED", "kani.failed_property_present": True,
        })

    def test_false_assertion_not_refuted_is_rejected(self):
        with self.assertRaises(NativeEvidenceError):
            extract_kani_native(native_kani(source="a" * 64), "wrong_assertion")

    def test_wrong_registered_harness_rejected(self):
        with self.assertRaises(NativeEvidenceError):
            extract_kani_native(native_kani(harness="check_stub_trait_a_bar"), "same_trait_foo")

    def test_wrong_original_source_blob_rejected(self):
        with self.assertRaises(NativeEvidenceError):
            extract_kani_native(native_kani(source="b" * 40), "same_trait_foo")

    def test_compiler_crash_is_not_a_proof_verdict(self):
        with self.assertRaises(NativeEvidenceError):
            extract_kani_native(native_kani() + "internal compiler error\n", "same_trait_foo")

    def test_failed_property_with_successful_verdict_rejected(self):
        with self.assertRaises(NativeEvidenceError):
            extract_kani_native(native_kani(status="FAILURE"), "same_trait_foo")

    def test_missing_native_property_rejected(self):
        with self.assertRaises(NativeEvidenceError):
            extract_kani_native(native_kani().replace("Check 1:", "Check X:"), "same_trait_foo")

    def test_duplicate_harness_rejected(self):
        with self.assertRaises(NativeEvidenceError):
            extract_kani_native(native_kani() + "Checking harness other...\n", "same_trait_foo")


if __name__ == "__main__":
    unittest.main()
