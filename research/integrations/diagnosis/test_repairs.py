"""P15 refusal boundaries and byte-position controls."""
import json
import unittest

from compatkit.diagnose import apply_parts, parse_cargo, single_edit, verify_floor


def span(a, b, text=None):
    return dict(byte_start=a, byte_end=b, file_name="src/lib.rs", line_start=1,
                column_start=1, is_primary=True, suggested_replacement=text,
                suggestion_applicability="MachineApplicable")


def finding(*parts):
    return dict(code={"code": "clippy::example"}, spans=[span(2, 20)],
                children=[{"spans": list(parts)}])


def stream(*items):
    events = [dict(reason="compiler-message", package_id="demo", target={"name": target},
                   message=dict(level="error", **msg)) for target, msg in items]
    return b"\n".join(json.dumps(e).encode() for e in events + [
        dict(reason="build-finished", success=False)])


ERROR = dict(code={"code": "E0658"}, spans=[span(3, 5)], message="unstable")
SUMMARY = dict(code=None, spans=[], children=[], message="aborting due to previous error")


class RepairTests(unittest.TestCase):
    def test_interleaved_summaries(self):
        raw = stream(("a", ERROR), ("b", ERROR), ("a", SUMMARY), ("b", SUMMARY))
        self.assertEqual(len(parse_cargo(raw, 101)), 2)

    def test_cannot_mask_unclassified_errors(self):
        for msg in (dict(SUMMARY, message="unrelated"), dict(SUMMARY, code=ERROR["code"]),
                    dict(SUMMARY, children=[{}]), dict(SUMMARY, message="aborting due to 2 previous errors")):
            with self.subTest(msg=msg), self.assertRaises(ValueError):
                parse_cargo(stream(("a", ERROR), ("a", msg)), 101)

    def test_unmatched_summary(self):
        for raw in (stream(("a", SUMMARY)), stream(("a", ERROR), ("b", SUMMARY)),
                    stream(("a", ERROR), ("a", SUMMARY), ("a", SUMMARY))):
            with self.assertRaises(ValueError):
                parse_cargo(raw, 101)

    def test_single_suggestion_preserves_original_offsets(self):
        parts = single_edit([finding(span(7, 9, ""), span(3, 5, "long"))], {"src/lib.rs"})[-1]
        self.assertEqual(apply_parts(b"0123456789", 2, 10, parts),
                         (b"012long569", (2, 10), [(3, 7)]))

    def test_shifted_ranges(self):
        data, site, ranges = apply_parts(b"0123456789", 0, 10, [(1, 4, ""), (5, 6, "é")])
        self.assertEqual((data, site, ranges), ("04é6789".encode(), (0, 8), [(2, 4)]))

    def test_invalid_unicode_boundary(self):
        with self.assertRaises(ValueError):
            apply_parts("aéb".encode(), 0, 4, [(1, 2, "c")])

    def test_bad_group(self):
        for second in (span(3, 6, "x"), span(6, 21, "x"), span(6, 6, "x"),
                       dict(span(6, 7, "x"), file_name="a.rs"),
                       dict(span(6, 7, "x"), suggestion_applicability="MaybeIncorrect")):
            with self.assertRaises(ValueError):
                single_edit([finding(span(2, 4, "a"), second)], {"src/lib.rs"})

    def test_different_alternatives(self):
        error = finding(span(3, 4, "one"))
        error["children"].append(dict(spans=[span(6, 7, "two")]))
        with self.assertRaises(ValueError):
            single_edit([error], {"src/lib.rs"})

    def test_location_must_overlap_new_bytes(self):
        verify_floor([ERROR], "src/lib.rs", (1, 9), [(4, 7)])
        for site, ranges in [((1, 9), [(5, 7)]), ((4, 9), [(4, 7)]), ((1, 9), [])]:
            with self.assertRaises(ValueError):
                verify_floor([ERROR], "src/lib.rs", site, ranges)

    def test_unrelated_second_error(self):
        with self.assertRaises(ValueError):
            verify_floor([ERROR, dict(ERROR, spans=[span(7, 8)])], "src/lib.rs", (1, 9), [(4, 7)])
