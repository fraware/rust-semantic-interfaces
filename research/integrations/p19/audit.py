"""Recheck decisions from raw libtest output. Never grade an exit code alone."""
from pathlib import Path
import json
import re
from zipfile import ZipFile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def grade(path):
    with ZipFile(path) as archive:
        def read(name):
            return archive.read(name).decode(errors="replace")

        row = json.loads(read("run.json"))
        case = row["case"]
        commands = {c["name"]: c for c in row["commands"]}
        transition = "repair_seconds" in row
        require(row["outcome"] == "collected" and read("parent.out").strip() == case["rev"], "checkout")
        require(json.loads(read("contract.json")) == case["contract"], "contract")
        require(read("native.rs") == case["native"], "native test")
        frozen = json.loads(Path(__file__).with_name("cases.json").read_text())
        locked, = [c for c in frozen if c["repo"] == case["repo"]]
        if path.name.startswith("recovery-"):
            locked["contract"]["cases"] = [[[{"f64": 3.01}], {"f64": 4}]]
        require(locked == case, "locked input drift")
        times = {}
        for arm in ("shared", "native", "kit", "fallback"):
            events = [c for c in commands.values() if c["arm"] == arm]
            times[arm] = sum(c["seconds"] + row["writes"].get(c["name"], 0) for c in events)
        times["install"] = commands["install"]["seconds"]
        times["binding"] = sum(c["seconds"] for n, c in commands.items() if n.endswith("-bind"))
        times["repair"] = sum(row.get("repair_seconds", {}).values())
        times["native_total"] = times["shared"] + times["repair"] + times["native"]
        times["assisted_total"] = times["shared"] + times["repair"] + times["kit"] + times["fallback"]

        def suite(label):
            output = read(label + ".out")
            count = sum(map(int, re.findall(r"^test result: (?:ok|FAILED)\. (\d+) passed;", output, re.M)))
            return dict(rc=commands[label]["rc"], passed=count)

        suites, tests = {}, {}
        for side in ("rev", "fix"):
            require(commands[side + "-checkout"]["argv"][-1] == case[side]
                    and commands[side + "-clean"]["rc"] == 0, "source drift")
            suites[side] = suite(side + ("-qualified-1.93.0" if transition else "-suite"))
            for arm in ("native", "kit", "fallback"):
                labels = [n for n in commands if n.startswith(side + "-") and n.endswith("-" + arm)]
                if not labels:
                    continue
                require(len(labels) == 2, "repeat missing")
                outcomes = []
                for label in labels:
                    rc = commands[label]["rc"]
                    out = read(label + ".out")
                    matches = re.findall(r"^test (\S*compatkit_contract) \.\.\. (ok|FAILED)$", out, re.M)
                    if len(matches) != 1 or "running 1 test" not in out:
                        outcomes.append("unresolved")
                        continue
                    status = matches[0][1]
                    passed = rc == 0 and status == "ok" and "test result: ok. 1 passed; 0 failed;" in out
                    failed = rc == 101 and status == "FAILED" and "test result: FAILED. 0 passed; 1 failed;" in out
                    outcomes.append("pass" if passed else "fail" if failed else "unresolved")
                tests.setdefault(arm, {})[side] = outcomes[0] if outcomes[0] == outcomes[1] else "unstable"
        if transition:
            for side in ("rev", "fix"):
                require(read(side + ".patch") == Path("integrations/p19/qualify.patch").read_text(),
                        "repair drift")
                for pin in ("1.86.0", "1.87.0", "1.93.0"):
                    raw = side + "-raw-" + pin
                    require("release: " + pin in read(pin + "-identity.out"), "toolchain drift")
                    if pin == "1.86.0":
                        require(suite(raw) == dict(rc=0, passed=103), "baseline failed")
                    else:
                        err = read(raw + ".err")
                        require(commands[raw]["rc"] == 101 and err.count("error[E0308]") == 15
                                and "is_multiple_of" in err, "collision evidence")
                    require(suite(side + "-qualified-" + pin) == dict(rc=0, passed=103),
                            "qualified tests failed")
        if case["dir"] == "time-core":
            for side in ("rev", "fix"):
                require(read(side + "-suite.out").count("error[E0433]") == 3, "missing doctest evidence")
        expected = {"rev": "pass" if case["kind"] == "control" else "fail", "fix": "pass"}
        grades = {arm: observations == expected for arm, observations in tests.items()}
        return dict(archive=path.name, repo=case["repo"], native_bytes=len(read("native.rs").encode()),
                    contract_bytes=len(read("contract.json").encode()), suites=suites, tests=tests, grades=grades,
                    seconds={k: round(v, 4) for k, v in times.items()},
                    failures=[n for n, c in commands.items() if c["rc"] != 0])


if __name__ == "__main__":
    for path in sorted(Path("evidence/p19").glob("*.zip")):
        print(json.dumps(grade(path), sort_keys=True))
