"""Adversarial controls for the real Cargo Clippy JSON diagnostic adapter."""
import json
from pathlib import Path
import tempfile
import unittest
from integrations.clippy.probe import extract_diagnostics, LINT, _arguments


def event(reason, **extra):
    return json.dumps({"reason": reason, **extra})


def stream(*codes, columns=None, packages=None):
    if columns is None:
        columns = [5] * len(codes)
    if packages is None:
        packages = ["crate-a"] * len(codes)
    parts = [
        event("compiler-message", package_id=package, message={
            "level": "warning",
            "code": {"code": code},
            "message": "diagnostic",
            "spans": [{
                "is_primary": True,
                "file_name": "src/lib.rs",
                "line_start": 5,
                "column_start": column,
            }],
        }) for code, column, package in zip(codes, columns, packages, strict=True)
    ]
    parts += [event("compiler-artifact", target={}),
              event("build-finished", success=True)]
    return "\n".join(parts) + "\n"


class ClippyAdapterTests(unittest.TestCase):
    def test_reusable_selector_accepts_existing_cargo_manifest(self):
        with tempfile.TemporaryDirectory() as working:
            root = Path(working)
            file = root / "Cargo.toml"
            file.write_text("[package]\\nname = \\"example\\"\\nversion = \\"0.1.0\\"\\n")
            resolved, lint = _arguments(["Cargo.toml", "clippy::len_zero"], root)
            self.assertEqual(resolved, file.resolve())
            self.assertEqual(lint, LINT)

    def test_reusable_selector_rejects_non_cargo_file(self):
        with tempfile.TemporaryDirectory() as working:
            root = Path(working)
            (root / "fake.txt").write_text("wrong")
            with self.assertRaises(ValueError):
                _arguments(["fake.txt", "clippy::len_zero"], root)

    def test_real_native_positive_shape(self):
        hit, count, count_all = extract_diagnostics(stream(LINT))
        self.assertEqual((hit, count, count_all), (True, 1, 1))

    def test_no_lint_is_valid_negative_control(self):
        self.assertEqual(extract_diagnostics(stream()), (False, 0, 0))

    def test_unrelated_warning_does_not_spoof_selected_lint(self):
        self.assertEqual(extract_diagnostics(stream("clippy::unused_unit")), (False, 0, 1))

    def test_same_lint_repeated_by_cargo_target_is_one_source_finding(self):
        self.assertEqual(extract_diagnostics(stream(LINT, LINT)), (True, 1, 2))

    def test_distinct_source_locations_count_separately(self):
        self.assertEqual(
            extract_diagnostics(stream(LINT, LINT, columns=[5, 15])),
            (True, 2, 2),
        )

    def test_reject_selected_lint_missing_primary_location(self):
        malformed = event("compiler-message", package_id="crate-a", message={
            "level": "warning",
            "code": {"code": LINT},
            "message": "diagnostic",
            "spans": [],
        })
        with self.assertRaises(ValueError):
            extract_diagnostics(malformed + "\n" + stream())

    def test_distinct_cargo_packages_cannot_share_a_single_source_location(self):
        self.assertEqual(
            extract_diagnostics(stream(LINT, LINT, packages=["crate-a", "crate-b"])),
            (True, 2, 2),
        )

    def test_arbitrary_valid_clippy_lint_code(self):
        self.assertEqual(
            extract_diagnostics(stream("clippy::needless_borrow"), "clippy::needless_borrow"),
            (True, 1, 1),
        )

    def test_reject_untrusted_or_malformed_lint_selector(self):
        for lint in ("rustc::unknown", "clippy::len-zero", "clippy::len_zero; rm -rf /"):
            with self.subTest(lint=lint), self.assertRaises(ValueError):
                extract_diagnostics(stream(), lint)

    def test_missing_cargo_package_provenance(self):
        malformed = event("compiler-message", message={
            "level": "warning",
            "code": {"code": LINT},
            "message": "diagnostic",
            "spans": [],
        })
        with self.assertRaises(ValueError):
            extract_diagnostics(malformed + "\n" + stream())

    def test_reject_incomplete_cargo_output(self):
        with self.assertRaises(ValueError):
            extract_diagnostics(event("compiler-artifact", target={}))

    def test_reject_failing_build(self):
        with self.assertRaises(ValueError):
            extract_diagnostics(
                event("compiler-artifact") + "\n" +
                event("build-finished", success=False)
            )

    def test_reject_zero_compiler_artifacts(self):
        with self.assertRaises(ValueError):
            extract_diagnostics(event("build-finished", success=True))

    def test_reject_non_json_message(self):
        with self.assertRaises(ValueError):
            extract_diagnostics("not JSON\n" + stream())

    def test_reject_malformed_compiler_message(self):
        with self.assertRaises(ValueError):
            extract_diagnostics(
                event("compiler-message", message=None) + "\n" + stream()
            )

    def test_reject_duplicate_build_finished(self):
        with self.assertRaises(ValueError):
            extract_diagnostics(stream() + event("build-finished", success=True))

    def test_reject_compiler_error_even_with_matching_lint(self):
        error = event(
            "compiler-message",
            package_id="crate-a",
            message={"level":"error", "code":{"code":"E0308"}, "message":"wrong type"}
        )
        with self.assertRaises(ValueError):
            extract_diagnostics(error + "\n" + stream(LINT))


if __name__ == "__main__":
    unittest.main()
