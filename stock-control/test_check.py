"""Regression tests for the table checker, including fail-closed controls."""
import unittest
from check import BUG, SUMMARY, expected_tables, observe


def fixture():
    # Keep the actual expected 23/9 counts and contract variant, with synthetic names.
    selected = [f"f{i}" for i in range(21)] + ["contracted::<u32>", BUG]
    skipped = [("crate", f"skip{i}", "reason") for i in range(9)]
    results = [("crate", name, "#[kani::proof_for_contract]" if name.startswith("contracted") else "#[kani::proof]",
                "Failure" if name == BUG else "Success") for name in selected]
    def row(values):
        return "| " + " | ".join(values) + " |"
    def table(header, rows):
        return "\n".join(["+---+---+", row(header), "+=========+",
                          "\n|---+---|\n".join(map(row, rows)), "+---+---+"])
    expected = expected_tables("\n".join(map(row, skipped + results)))
    text = "\n".join([
        table(("Crate", "Selected Function"), [r[:2] for r in results]),
        table(("Crate", "Skipped Function", "Reason for Skipping"), skipped),
        *[f"Autoharness: Checking function {name}" + ("'s contract" if name.startswith("contracted") else "") +
          " against all possible inputs..." + ("\nFailed Checks: attempt to add with overflow" if name == BUG else "")
          for name in selected],
        table(("Crate", "Selected Function", "Kind of Automatic Harness", "Verification Result"), results),
        SUMMARY,
    ])
    return text, expected


class CheckTests(unittest.TestCase):
    def test_pipe_rules(self):
        text, expected = fixture()
        self.assertEqual(observe(text, expected)["exit"], 1)

    def test_plain_rules(self):
        text, expected = fixture()
        self.assertEqual(observe(text.replace("|---+---|", "+---+---+"), expected)["exit"], 1)

    def test_mutations(self):
        text, expected = fixture()
        for changed in (
            text.replace("|---+---|", "|---+bad|", 1),
            text.replace("| crate | f0 |\n", "", 1),
            text.replace("| crate | f0 |\n", "| crate | f0 |\n| crate | f0 |\n", 1),
            text.replace("| crate | skip0 | reason |", "| crate | skip0 | other |", 1),
            text.replace("| Failure |", "| Success |", 1),
            text.replace("Failed Checks: attempt to add with overflow", "Failed Checks: other", 1),
            text.replace("Checking function f0 ", "Checking function different ", 1),
            text + "\ninternal compiler error",
            text + "\n" + SUMMARY,
        ):
            with self.subTest(changed=changed[:100]):
                with self.assertRaises(ValueError):
                    observe(changed, expected)


if __name__ == "__main__":
    unittest.main()
