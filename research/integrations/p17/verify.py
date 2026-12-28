"""Verify the comparison denominators, historical identities and behavioral probe."""
import json
from pathlib import Path
import re
from zipfile import ZipFile

from audit import inventory


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    archives = sorted(Path("evidence/p17").glob("*.zip"))
    require(len(archives) == 8, "expected two cohorts of three plus the two historical checkouts")
    expected = {"rev": ["None", "None", "Some(true)", "Some(false)"],
                "fix": ["Some(true)", "Some(false)", "Some(true)", "Some(false)"]}
    suites = {}
    seen = set()
    for path in archives:
        with ZipFile(path) as z:
            def read(name):
                return z.read(name).decode(errors="replace")

            run = json.loads(read("run.json"))
            slot = cases.index(run["case"])
            commands = {c["name"]: c for c in run["commands"]}
            side = run.get("side")
            cohort = path.name.split("-")[0]
            key = cohort, side or slot
            require(key not in seen, "duplicate case")
            seen.add(key)
            require(commands["checkout"]["argv"][-1] == cases[slot][side or "rev"], "checkout drift")
            if side:
                require(slot == 0 and cohort == "history", "unexpected historical checkout")
                require(commands["suite"]["rc"] == 0, "existing suite failed")
                suites[side] = inventory(read("suite.out"))
                probes = [(side, "boundary")]
            else:
                require(read("parent.out").strip() == cases[slot]["rev"], "wrong parent")
                require(cohort in ("initial", "repeat"), "unknown cohort")
                if cohort == "initial" and slot == 2:
                    require(commands["diagnosis-1.90.0"]["rc"] == 101, "missing failed attempt")
                    continue
                require(read("historical.out") == read("actual.out") != "", "wrong patch")
                probes = [("rev", "probe-original"), ("fix", "probe-edited")] if slot == 0 else []
            for direction, name in probes:
                require(commands[name]["rc"] == 0, "probe failed")
                results = re.findall(r"P17 row=(\d+) interval=(\d+) result=(\S+)", read(name + ".out"))
                require(results == list(zip("0145", "0022", expected[direction])), "boundary drift")
                if direction == "rev":
                    require("divisor of zero" in read(name + ".err"), "unattributed panic")
    require(suites["rev"] == suites["fix"] and len(suites["rev"]) == 130, "suite changed")
    print("Verified attempts, historical edits, existing tests and separate boundary observations.")


if __name__ == "__main__":
    main()
