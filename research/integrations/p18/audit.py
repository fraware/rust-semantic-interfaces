"""Recompute P18 scores from preserved programs, Cargo spans and execution streams."""
import hashlib
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile


def need(ok, message):
    if not ok:
        raise ValueError(message)


def verify(z, first):
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    rows = json.loads(z.read("results.json"))
    need(len(cases) == len(rows) == 11, "missing slots")
    for case, row in zip(cases, rows):
        name = case["id"]
        need(row["id"] == name and row["label"] == case["label"], "label drift")

        def read(p):
            return z.read(name + "/" + p).decode()

        commands = json.loads(read("commands.json"))
        for stage, seconds in row["seconds"].items():
            need(seconds == sum(c["seconds"] for c in commands if c["stage"] == stage), "clock drift")
        codes = {c["label"]: c["rc"] for c in commands}
        for label in ("lock", "diagnostic", "fix", "original-compile", "edited-compile",
                      "original-ordinary", "edited-ordinary"):
            need(codes[label] == 0, "native failure")
        report = json.loads(read("review/review.json"))
        need(hashlib.sha256(z.read(name + "/diagnostic.out")).hexdigest() == report["cargo_sha256"],
             "Cargo stream drift")
        site, = report["findings"]
        need(codes["review"] == 1 and site["status"] == "review", "unexpected triage")
        original = read("original.rs")
        actual = read("actual.rs")
        need(site["suggested"] == case["after"] and
             site["original"] in (case["before"], "(" + case["before"] + ")") and
             original.replace(site["original"], site["suggested"], 1) == actual, "edit drift")
        if first and name in {"ax", "lattice", "classes", "row_bytes"}:
            need(row.get("unresolved") == "different automatic edit" and read("edited.rs") != actual,
                 "missing evaluator refusal")
            continue
        need(read("edited.rs") == actual and codes["a-compile"] == codes["b-compile"] == 0,
             "wrong probe source")
        streams = []
        for i in range(4):
            need(codes[f"run-{i}"] == 0, "driver failure")
            lines = read(f"run-{i}.out").splitlines()
            need(len(lines) == len(site["inputs"]), "missing input")
            values = []
            for line, (x, y) in zip(lines, site["inputs"]):
                key, u, v, value = line.split()
                need((key, u, v) == (site["id"], str(x), str(y)), "wrong binding")
                values.append(value)
            streams.append(values)
        a, b, c, d = streams
        need(a == d and b == c, "unstable driver")
        changes = [[str(x), str(y), u, v] for (x, y), u, v in zip(site["inputs"], a, b) if u != v]
        expected = [[str(v) for v in obs] for obs in case["expected"]]
        need(changes == expected == row["observed"] and codes["comparison"] == int(bool(changes)),
             "observation drift")
        need(row["correct"] and row["changed"] == bool(changes) and row["alerted"], "score drift")
    times = []
    for path in sorted(Path("evidence/p17").glob("repeat-*.zip")):
        name = path.stem + "/"
        with ZipFile(path) as old:
            need(old.read("diagnosis-1.90.0.out") == z.read(name + "stream"), "wrong archived input")
        calls = json.loads(z.read(name + "cost.json"))
        need(len(calls) == 3, "missing review")
        for i, call in enumerate(calls):
            report = json.loads(z.read(name + str(i) + "/review.json"))
            failed = "downstream-2-" in name
            need(call["rc"] == (2 if failed else 1) and report["build_success"] != failed, "build drift")
            need([x["status"] for x in report["findings"]] == (["control"] * 2 if failed else ["review"]),
                 "review drift")
            times.append(call["seconds"])
    print("Archive scan median", median(times))
    for stages in (("setup", "native"), ("scan", "probe"), ("setup", "native", "scan", "probe")):
        costs = [sum(row["seconds"][stage] for stage in stages) for row in rows]
        print(stages, "median", median(costs), "sum", sum(costs))


if __name__ == "__main__":
    for prefix in ("initial", "repeat"):
        archive, = Path("evidence/p18").glob(prefix + "-*.zip")
        with ZipFile(archive) as z:
            verify(z, prefix == "initial")
