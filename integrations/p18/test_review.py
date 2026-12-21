"""Offline driver and refusal checks on preserved Cargo evidence."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from compatkit.observations import classify, compare, scan


class ReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "stream"
        self.out = self.root / "result"
        with ZipFile("evidence/p17/repeat-downstream-0-17444600177.zip") as archive:
            items = archive.read("diagnosis-1.90.0.out").splitlines()
        self.event = next(json.loads(x) for x in items if b'"clippy::manual_is_multiple_of"' in x)
        self.finished = json.loads(items[-1])
        self.enterContext(redirect_stdout(StringIO()))

    def review(self, *events):
        self.src.write_text("".join(json.dumps(x) + "\n" for x in events))
        return scan(self.src, self.out)

    def test_duplicates(self):
        self.assertEqual(self.review(self.event, self.event, self.finished), 1)
        self.assertEqual(len(list(self.out.glob("*.rs"))), 1)

    def test_conflict(self):
        other = json.loads(json.dumps(self.event))
        span = next(s for c in other["message"]["children"] for s in c["spans"]
                    if s.get("suggested_replacement") is not None)
        span["suggested_replacement"] = "different"
        with self.assertRaises(ValueError):
            self.review(self.event, other, self.finished)

    def test_truncation(self):
        for events in [(), (self.event,), (self.finished, self.event)]:
            with self.assertRaises(ValueError):
                self.review(*events)

    def test_failed_build(self):
        self.finished["success"] = False
        self.assertEqual(self.review(self.event, self.finished), 2)

    def test_uncertain_suggestion(self):
        for child in self.event["message"]["children"]:
            for span in child["spans"]:
                span["suggestion_applicability"] = "MaybeIncorrect"
        self.assertEqual(self.review(self.event, self.finished), 2)
        self.assertFalse(list(self.out.glob("*.rs")))

    def test_literal_scope(self):
        for divisor in ("2", "64usize", "1_000u64"):
            self.assertEqual(classify("manual_is_multiple_of", f"x % {divisor} != 0"), "literal_control")
        for divisor in ("d", "ALIGN", "0", "(x * y)"):
            self.assertEqual(classify("manual_is_multiple_of", f"x % {divisor} == 0"), "zero_divisor")

    def test_paired(self):
        self.review(self.event, self.finished)
        path = self.out / "review.json"
        row = json.loads(path.read_text())["findings"][0]
        site = row["id"]
        streams = [self.root / str(i) for i in range(4)]
        raw = "".join(f"{site} {x} {y} 0\n" for x, y in row["inputs"])
        for stream in streams:
            stream.write_text(raw)
        self.assertEqual(compare(path, site, streams), 0)
        changed = raw.replace(" 0\n", " panic\n", 1)
        streams[1].write_text(changed)
        with self.assertRaises(ValueError):
            compare(path, site, streams)
        streams[2].write_text(changed)
        self.assertEqual(compare(path, site, streams), 1)
        for bad in (raw[:-4], raw.replace(site, "wrong"), raw + raw, raw.replace(" 0\n", " ok\n")):
            streams[0].write_text(bad)
            with self.assertRaises(ValueError):
                compare(path, site, streams)
