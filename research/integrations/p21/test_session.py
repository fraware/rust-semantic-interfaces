import json
import tempfile
import unittest

from session import record


class Session(unittest.TestCase):
    def simulate(self, answers, stamps):
        with tempfile.TemporaryFile(mode="w+") as stream:
            record(stream, "kit", "demo", 20, iter(stamps).__next__, lambda _: next(answers))
            stream.seek(0)
            return list(map(json.loads, stream))

    def test_accounting(self):
        rows = self.simulate(iter(["repair", "failed_attempt", "validate", "preserve"]), [2, 4, 9, 10, 15])
        self.assertEqual(sum(r["duration"] for r in rows), 13)
        self.assertEqual(rows[-1]["failed_attempts"], 1)
        self.assertEqual(rows[2]["stage"], "repair")

    def test_right_censor(self):
        rows = self.simulate(iter(["investigate", "migrate"]), [1, 6, 90])
        self.assertEqual(rows[-1]["action"], "timeout")
        self.assertEqual(sum(r["duration"] for r in rows), 20)
