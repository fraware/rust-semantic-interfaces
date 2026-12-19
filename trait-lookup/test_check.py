"""Negative mutation controls for observation acceptance."""
import unittest
from check import check


def baseline():
    traits = [("local", "trait_fixture::Alpha"), ("local", "trait_fixture::Beta"),
              ("local", "trait_fixture::Empty"), ("local", "trait_fixture::Parametric"),
              ("external", "core::iter::Iterator")]
    rows = []
    for kind, trait in traits:
        for i in range(14):
            query = "execute" if i == 0 else f"absent{i}"
            selected = f"{trait}::execute" if i == 0 else ""
            rows.append(f"CASE\t{kind}\t{trait}\t{query}\t{selected}\t{selected}\ttrue")
    rows.append("SUMMARY\t5\t1\t70\t0\t0\t5\t65\t0")
    return "\n".join(rows)


class Controls(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(check(baseline())["found"], 5)

    def test_missing_summary(self):
        with self.assertRaises(ValueError):
            check(baseline().split("SUMMARY")[0])

    def test_wrong_item(self):
        with self.assertRaises(ValueError):
            check(baseline().replace(
                "execute\ttrait_fixture::Alpha::execute\t", "execute\twrong\t", 1))

    def test_missing_external(self):
        with self.assertRaises(ValueError):
            check(baseline().replace("external\tcore::iter", "local\tcore::iter"))

    def test_missing_rows(self):
        with self.assertRaises(ValueError):
            check(baseline().replace("CASE\t", "REMOVED\t", 1))

    def test_false_match(self):
        with self.assertRaises(ValueError):
            check(baseline().replace("\ttrue", "\tfalse", 1))


if __name__ == "__main__":
    unittest.main()
