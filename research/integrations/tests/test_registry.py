"""Audit registry evidence with known-answer and malformed driver output."""
import json
import unittest

from integrations.clippy.probe import registered
from integrations.native_audit import _available, NativeEvidenceError

BASE = "    clippy::len-zero   warn    test marker\n"
CODE = "clippy::manual_is_multiple_of"


class RegistryTests(unittest.TestCase):
    def compare(self, raw, expected):
        self.assertIs(registered(raw, CODE), expected)
        self.assertIs(_available("CLIPPY_REGISTRY " + json.dumps(raw) + "\n", CODE), expected)

    def test_exact_row(self):
        self.compare(BASE + " clippy::manual-is-multiple-of warn description", True)

    def test_group_not_a_lint(self):
        self.compare(BASE + " clippy::manual-is-multiple-of clippy::abc, clippy::def", False)

    def test_other_name(self):
        self.compare(BASE + " clippy::manual-is-multiple-of-extra allow text", False)

    def test_unrecognized_format(self):
        with self.assertRaises(ValueError):
            registered("help unavailable", CODE)
        with self.assertRaises(NativeEvidenceError):
            _available('CLIPPY_REGISTRY "help unavailable"\n', CODE)

    def test_duplicate_registry(self):
        line = "CLIPPY_REGISTRY " + json.dumps(BASE) + "\n"
        with self.assertRaises(NativeEvidenceError):
            _available(line * 2, CODE)
