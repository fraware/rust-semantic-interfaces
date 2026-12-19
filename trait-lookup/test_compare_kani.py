"""Mutation tests for the Kani compiler unit-test outcome comparator."""
import unittest
from compare_kani import compare

SAMPLE = (
    "test kani_middle::resolve::tests::first ... ok\n"
    "test kani_middle::resolve::tests::second ... ok\n"
    "test result: ok. 2 passed; 0 failed\n"
)


class ComparisonTests(unittest.TestCase):
    def test_equal(self):
        self.assertEqual(compare(SAMPLE, SAMPLE)["selected_tests"], 2)

    def test_wrong_outcome(self):
        with self.assertRaises(ValueError):
            compare(SAMPLE, SAMPLE.replace("second ... ok", "second ... FAILED"))

    def test_missing(self):
        with self.assertRaises(ValueError):
            compare(SAMPLE, SAMPLE.replace(
                "test kani_middle::resolve::tests::second ... ok\n", ""
            ))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            compare(SAMPLE, SAMPLE + "test kani_middle::resolve::tests::first ... ok\n")

    def test_no_tests(self):
        with self.assertRaises(ValueError):
            compare("test result: ok. 0 passed", "test result: ok. 0 passed")


if __name__ == "__main__":
    unittest.main()
