"""Regression checks for the evidence and independent scoring paths."""
import unittest
from audit import Run, compare, covers
from study import assign, score


class Evidence(unittest.TestCase):
    def test_duplicates(self):
        row = 'Check 1: a.cover.1\n - Status: SATISFIED\n - Description: "P27 entry"\n'
        with self.assertRaises(ValueError):
            covers(row+row)

    def test_cross_revision(self):
        with self.assertRaises(ValueError):
            compare(Run("partitions-old"),"new")

    def test_dependency(self):
        run = Run("partitions-old")
        run.data["Cargo.lock"] += b"\n"
        with self.assertRaises(ValueError):
            compare(run,"old")

    def test_wrong_failure(self):
        with self.assertRaises(ValueError):
            Run("trace-candidate").verify("family","p27_family","different")

    def test_zero_exit(self):
        run = Run("trace-candidate")
        run.data["valid.out"] = b""
        with self.assertRaises(ValueError):
            run.verify("valid","p27_family")


class Custody(unittest.TestCase):
    def setUp(self):
        self.pair = dict(case="dry-run",people=["a","b"])
        self.key = assign([self.pair])
        self.code = next(iter(self.key))
        self.sessions = {self.code:dict(first_exposure=True,elapsed_seconds=7,
                          events=[["failed_attempt",4],["validate",3]])}
        self.votes = {self.code:[dict(grader=i,grade="correct") for i in ("x","y")]}

    def test_assignment(self):
        self.assertEqual({a["arm"] for a in self.key.values()},{"native","kit"})
        with self.assertRaises(ValueError):
            assign([self.pair,self.pair])

    def test_all_costs(self):
        a,b = score(self.key,self.sessions,self.votes)
        self.assertEqual(a["time_to_validated_decision"],7)
        self.assertEqual(b["status"],"missing")
        self.sessions[self.code]["elapsed_seconds"] = 3
        with self.assertRaises(ValueError):
            score(self.key,self.sessions,self.votes)

    def test_masked_disagreement(self):
        self.votes[self.code][0]["grade"] = "incorrect"
        self.assertEqual(score(self.key,self.sessions,self.votes)[0]["status"],"disagreement")
        self.sessions[self.code]["first_exposure"] = False
        self.assertEqual(score(self.key,self.sessions,self.votes)[0]["status"],"prior_exposure")
