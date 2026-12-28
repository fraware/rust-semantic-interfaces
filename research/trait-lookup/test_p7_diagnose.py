"""Negative controls for P7 exact source instrumentation."""
import unittest
from p7_diagnose import BASE, LEGACY, TRACE_BASE, TRACE_LEGACY, instrument


class DiagnosticsTests(unittest.TestCase):
    def fixture(self):
        return "before\n" + BASE + "\nmid\n" + LEGACY + "\nafter\n"

    def test_exact(self):
        s = instrument(self.fixture())
        self.assertIn(TRACE_BASE, s)
        self.assertIn(TRACE_LEGACY, s)

    def test_missing_stable(self):
        with self.assertRaises(ValueError):
            instrument(self.fixture().replace(BASE, ""))

    def test_missing_legacy(self):
        with self.assertRaises(ValueError):
            instrument(self.fixture().replace(LEGACY, ""))

    def test_duplicated_anchor(self):
        with self.assertRaises(ValueError):
            instrument(self.fixture() + LEGACY)

    def test_no_repeat(self):
        with self.assertRaises(ValueError):
            instrument(instrument(self.fixture()))


if __name__ == "__main__":
    unittest.main()
