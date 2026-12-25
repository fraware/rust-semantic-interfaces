import unittest

from audit import classify, status, Log
from paths import compare, probe, relational

OLD = b"fn choose(x: bool) -> u8 { if x { 7 } else { 0 } }"
NEW = OLD.replace(b" 0 ",b" 1 ")


def marker(key, value):
    return f' - Status: {value}\n - Description: "{key}"\n'


class Probes(unittest.TestCase):
    def test_select_else(self):
        data, info = probe(OLD,NEW)
        self.assertIn(b'else { kani::cover!(true, "P295_ENTER");',data)
        self.assertNotIn(b"assume(false)",data)
        self.assertFalse(info["cut"])

    def test_both_branches(self):
        for changed in (NEW,OLD.replace(b"7",b"6")):
            data, info = probe(OLD,changed,first_call=True)
            self.assertTrue(info["cut"])
            self.assertEqual(data.count(b"assume(false)"),2)
            then, other = data.split(b"else")
            self.assertEqual(b"P295_ENTER" in other,changed==NEW)
            self.assertEqual(b"P295_ENTER" in then,changed!=NEW)

    def test_changed_guard(self):
        data, info = probe(OLD,OLD.replace(b"if x",b"if !x"),first_call=True)
        self.assertFalse(info["cut"])
        self.assertLess(data.index(b"P295_ENTER"),data.index(b"if x"))

    def test_mismatch(self):
        for left,right in ((OLD,OLD),(OLD,NEW+b" // drift"),(OLD+OLD,NEW+NEW),
                           (OLD,b"fn bad("),(OLD,NEW.replace(b"u8",b"u16")),
                           (b"#[test] "+OLD,b"#[test] "+NEW),
                           (OLD+b"fn g(){1}",NEW+b"fn g(){2}")):
            with self.assertRaises(ValueError):
                compare(left,right)

    def test_marker_collision(self):
        with self.assertRaises(ValueError):
            probe(OLD,NEW.replace(b" 1 ",b" P295_ENTER "))

    def test_return_old(self):
        paired = relational(OLD,NEW,"eq")
        self.assertIn(b"P295_DIFFERENT",paired)
        self.assertIn(b"; p295_old ",paired)
        with self.assertRaises(ValueError):
            relational(OLD,NEW,"unknown")

    def test_marker_ambiguity(self):
        for text in ("",marker("X","SUCCESS")*2):
            with self.assertRaises(ValueError):
                status(text,"X")

    def test_vacuity(self):
        entry = marker("P295_ENTER","SATISFIED")
        pair = marker("P295_COMPARE","SATISFIED")+marker("P295_DIFFERENT","UNREACHABLE")
        with self.assertRaises(ValueError):
            classify(entry,pair)

    def test_mismatched_paths(self):
        entry = marker("P295_ENTER","UNREACHABLE")
        pair = marker("P295_COMPARE","SATISFIED")+marker("P295_DIFFERENT","SUCCESS")
        with self.assertRaises(ValueError):
            classify(entry,pair)

    def test_bad_digest(self):
        with self.assertRaisesRegex(ValueError,"path-old"):
            Log("path-old",{"digest":"0"*64})
