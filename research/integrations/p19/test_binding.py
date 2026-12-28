"""Adversarial tests for local control recognition and scalar contract binding."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from compatkit.binding import bind, generate
from compatkit.observations import classify, scan


class Triage(unittest.TestCase):
    def risk(self, prefix, expression="x % d != 0"):
        return classify("manual_is_multiple_of", expression, prefix)

    def test_guard_truth_table(self):
        for op, connector, control in [("==", "||", True), ("!=", "&&", True),
                                       ("==", "&&", False), ("!=", "||", False)]:
            p = f"let d = y as u32; if d {op} 0 {connector} "
            self.assertEqual(self.risk(p), "guard_control" if control else "zero_divisor")

    def test_wrong_value_or_scope(self):
        for p in ["let d = y as usize; if z == 0 || ", "if d == 0 || ",
                  "let d = y as u8; if ready && d == 0 || ", "let d = y as u8; if d == 0 || f() || ",
                  "const d: u32 = 0; ", "// const d: u32 = 2; ", "const d: u8 = 2; let d = 0; "]:
            self.assertEqual(self.risk(p), "zero_divisor")
        self.assertEqual(self.risk("let d = y as u8; if d == 0 || ", "x % (d*d) == 0"), "zero_divisor")

    def test_clone(self):
        for binding, expected in [("let n: u32 = 4;", "primitive_control"),
                                  ("let n = 4;", "clone_effect"), ("let n: Item = 4;", "clone_effect")]:
            self.assertEqual(classify("clone_on_copy", "n.clone()", binding + " let copy = "), expected)

    def test_development_replay(self):
        rows = {}
        with ZipFile("evidence/p18/repeat-17446288742.zip") as archive, tempfile.TemporaryDirectory() as tmp:
            for case in json.loads(archive.read("results.json")):
                key = case["id"]
                source = Path(tmp) / "cargo"
                source.write_bytes(archive.read(key + "/diagnostic.out"))
                with redirect_stdout(io.StringIO()):
                    rows[key] = scan(source, Path(tmp) / key)
                if case["changed"]:
                    self.assertEqual(rows[key], 1)
        self.assertEqual(len(rows), 11)
        self.assertEqual({k for k, v in rows.items() if not v}, {"nxrt", "fuel", "classes"})


class Binding(unittest.TestCase):
    def test_safe_values(self):
        code = generate("fn x() {}", {"function": "x", "cases": [[[1], None], [[2], {"some": 3}]]})
        self.assertIn("assert_eq!(x(2), Some(3))", code)

    def test_explicit_float(self):
        spec = {"function": "ceil", "cases": [[[{"f64": 3.01}], {"f64": 4}]]}
        self.assertIn("ceil(3.01f64), 4.0f64", generate("fn ceil() {}", spec))
        for bad in (float("inf"), float("nan"), True, 2**53 + 1, "1.0;"):
            spec["cases"][0][1] = {"f64": bad}
            with self.assertRaises(ValueError):
                generate("fn ceil() {}", spec)

    def test_refusals(self):
        for cases in ([], [[[1], 0], [[1], 1]], [[[], True], [[2], False]],
                      [[[1.25], 2]], [[["run()"], True]], [[[2**128], "panic"]]):
            with self.assertRaises(ValueError):
                generate("fn f() {}", {"function": "f", "cases": cases})
        for src in ("", "fn f() {} fn f() {}", "fn f() {} fn compatkit_contract() {}"):
            with self.assertRaises(ValueError):
                generate(src, {"function": "f", "cases": [[[], 0]]})

    def test_duplicate_keys_and_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, spec, out = [Path(tmp) / x for x in ("src", "spec", "out")]
            src.write_text("fn f() {}")
            spec.write_text('{"function":"f","function":"f","cases":[[[],0]]}')
            with self.assertRaises(ValueError):
                bind(src, spec, out)
            spec.write_text('{"function":"f","cases":[[[],0]]}')
            out.write_text("keep")
            with self.assertRaises(FileExistsError):
                bind(src, spec, out)
            self.assertEqual(out.read_text(), "keep")
