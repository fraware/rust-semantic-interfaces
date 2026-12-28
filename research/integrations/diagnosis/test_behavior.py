"""Libtest accounting and matched comparison invariants."""
from pathlib import Path
import tempfile
import unittest

from compatkit.behavior import matched, parse_tests


def stream(state="ok", name="contract"):
    bad = int(state == "FAILED")
    header = "FAILED" if bad else "ok"
    return (f"running 1 test\ntest {name} ... {state}\n"
            f"test result: {header}. {int(state == 'ok')} passed; {bad} failed; "
            f"{int(state == 'ignored')} ignored; 0 measured; 0 filtered out; finished\n"
            ).encode(), 101 if bad else 0


class BehaviorTests(unittest.TestCase):
    def compare(self, *outputs):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            a, b = root / "a", root / "b"
            for src in (a, b):
                src.mkdir()
                (src / "input").write_text(src.name)
            calls = []
            targets = set()

            def run(label, pin, cwd, *args):
                self.assertEqual(pin, "1.90.0")
                self.assertEqual(cwd, root / "matched")
                targets.add(args[args.index("--target-dir") + 1])
                calls.append((cwd / "input").read_text())
                return outputs[len(calls) - 1]

            result = matched(run, a, b, "1.90.0", root)
            self.assertEqual(calls, list("abba"))
            self.assertEqual(len(targets), 4)
            return result

    def test_matched(self):
        good, bad = stream(), stream("FAILED")
        result = self.compare(good, bad, bad, good)
        self.assertEqual(result["status"], "regression")
        self.assertEqual(result["failed"], ["contract"])
        self.assertEqual(self.compare(*[good] * 4)["status"], "tests_passed")

    def test_ignored(self):
        self.assertEqual(self.compare(*[stream("ignored")] * 4)["status"], "no_tests")

    def test_inconclusive(self):
        a, b, c = stream(), stream("FAILED"), stream(name="other")
        for outputs in [(a, b, a, a), (b, a, a, b), (a, c, c, a), (a, a, a, b)]:
            with self.subTest(outputs=outputs), self.assertRaises(ValueError):
                self.compare(*outputs)

    def test_invalid_libtest(self):
        raw, _ = stream()
        for data, code in [(raw * 2, 0), (raw, 101), (raw.split(b"test result")[0], 0),
                           (raw.replace(b"1 passed", b"0 passed"), 0), (b"", 0)]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_tests(data, code)
