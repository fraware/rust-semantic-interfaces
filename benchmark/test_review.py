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
                dict(id="x", arm="reduced", decision="accept", active_seconds=1, paused_seconds=0, escalated=False)]
        key = {"x": "act", "y": "accept"}
        self.assertIsNone(score(rows, key)["reduced_minus_full_seconds"])
        rows.append(dict(id="y", arm="full", decision="accept", active_seconds=3, paused_seconds=0, escalated=False))
        result = score(rows, key)
        self.assertEqual(result["reduced_minus_full_seconds"], -2)
        self.assertTrue(result["reduced"]["missed"])
        rows[-1]["decision"] = "abandoned"
        self.assertIsNone(score(rows, key)["reduced_minus_full_seconds"])

    def test_interrupted_pause(self):
        ticks = iter([1, 4, 9, 12])
        def stop(prompt):
            if prompt.startswith("Press"):
                raise EOFError
            return "pause"
        with contextlib.redirect_stdout(io.StringIO()):
            row = collect(dict(id="x", context="trial", before={}, after={}),
                          "full", stop, lambda: next(ticks))
        self.assertEqual((row["decision"], row["paused_seconds"], row["active_seconds"]),
                         ("abandoned", 5, 6))

    def test_bad_evidence(self):
        key = {"a": "act", "b": "accept"}
        header = dict(assignment={"a": "full", "b": "reduced"})
        row = dict(id="a", arm="full", active_seconds=1, paused_seconds=0,
                   escalated=False, decision="act")
        for bad in (-1, float("nan"), float("inf"), True, "2"):
            with self.assertRaises(ValueError):
                score([header, dict(row, active_seconds=bad)], key)
        with self.assertRaises(ValueError):
            score([header, dict(row, escalated=True)], key)

    def test_packet_binding(self):
        import json
        from pathlib import Path
        import tempfile
        from unittest.mock import patch
        from review import run, score_files
        view = dict(present=False, edits=[], messages=[], children=[])
        with tempfile.TemporaryDirectory() as tmp:
            packet, session, labels = [Path(tmp) / s for s in ("packet", "session", "labels")]
            packet.write_text(json.dumps([dict(id=i, context="trial", before=view, after=view)
                                          for i in ("x", "y")]))
            labels.write_text('{"x":"accept","y":"act"}')
            with patch("review.collect", side_effect=lambda t, a: dict(
                    id=t["id"], arm=a, decision="accept", active_seconds=1,
                    paused_seconds=0, escalated=False)):
                run(packet, session)
            self.assertEqual(score_files(session, labels, packet)["reduced_minus_full_seconds"], 0)
            packet.write_text(packet.read_text() + " ")
            with self.assertRaises(ValueError):
                score_files(session, labels, packet)
