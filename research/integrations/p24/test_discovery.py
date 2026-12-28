import unittest
from compatkit.discover import affected_tests, compare
from integrations.p24.study import allocate, blinded, report


def sample(**edits):
    return dict({"caller":"a/Fn=test","name":"read","declaration":"p/Fn=read",
                 "body":"p/Fn=read","macro":"false","line":"1"},**edits)


class Discovery(unittest.TestCase):
    def test_move(self):
        self.assertEqual(compare([sample()], [sample(line="2")])["groups"], {"same_family":1})

    def test_abstain(self):
        for row, expected in (([], "unpaired"), ([sample()]*2, "ambiguous"),
                              ([sample(body="?")],"unknown"), ([sample(macro="true")],"unknown")):
            self.assertEqual(compare([sample()],row)["groups"], {expected:1})

    def test_dependency(self):
        left = {"p":{"1"}}
        for versions, expected in (({"2"}, "dependency_review"), ({"1","2"}, "ambiguous_package")):
            self.assertEqual(compare([sample()],[sample()],left,{"p":versions})["groups"],{expected:1})

    def test_cycle(self):
        records = [sample(body="a/Fn=second"), sample(caller="a/Fn=second",body="a/Fn=test")]
        diff = compare(records+[sample(name="release")], records+[sample(name="release",body="q/Fn=x")])
        self.assertEqual(affected_tests(diff,"second: test\nnegative: test"),["second"])

    def test_no_root_names(self):
        with self.assertRaises(ValueError):
            affected_tests({"findings":[]},"")


class Study(unittest.TestCase):
    def setUp(self):
        self.roster = [dict(participant=str(i),incident="example",experience="regular",
                            fresh=True,consented=True) for i in range(4)]

    def test_invalid(self):
        for group in ([], self.roster[:1], self.roster*2,
                      [dict(r, fresh=False) for r in self.roster],
                      [dict(r, consented=False) for r in self.roster]):
            with self.assertRaises(ValueError):
                allocate(group)

    def test_blind_and_charge(self):
        plan = {r["trial"]:r for r in allocate(self.roster)}
        logs = {k:[dict(arm=v["arm"],case=k,action="failed_attempt",elapsed=5,duration=5,
                        budget=1800,stage="setup",failed_attempts=1),
                   dict(arm=v["arm"],case=k,action="preserve",elapsed=25,duration=20,
                        budget=1800,stage="setup",failed_attempts=1)] for k,v in plan.items()}
        for entry in blinded(plan,logs):
            self.assertEqual(set(entry), {"trial","incident","action"})
        grades = {k:dict(expected="preserve",validated=False) for k in plan}
        for arm in report(plan,logs,grades).values():
            self.assertEqual(arm["n"],2)
            self.assertEqual(arm["mean_capped_seconds"],1800)
            self.assertEqual(arm["failed_attempts"],2)
            self.assertEqual(arm["recorded_stage_seconds"],{"setup":50})
