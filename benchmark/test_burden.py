"""Preserve excluded trials and expose the cost of dropping edit information."""
import unittest
from burden import compare
from natural import single_edit


class BurdenTests(unittest.TestCase):
    def test_loss(self):
        a = dict(present=True, edits=["x"], messages=["first"])
        b = dict(present=True, edits=["y"], messages=["second"])
        c = dict(present=False, edits=[], messages=[])
        self.assertEqual(compare([{1: a}, {1: b}, {1: c}, {1: None}]),
                         dict(pairs=2, excluded=1, full=2, compact=2, reduced=1, edit_changes_hidden=1))

    def test_byte_ranges(self):
        word = "é + 2".encode()
        span = dict(byte_start=5, byte_end=6, suggested_replacement="3",
                    suggestion_applicability="MachineApplicable", file_name="src/lib.rs")
        hit = dict(children=[dict(spans=[span])])
        self.assertEqual(single_edit([hit], word)[0], "é + 3".encode())
        self.assertIsNone(single_edit([hit, hit], word))
        span["file_name"] = "elsewhere.rs"
        self.assertIsNone(single_edit([hit], word))

    def test_historical_replay(self):
        import json
        from pathlib import Path
        from outcomes import verify
        rows = json.loads(Path(__file__).with_name("outcomes.json").read_text())["MIGRATION"]
        self.assertEqual(len(rows), 15)
        for row in rows:
            for command in ("check", "clippy", "test"):
                row[command]["seconds"] = 0.001
        verify("MIGRATION", rows)
        with self.assertRaises(RuntimeError):
            verify("MIGRATION", rows[:-1])
        rows[0]["check"]["exit"] = 101
        with self.assertRaises(RuntimeError):
            verify("MIGRATION", rows)
