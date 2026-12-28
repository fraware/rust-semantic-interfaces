"""Mutation controls for P6 cross-arm result acceptance."""
import unittest
from p6_compare import check
from p6_run import CASES, FIXTURE_BLOB


def fixture(arm):
    return {
        "arm": arm, "kani_sha": "9bf41c80c4f6aa222b437f0bcf80d15c632b2867",
        "fixture_git_blob": FIXTURE_BLOB, "compiler_sha256": arm,
        "cases": [
            {
                "harness": name, "should_pass": passed,
                "verdict": "SUCCESSFUL" if passed else "FAILED",
                "exit": 0 if passed else 1,
            } for name, passed in CASES
        ],
    }


class P6Controls(unittest.TestCase):
    def test_matched(self):
        self.assertTrue(check(fixture("original"), fixture("public"))["outcomes_match"])

    def test_wrong_arms(self):
        with self.assertRaises(ValueError):
            check(fixture("public"), fixture("original"))

    def test_missing_case(self):
        b = fixture("public")
        b["cases"].pop()
        with self.assertRaises(ValueError):
            check(fixture("original"), b)

    def test_mutated_fixture(self):
        b = fixture("public")
        b["fixture_git_blob"] = "mismatch"
        with self.assertRaises(ValueError):
            check(fixture("original"), b)

    def test_wrong_stubbing_expectation(self):
        b = fixture("public")
        b["cases"][-1]["verdict"] = "SUCCESSFUL"
        with self.assertRaises(ValueError):
            check(fixture("original"), b)

    def test_negative_exit_mismatch(self):
        b = fixture("public")
        b["cases"][-1]["exit"] = 0
        with self.assertRaises(ValueError):
            check(fixture("original"), b)

    def test_wrong_source_pin(self):
        b = fixture("public")
        b["kani_sha"] = "other"
        with self.assertRaises(ValueError):
            check(fixture("original"), b)

    def test_identical_executable_bytes(self):
        b = fixture("public")
        b["compiler_sha256"] = "original"
        with self.assertRaises(ValueError):
            check(fixture("original"), b)


if __name__ == "__main__":
    unittest.main()
