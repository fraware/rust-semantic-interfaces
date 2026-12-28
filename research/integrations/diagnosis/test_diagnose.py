"""Small refusal and source-identity controls for the diagnostic command."""
import json
from pathlib import Path
import tempfile
import unittest

from compatkit.diagnose import inventory, manifest_patch, parse_cargo, single_edit

BASE = '[package]\nname = "demo"\nversion = "1.0.0"\n'
SITE = dict(file_name="src/lib.rs", line_start=2, column_start=3, is_primary=True,
            byte_start=4, byte_end=8, suggestion_applicability="MachineApplicable",
            suggested_replacement="x.new()")


def diagnostic(**kwargs):
    return {"code": {"code": "clippy::example"}, "spans": [SITE],
            "children": [{"spans": [dict(SITE, **kwargs)]}]}


class Controls(unittest.TestCase):
    def test_patch_preserves_crlf_and_comments(self):
        old = BASE.replace("\n", "\r\n") + "# comment\r\n"
        self.assertEqual(manifest_patch(old, "1.86.0"),
                         old.replace("name =", 'rust-version = "1.86"\r\nname ='))

    def test_patch_level_floor(self):
        self.assertIn('rust-version = "1.85.1"', manifest_patch(BASE, "1.85.1"))

    def test_policy_and_workspace_refusal(self):
        for suffix in ('rust-version = "1.80"', '[workspace]', 'workspace = ".."', 'edition = 2021\n[workspace]'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                manifest_patch(BASE + suffix, "1.86.0")

    def test_ambiguous_header(self):
        with self.assertRaises(ValueError):
            manifest_patch(BASE + 'description = """\n[package]\n"""\n', "1.86.0")

    def test_duplicate_target(self):
        self.assertEqual(single_edit([diagnostic()] * 2, {"src/lib.rs"}),
                         single_edit([diagnostic()], {"src/lib.rs"}))

    def test_reject_unsafe_edits(self):
        for kwargs in (dict(file_name="../lib.rs"), dict(expansion={"macro": "x"}),
                       dict(suggestion_applicability="MaybeIncorrect"), dict(suggested_replacement=None)):
            with self.subTest(change=kwargs), self.assertRaises(ValueError):
                single_edit([diagnostic(**kwargs)], {"src/lib.rs"})

    def test_multiple_changes(self):
        with self.assertRaises(ValueError):
            single_edit([diagnostic(), diagnostic(byte_start=10)], {"src/lib.rs"})
        item = diagnostic()
        item["children"] *= 2
        with self.assertRaises(ValueError):
            single_edit([item], {"src/lib.rs"})

    def test_crash_and_malformed_builds(self):
        good = b'{"reason":"compiler-artifact"}\n{"reason":"build-finished","success":true}\n'
        self.assertEqual(parse_cargo(good, 0), [])
        for raw, rc in ((good, 101), (good + good, 0), (b'{}', 0), (b'null', 0),
                        (b'broken', 0), (good.replace(b'true', b'1'), 0),
                        (good.replace(b'true', b'false'), 101)):
            with self.subTest(rc=rc, raw=raw), self.assertRaises(ValueError):
                parse_cargo(raw, rc)

    def test_symlink_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "link").symlink_to(root.parent)
            with self.assertRaises(ValueError):
                inventory(root)
