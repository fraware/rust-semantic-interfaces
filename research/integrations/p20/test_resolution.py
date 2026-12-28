"""Counterexamples for the registered probe and the Cargo pilot."""
import json
from pathlib import Path
import tempfile
import unittest

from compatkit.resolution import CALL, local_error, replacements, resolve, selected
from cargo_binding import bind, target

OLD = "_2 = <File as fs2::FileExt>::lock(move _1) -> [return: bb1, unwind continue];"
NEW = "_2 = File::lock(move _1) -> [return: bb1, unwind continue];"


class Resolution(unittest.TestCase):
    def test_scoped(self):
        body = "fn observe(_1: File) -> bool {\n    " + OLD + "\n}\n"
        self.assertEqual(selected(body + body.replace("observe", "other"), "lock"),
                         "<File as fs2::FileExt>::lock")
        for mir in ("", body * 2, body.replace(OLD, NEW + "\n" + OLD)):
            with self.assertRaises(ValueError):
                selected(mir, "lock")

    def test_candidates(self):
        src = "fn observe(x: File) -> bool { x.lock() }\n"
        self.assertEqual(list(replacements(src, CALL.search(src), "Ext")),
                         [src.replace("x.lock()", call) for call in ("Ext::lock(x)", "Ext::lock(&x)")])
        self.assertIsNone(CALL.search(src.replace("x.lock()", "get().lock()")))

    def test_utf8_locality(self):
        src = "// Δ\nfn observe(x: File) -> bool { x.lock() }\n"
        start = src.encode().index(b"lock")
        span = dict(is_primary=True, file_name="probe.rs", byte_start=start, byte_end=start+4)
        d = dict(code=dict(code="E0308"), level="error", spans=[span])
        self.assertTrue(local_error([d], src, CALL.search(src)))
        span["file_name"] = "elsewhere.rs"
        self.assertFalse(local_error([d], src, CALL.search(src)))

    def test_pins(self):
        for pin in ("stable", "1.87.0"):
            with self.assertRaisesRegex(ValueError, "distinct"):
                resolve(Path("missing.rs"), pin, "1.87.0", "Ext", "", Path("unused"))

    def test_cargo_ambiguous(self):
        for mir in ("", OLD + "\n" + NEW, OLD.replace("_2 =", "unsupported")):
            with self.assertRaises(ValueError):
                target(mir, "lock")
        self.assertIsNone(bind(".", "", OLD, OLD, "lock"))

    def test_cargo_evidence(self):
        src = "// Δ\n    f.lock();\n"
        start = src.encode().index(b"lock")
        span = dict(file_name="src/lib.rs", byte_start=start, byte_end=start+4, is_primary=True)
        help_msg = dict(level="help", message="use \x60fs2::FileExt::lock(...)\x60")
        msg = dict(code=dict(code="unstable_name_collisions"), children=[help_msg], spans=[span])
        event = json.dumps(dict(reason="compiler-message", message=msg))
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "src/lib.rs"
            path.parent.mkdir()
            path.write_text(src)
            self.assertIn("+    fs2::FileExt::lock(&f);", bind(root, event, OLD, NEW, "lock"))
            for data in ("", event + "\n" + event, event.replace("src/", "../"),
                         event.replace("FileExt", "Other")):
                with self.assertRaises(ValueError):
                    bind(root, data, OLD, NEW, "lock")
            path.write_text(src.replace("lock", "lost"))
            with self.assertRaises(ValueError):
                bind(root, event, OLD, NEW, "lock")
