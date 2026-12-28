"""Independent negative controls for P5 original-log verifier."""
import io
import unittest
import zipfile
import p5_raw_audit as v


class P5RawTests(unittest.TestCase):
    def test_trace_markers(self):
        log = "prefix P5_CALL\tstable\tbar\nP5_CALL\tlegacy\tbar\n"
        self.assertEqual(v.calls(log), [("stable", "bar"), ("legacy", "bar")])

    def test_no_marker(self):
        self.assertEqual(v.calls("P5_POISON_STABLE_BAR"), [])

    def test_invalid_archive_digest(self):
        with self.assertRaises(ValueError):
            v.audit_original(b"bad", "0" * 64)

    def test_wrong_mode(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("dummy", "text")
        with zipfile.ZipFile(io.BytesIO(data.getvalue())) as archive:
            with self.assertRaises(ValueError):
                v.read_mode(archive, "unexpected")

    def test_ambiguous_source_log(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("original/same_trait_bar.log", "log a")
            archive.writestr("other/original/same_trait_bar.log", "log b")
        with zipfile.ZipFile(io.BytesIO(data.getvalue())) as archive:
            with self.assertRaises(ValueError):
                v.select(archive, "original/same_trait_bar.log")

    def test_missing_source(self):
        with self.assertRaises(ValueError):
            with zipfile.ZipFile(io.BytesIO(self.empty_zip())) as archive:
                v.read_mode(archive, "probe")

    @staticmethod
    def empty_zip():
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w"):
            pass
        return data.getvalue()


if __name__ == "__main__":
    unittest.main()
