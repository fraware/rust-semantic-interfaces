"""Read-only cross-check of P14 raw streams, intake inventory and outcome counts."""
import json
from pathlib import Path
import sys


def check(ok, problem):
    if not ok:
        raise ValueError(problem)


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def audit(root):
    plan = json.loads((root / "cases.json").read_text())
    outcomes = json.loads((root / "results.json").read_text())
    expected = {("control", "control::clean", "1.70.0"), ("control", "control::multi", "1.70.0")}
    for case in plan["cases"]:
        expected.add(("primary", case["lint"], "1.70.0"))
        expected.add(("support", case["lint"], case["support"]))
        if case["floor"] != "1.70.0":
            expected.add(("reported", case["lint"], case["floor"]))
    check(len(expected) == len(outcomes) == 12, "wrong case count")
    for item in outcomes:
        family, lint = item["group"], item["lint"]
        expected.remove((family, lint, item["floor"]))
        d = root / (family + "-" + lint.split("::")[-1])
        commands = rows(d / "commands.jsonl")
        exits = {c["label"]: c["exit"] for c in commands}
        check(len(exits) == len(commands), "duplicate command label")
        check(exits["kit"] == item["exit"], "incorrect CLI exit")
        kit = d / "kit"
        patch = (kit / "candidate.patch").exists()
        check(patch is item["patch"] and patch == (exits["kit"] == 0), "ambiguous patch")
        if family in {"support", "control"}:
            check(not patch, "unexpected policy on a negative control")
        for label in ("original-old", "original-new", "automatic-check"):
            stream = rows(d / (label + ".stdout"))
            finished = [e for e in stream if e["reason"] == "build-finished"]
            check(len(finished) == 1 and finished[0]["success"] is (exits[label] == 0), label)
        if family == "control":
            if lint == "control::clean":
                check(exits["original-new"] == 0 and item["status"] == "no_new_failure", lint)
            else:
                check(exits["original-new"] == 101 and exits["kit"] == 2, lint)
            continue
        hits = set()
        for event in rows(d / "original-new.stdout"):
            if event["reason"] == "compiler-message":
                diag = event["message"]
                if (diag.get("code") or {}).get("code") == lint and diag["level"] == "error":
                    hits.update((s["file_name"], s["line_start"], s["column_start"])
                                for s in diag["spans"] if s["is_primary"])
        check(sorted(hits) == sorted(tuple(s[1:]) for s in item["original"]["after"]
                                     if s[0] == lint), "target site mismatch")
        if family == "support":
            check(exits["edit-check"] == 0, "supporting reference failed")
        if patch:
            check(item["valid_patch"] and item["diagnosis_matches"], "invalid patch")
            check(hits and exits["original-new"] == exits["edit-check"] == 101, "missing contrast")
            for step in ("apply", "verified-low", "verified-high", "verified-old", "verified-new"):
                check(exits[step] == 0, "failed independent gate")
        description = json.loads((kit / "diagnosis.json").read_text())
        check(description["status"] == item["status"], "status discrepancy")
    check(not expected, "missing row")
    print("All 12 rows and native outcomes accounted for.")


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
