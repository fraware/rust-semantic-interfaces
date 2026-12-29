"""Exercise the timer and scoring with synthetic task data only."""
import contextlib
import io
import unittest

from review import collect, display, score, validate


class FieldPilot(unittest.TestCase):
    def test_timing(self):
        view = dict(present=True, edits=[], messages=["detail"], children=[])
        task = dict(id="x", context="change", before=view, after=view)
        validate([task, dict(task, id="y")])
        self.assertNotIn("messages", display(task, "reduced")["after"])
        prompts = iter(["pause", "", "full", "act"])
        ticks = iter([1, 4, 9, 12])
        with contextlib.redirect_stdout(io.StringIO()):
            row = collect(task, "reduced", lambda _: next(prompts), lambda: next(ticks))
        self.assertEqual(row["active_seconds"], 6)
        self.assertTrue(row["escalated"])
        with self.assertRaises(ValueError):
            validate([task, task])

    def test_incomplete(self):
        rows = [dict(assignment={"x": "reduced", "y": "full"}),
                dict(id="x", arm="reduced", decision="accept", active_seconds=1, escalated=False)]
        key = {"x": "act", "y": "accept"}
        self.assertIsNone(score(rows, key)["reduced_minus_full_seconds"])
        rows.append(dict(id="y", arm="full", decision="accept", active_seconds=3, escalated=False))
        result = score(rows, key)
        self.assertEqual(result["reduced_minus_full_seconds"], -2)
        self.assertTrue(result["reduced"]["missed"])
        rows[-1]["decision"] = "abandoned"
        self.assertIsNone(score(rows, key)["reduced_minus_full_seconds"])
