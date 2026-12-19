"""Adversarial controls for the real Cargo Clippy JSON diagnostic adapter."""
import json
import unittest
from integrations.clippy.probe import extract_diagnostics, LINT


def event(reason, **extra):
    return json.dumps({"reason": reason, **extra})


def stream(*codes, columns=None):
    if columns is None:
        columns = [5] * len(codes)
    parts = [
        event("compiler-message", message={
            "level": "warning",
            "code": {"code": code},
            "message": "diagnostic",
            "spans": [{
                "is_primary": True,
                "file_name": "src/lib.rs",
                "line_start": 5,
                "column_start": column,
            }],
        }) for code, column in zip(codes, columns, strict=True)
    ]
    parts += [event("compiler-artifact", target={}),
              event("build-finished", success=True)]
    return "\n".join(parts) + "\n"


class ClippyAdapterTests(unittest.TestCase):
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
            message={"level":"error", "code":{"code":"E0308"}, "message":"wrong type"}
        )
        with self.assertRaises(ValueError):
            extract_diagnostics(error + "\n" + stream(LINT))


if __name__ == "__main__":
    unittest.main()
