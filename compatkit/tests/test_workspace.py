"""Contract tests for the Cargo JSON adapter and workspace scope."""
import tempfile
from pathlib import Path
import unittest

from compatkit.schema import read_plan
from compatkit.workspace import decide, prepare, require_lint

ART = {"reason": "compiler-artifact", "package_id": "id", "target": {"kind": ["lib"]}}
END = {"reason": "build-finished", "success": True}
MEMBERS = {"id": "engine"}
LINT = "clippy::needless_return"


def diagnostic(code, level="warning"):
    return {"reason": "compiler-message", "package_id": "id", "target": {"name": "engine"},
            "message": {"code": {"code": code}, "level": level,
                        "spans": [{"file_name": "src/lib.rs", "line_start": 3,
                                   "column_start": 8, "is_primary": True}]}}


class WorkspaceTest(unittest.TestCase):
    def test_registry(self):
        listing = "  clippy::needless-return  warn    description\nclippy::all clippy::needless-return"
        require_lint(listing, LINT)
        for invalid in ("clippy::all", "clippy::missing", "clippy::needless"):
            with self.assertRaises(ValueError):
                require_lint(listing, invalid)

    def test_bad_streams(self):
        for events in [[], [ART], [END], [ART, END, END], [END, ART],
                       [diagnostic("unknown_lints"), ART, END],
                       [diagnostic("E0308", "error"), ART, END]]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                decide(events, 0, MEMBERS, LINT)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            decide([ART, END], 0, {**MEMBERS, "other": "client"}, None)

    def test_coded_error(self):
        result = decide([diagnostic("E0308", "error"), dict(END, success=False)], 101, MEMBERS, None)
        self.assertFalse(result["accepted"])
        self.assertEqual(result["diagnostics"][0][2], "E0308")

    def test_deduplicate_targets(self):
        d = diagnostic(LINT)
        self.assertEqual(decide([d, d, ART, END], 0, MEMBERS, LINT)["diagnostics"],
                         [["engine", "engine", LINT, "src/lib.rs", 3, 8]])

    def test_manifest(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "cargo"
            root.mkdir()
            manifest = root / "Cargo.toml"
            manifest.touch()
            out = Path(work) / "result"
            with self.assertRaises(ValueError):
                prepare(manifest, "stable", "beta", LINT, out)
            (root / "Cargo.lock").touch()
            with self.assertRaises(ValueError):
                prepare(manifest, "stable", "beta", LINT, root / "trial")
            plan = read_plan(prepare(manifest, "stable", "beta", LINT, out))
            self.assertEqual([c.id for c in plan.cases], ["check", "clippy"])
