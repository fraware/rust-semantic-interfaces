"""Controls for the boundary between a runnable probe and a resolved observation."""
from pathlib import Path
import tempfile
import unittest

from observe import classify, locations


class Observations(unittest.TestCase):
    key = "p29_abc"
    output = ("running 1 test\nP28 completed 5 hits [0, 3]\n"
              "test model::p29_abc::p28_challenge ... ok\n"
              "test result: ok. 1 passed; 0 failed;\n")

    def test_partial(self):
        self.assertEqual(classify(self.output, 0, self.key, 2),
                         dict(status="missing coverage", hits=[0, 3], trials=5))

    def test_unreliable(self):
        for log, rc in ((self.output, 101), (self.output, 124),
                        (self.output.replace(self.key, "other"), 0),
                        (self.output+self.output, 0),
                        (self.output.replace("[0, 3]", "[3]"), 0),
                        (self.output.replace("5 hits", "0 hits"), 0)):
            with self.subTest(log=log, rc=rc):
                self.assertNotIn("hits", classify(log, rc, self.key, 2))

    def test_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root/"lib.rs").write_text("mod a { fn run() {} }\nmod b { fn run() {} }\nfn added() {}\n")
            def row(line, count):
                return {"count": count, "filenames": ["lib.rs"],
                        "regions": [[line, 12, line, 19, count, 0, 0, 0]]}
            data = {"data": [{"functions": [row(1, 0), row(2, 1), row(3, 10)]}]}
            seen = locations(root, data, "lib.rs", 2)
            self.assertEqual([(x["function"], x["line"]) for x in seen], [("run", 2)])
