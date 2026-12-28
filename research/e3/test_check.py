"""Regression tests of diagnostic provenance; no compiler required."""
import json
import unittest
from check import matches

FILE = "guard-negative.rs"
MESSAGE = "evaluation panicked: E3 guard requires N >= 4"


def span(file, line, primary=False, expansion=None):
    return {"file_name": file, "line_start": line, "line_end": line,
            "is_primary": primary, "expansion": expansion}


def record(spans, code="E0080", msg=MESSAGE):
    return {"returncode": 1, "stderr": json.dumps({"level": "error",
            "code": {"code": code}, "message": msg, "spans": spans})}


class DiagnosticTests(unittest.TestCase):
    def test_direct_primary(self):
        self.assertTrue(matches(record([span(FILE, 13, True)]), False, "E0080", FILE, 13))

    def test_primary_macro_chain(self):
        local = span(FILE, 13)
        mid = span("macros.rs", 10, expansion={"span": local})
        primary = span("panic.rs", 61, True, {"span": mid})
        self.assertTrue(matches(record([primary]), False, "E0080", FILE, 13))

    def test_wrong_line(self):
        primary = span("panic.rs", 61, True, {"span": span(FILE, 14)})
        self.assertFalse(matches(record([primary]), False, "E0080", FILE, 13))

    def test_definition_site_not_invocation(self):
        primary = span("panic.rs", 61, True,
                       {"span": span("other.rs", 13), "def_site_span": span(FILE, 13)})
        self.assertFalse(matches(record([primary]), False, "E0080", FILE, 13))

    def test_secondary_span_not_enough(self):
        self.assertFalse(matches(record([span("panic.rs", 61, True), span(FILE, 13)]),
                                 False, "E0080", FILE, 13))

    def test_wrong_message(self):
        self.assertFalse(matches(record([span(FILE, 13, True)], msg="other error"),
                                 False, "E0080", FILE, 13))

    def test_nonconst_error_strict_primary(self):
        primary = span("panic.rs", 61, True, {"span": span(FILE, 13)})
        self.assertFalse(matches(record([primary], code="E0277"), False, "E0277", FILE, 13))


if __name__ == "__main__":
    unittest.main()
