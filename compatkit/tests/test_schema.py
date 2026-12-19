"""Adversarial tests for manifest and consumer-output trust boundaries."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from compatkit.schema import (
    ContractError, canonical, load_json, read_consumer_output, read_plan,
)


def valid() -> dict:
    return {
        "schema_version": 1,
        "project": "test-kit",
        "variants": [{"id": "before", "toolchain": "stable"},
                     {"id": "after", "toolchain": "nightly-2026-11-23"}],
        "cases": [{"id": "item", "argv": ["python3", "tool.py"],
                   "expected": {"decisions": {"value": 7}}}],
    }


class ManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "manifest.json"

    def check(self, data: dict):
        self.path.write_text(json.dumps(data), encoding="utf-8")
        return read_plan(self.path)

    def test_valid_plan(self):
        plan = self.check(valid())
        self.assertEqual(len(plan.variants), 2)
        self.assertEqual(plan.cases[0].expected, {"value": 7})
        self.assertEqual(plan.timeout_seconds, 60)

    def test_duplicate_json_keys(self):
        self.path.write_text('{"schema_version":1,"schema_version":1}')
        with self.assertRaisesRegex(ContractError, "duplicate JSON"):
            read_plan(self.path)

    def test_unknown_manifest_field(self):
        value = valid()
        value["allow_missing"] = True
        with self.assertRaises(ContractError):
            self.check(value)

    def test_wrong_schema_bool(self):
        value = valid()
        value["schema_version"] = True
        with self.assertRaises(ContractError):
            self.check(value)

    def test_invalid_toolchain_or_id(self):
        value = valid()
        value["variants"][0]["toolchain"] = "stable; echo unsafe"
        with self.assertRaises(ContractError):
            self.check(value)
        value = valid()
        value["cases"][0]["id"] = "../escape"
        with self.assertRaises(ContractError):
            self.check(value)

    def test_duplicate_case_or_variant_id(self):
        value = valid()
        value["cases"].append(value["cases"][0])
        with self.assertRaises(ContractError):
            self.check(value)
        value = valid()
        value["variants"][1]["id"] = "before"
        with self.assertRaises(ContractError):
            self.check(value)

    def test_reject_empty_expected_decisions(self):
        value = valid()
        value["cases"][0]["expected"]["decisions"] = {}
        with self.assertRaises(ContractError):
            self.check(value)

    def test_reject_numerical_float(self):
        value = valid()
        value["cases"][0]["expected"]["decisions"]["value"] = 0.1
        with self.assertRaises(ContractError):
            self.check(value)

    def test_reject_nonfinite_json(self):
        with self.assertRaises(ContractError):
            load_json(b'{"x": NaN}')

    def test_reject_invalid_sha(self):
        value = valid()
        value["variants"][0]["rustc_commit"] = "unknown"
        with self.assertRaises(ContractError):
            self.check(value)

    def test_nonempty_command(self):
        value = valid()
        value["cases"][0]["argv"] = ["python3", ""]
        with self.assertRaises(ContractError):
            self.check(value)

    def test_declared_input_sha256_and_path_safety(self):
        fixture = self.path.parent / "fixture.rs"
        fixture.write_text("fn main() {}\n", encoding="utf-8")
        import hashlib
        digest = hashlib.sha256(fixture.read_bytes()).hexdigest()
        value = valid()
        value["inputs"] = [{"path": "fixture.rs", "sha256": digest}]
        plan = self.check(value)
        self.assertEqual(plan.inputs[0].sha256, digest)
        for unsafe in ("../outside.rs", "/etc/passwd", "./fixture.rs", "foo\\bar", "nope.rs"):
            value["inputs"] = [{"path": unsafe}]
            with self.subTest(path=unsafe), self.assertRaises(ContractError):
                self.check(value)
        value["inputs"] = [{"path": "fixture.rs"}, {"path": "fixture.rs"}]
        with self.assertRaises(ContractError):
            self.check(value)

    def test_invalid_input_digest(self):
        (self.path.parent / "fixture.rs").write_text("fn main() {}")
        value = valid()
        value["inputs"] = [{"path": "fixture.rs", "sha256": "BAD"}]
        with self.assertRaises(ContractError):
            self.check(value)

    def test_valid_consumer_response(self):
        decisions, unsupported = read_consumer_output(
            b'{"schema_version":1,"decisions":{"value":true},"unsupported":[]}')
        self.assertEqual(decisions, {"value": True})
        self.assertEqual(unsupported, [])

    def test_canonical_bool_not_int(self):
        self.assertNotEqual(canonical({"value": True}), canonical({"value": 1}))

    def test_missing_unsupported_field(self):
        with self.assertRaises(ContractError):
            read_consumer_output(b'{"schema_version":1,"decisions":{"value":1}}')

    def test_duplicate_consumer_json_key(self):
        with self.assertRaises(ContractError):
            read_consumer_output(
                b'{"schema_version":1,"decisions":{},"decisions":{},"unsupported":[]}')

    def test_overlap_between_decision_and_unsupported(self):
        with self.assertRaises(ContractError):
            read_consumer_output(
                b'{"schema_version":1,"decisions":{"value":1},"unsupported":["value"]}')

    def test_wrong_consumer_schema_type(self):
        with self.assertRaises(ContractError):
            read_consumer_output(
                b'{"schema_version":true,"decisions":{"value":1},"unsupported":[]}')


if __name__ == "__main__":
    unittest.main()
