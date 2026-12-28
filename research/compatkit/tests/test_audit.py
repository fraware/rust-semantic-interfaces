"""Independent replay tests: detect tampered raw logs and altered conclusions."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from compatkit.audit import EvidenceError, verify_evidence
from compatkit.runner import run
from compatkit.schema import read_plan


class EvidenceAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        rustc = bin_dir / "rustc"
        rustc.write_text(
            "#!" + sys.executable + "\n"
            "import os\n"
            "print('rustc 1.99.0 (fake test-only toolchain)')\n"
            "print('commit-hash: ' + ('b' * 40 if "
            "os.environ.get('RUSTUP_TOOLCHAIN') == 'tc-b' else 'a' * 40))\n",
            encoding="utf-8"
        )
        rustc.chmod(0o755)
        consumer = self.root / "consumer.py"
        consumer.write_text(
            "import json, os, sys\n"
            "bad = 'wrong' in sys.argv\n"
            "val = 2 if bad else 1\n"
            "print(json.dumps({'schema_version':1,'decisions':{'value':val},"
            "'unsupported':[]}))\n",
            encoding="utf-8"
        )
        env = patch.dict(os.environ, {
            "PATH": str(bin_dir) + os.pathsep + os.environ.get("PATH", ""),
        })
        env.start()
        self.addCleanup(env.stop)

    def execute(self, *, wrong=False, pinned=False):
        manifest = {
            "schema_version": 1,
            "project": "replay-test",
            "inputs": [{"path": "consumer.py"}],
            "variants": [
                {"id": "a", "toolchain": "tc-a", "rustc_commit": "a" * 40},
                {"id": "b", "toolchain": "tc-b", "rustc_commit": "b" * 40},
            ],
            "cases": [{
                "id": "value",
                "argv": [sys.executable, "consumer.py"] + (["wrong"] if wrong else []),
                "expected": {"decisions": {"value": 1}},
            }],
        }
        if pinned:
            manifest["inputs"][0]["sha256"] = hashlib.sha256(
                (self.root / "consumer.py").read_bytes()
            ).hexdigest()
        path = self.root / "plan.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        folder = self.root / "evidence"
        run(read_plan(path), folder)
        return folder

    @staticmethod
    def modify_report(folder: Path, change):
        target = folder / "report.json"
        r = json.loads(target.read_text())
        change(r)
        target.write_text(json.dumps(r, indent=2), encoding="utf-8")

    def test_observation_must_match_source_pin(self):
        output = self.execute(pinned=True)
        self.assertTrue(verify_evidence(output)["verified"])
        self.modify_report(output, lambda r: r["declared_inputs"][0].update(sha256="0" * 64))
        with self.assertRaisesRegex(EvidenceError, "manifest pin"):
            verify_evidence(output)

    def test_reject_erased_decision_difference(self):
        output = self.execute(wrong=True)
        self.modify_report(output, lambda r: r["variants"][0]["cases"][0].update(
            mismatched_keys=[]))
        with self.assertRaisesRegex(EvidenceError, "changed decision keys"):
            verify_evidence(output)

    def test_reject_boolean_exit_code(self):
        output = self.execute()
        self.modify_report(output, lambda r: r["variants"][0]["probe"]["execution"].update(
            exit_code=False))
        with self.assertRaisesRegex(EvidenceError, "exit code"):
            verify_evidence(output)

    def test_reject_boolean_schema_version(self):
        output = self.execute()
        self.modify_report(output, lambda r: r.update(schema_version=True))
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_reject_fractional_count_type(self):
        output = self.execute()
        self.modify_report(output, lambda r: r.update(counts={"pass": 2.0}))
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_verify_original_successful_report(self):
        output = self.execute()
        result = verify_evidence(output)
        self.assertTrue(result["verified"])
        self.assertEqual(result["counts"], {"pass": 2})
        self.assertEqual(result["raw_logs_checked"], 8)
        self.assertEqual(result["case_outcomes_checked"], 2)

    def test_verify_failing_semantic_report_still_has_valid_evidence(self):
        output = self.execute(wrong=True)
        result = verify_evidence(output)
        self.assertTrue(result["verified"])
        self.assertEqual(result["result"], "fail")
        self.assertEqual(result["counts"], {"semantic_regression": 2})

    def test_detect_tampered_stdout(self):
        output = self.execute()
        file = output / "logs/a/case-value.stdout.txt"
        file.write_text(file.read_text() + "malicious mutation", encoding="utf-8")
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_detect_tampered_rustc_version(self):
        output = self.execute()
        file = output / "logs/b/rustc-version.stdout.txt"
        file.write_text(file.read_text().replace("b" * 40, "a" * 40), encoding="utf-8")
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_detect_missing_original_stderr(self):
        output = self.execute()
        (output / "logs/a/case-value.stderr.txt").unlink()
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_detect_tampered_manifest(self):
        output = self.execute()
        manifest = output / "manifest.json"
        manifest.write_text(manifest.read_text() + "\n", encoding="utf-8")
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_reject_changed_oracle_in_report(self):
        output = self.execute()
        self.modify_report(
            output, lambda d: d["variants"][0]["cases"][0].update(expected={"value": 999})
        )
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_reject_fake_successful_status(self):
        output = self.execute(wrong=True)
        self.modify_report(
            output, lambda d: d["variants"][0]["cases"][0].update(status="pass")
        )
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_reject_malicious_log_file_path(self):
        output = self.execute()
        self.modify_report(
            output, lambda d: d["variants"][0]["cases"][0]["execution"].update(
                stdout="../../etc/passwd"
            )
        )
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_reject_mismatched_comparison_table(self):
        output = self.execute()
        self.modify_report(
            output, lambda d: d["comparisons"][0].update(comparison="different_observed")
        )
        with self.assertRaises(EvidenceError):
            verify_evidence(output)

    def test_reject_false_aggregate_counts(self):
        output = self.execute()
        self.modify_report(output, lambda d: d.update(counts={"pass": 3}))
        with self.assertRaises(EvidenceError):
            verify_evidence(output)


if __name__ == "__main__":
    unittest.main()
