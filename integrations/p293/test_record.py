"""Adversarial checks on one actual output record."""
import unittest
import zipfile

from audit import DATA, read_run


class Evidence(unittest.TestCase):
    def setUp(self):
        with zipfile.ZipFile(DATA/"final-felis.zip") as z:
            path = next(n for n in z.namelist() if n.startswith("run0-") and
                        n.endswith("_guided.out") and z.read(n).count(b"P293 first ")==13)
            self.log = z.read(path).decode()
            self.key = path[5:-4]

    def test_budget(self):
        with self.assertRaisesRegex(ValueError,"budget"):
            read_run(self.log.replace("completed 512","completed 513"), self.key, 13)

    def test_wrong_test(self):
        with self.assertRaisesRegex(ValueError,"identity"):
            read_run(self.log, self.key+"x", 13)

    def test_no_first(self):
        lines = [s for s in self.log.splitlines() if not s.startswith("P293 first 0 ")]
        with self.assertRaisesRegex(ValueError,"mismatch"):
            read_run("\n".join(lines), self.key, 13)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"occurrence"):
            read_run(self.log+"\nP293 first 0 1\n", self.key, 13)

    def test_false_branch(self):
        with zipfile.ZipFile(DATA/"final-mudcrab.zip") as z:
            path = next(n for n in z.namelist() if n.startswith("run0-") and n.endswith(".out"))
            log = z.read(path).decode().replace(" true"," false")
        with self.assertRaisesRegex(ValueError,"one-sided"):
            read_run(log, path[5:-4], 1, helper=True)
