"""Mutation controls for archived-base to proposed-head four-arm comparison."""
import hashlib
import io
import json
import unittest
from unittest.mock import patch
import zipfile

import proposed_compare as subject


def tests(n=18, failed=None):
    return "".join(
        f"test kani_middle::resolve::tests::case_{i:02} ... "
        + ("FAILED" if i == failed else "ok") + "\n"
        for i in range(n)
    )


def archive(*, count=18, duplicate=False):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("a/original.log", tests(count))
        z.writestr("a/public.log", tests(count))
        if duplicate:
            z.writestr("b/original.log", tests(count))
        z.writestr(
            "a/comparison.json",
            json.dumps({"selected_tests": count, "all_passed": True}),
        )
    return data.getvalue()


class ProposedTests(unittest.TestCase):
    def run_compare(self, data, a, b):
        with patch.object(subject, "ARCHIVE_SHA256", hashlib.sha256(data).hexdigest()):
            return subject.compare_evolution(data, a, b)

    def test_matched_four_arms(self):
        data = archive()
        result = self.run_compare(data, tests(), tests())
        self.assertEqual(result["matched_named_test_outcomes"], 72)

    def test_reject_wrong_checksum(self):
        with self.assertRaises(ValueError):
            subject.compare_evolution(archive(), tests(), tests())

    def test_reject_missing_case(self):
        with self.assertRaises(ValueError):
            self.run_compare(archive(), tests(17), tests(17))

    def test_reject_wrong_outcome(self):
        with self.assertRaises(ValueError):
            self.run_compare(archive(), tests(failed=0), tests(failed=0))

    def test_reject_duplicate_archive_member(self):
        with self.assertRaises(ValueError):
            self.run_compare(archive(duplicate=True), tests(), tests())

    def test_reject_wrong_historical_count(self):
        with self.assertRaises(ValueError):
            self.run_compare(archive(count=17), tests(17), tests(17))


if __name__ == "__main__":
    unittest.main()
