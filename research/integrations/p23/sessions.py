"""Join anonymized P21 logs to independently returned, arm-blind judgments."""
import argparse
import json
import math
from pathlib import Path
import statistics

DECISIONS = {"preserve", "migrate", "no_change"}
TERMINAL = DECISIONS | {"timeout", "unresolved"}


def summarize(plan, judgments, logs):
    """Use one opaque trial ID per first exposure. Charge the cap on failure."""
    if not plan or set(plan) != set(judgments) or set(plan) != set(logs):
        raise ValueError("incomplete trial inventory")
    groups = {"native": [], "kit": []}
    seen = set()
    for trial, allocation in plan.items():
        arm = allocation["arm"]
        who = allocation["participant"]
        if not who or who in seen or arm not in groups:
            raise ValueError("invalid arm or repeat participant")
        seen.add(who)
        rows = logs[trial]
        grade = judgments[trial]
        if grade["expected"] not in DECISIONS or type(grade["validated"]) is not bool:
            raise ValueError("invalid independent judgment")
        if not rows or rows[-1]["action"] not in TERMINAL:
            raise ValueError("no terminal decision")
        elapsed = 0
        attempts = 0
        for index, row in enumerate(rows):
            attempts += row["action"] == "failed_attempt"
            if (row["arm"] != arm or row["case"] != trial or row["budget"] != 1800
                    or row["failed_attempts"] != attempts
                    or not elapsed <= row["elapsed"] <= 1800
                    or not math.isclose(row["elapsed"]-elapsed, row["duration"], abs_tol=1e-6)
                    or (row["action"] in TERMINAL and index != len(rows)-1)):
                raise ValueError("inconsistent timer record")
            elapsed = row["elapsed"]
        action = rows[-1]["action"]
        ok = action == grade["expected"] and grade["validated"] and elapsed < 1800
        groups[arm].append((ok, elapsed if ok else 1800, attempts, action not in DECISIONS))
    if not all(groups.values()):
        raise ValueError("require both arms")
    return {arm: dict(n=len(data), correct=sum(x[0] for x in data),
                      mean_capped_seconds=statistics.mean(x[1] for x in data),
                      failed_attempts=sum(x[2] for x in data),
                      unresolved=sum(x[3] for x in data)) for arm,data in groups.items()}


def keyed(path):
    out = {}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        trial = row.pop("trial")
        if trial in out:
            raise ValueError("duplicate trial")
        out[trial] = row
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    logs = {p.stem: [json.loads(s) for s in p.read_text().splitlines()]
            for p in (folder / "logs").glob("*.jsonl")}
    print(json.dumps(summarize(keyed(folder / "plan.jsonl"),
                               keyed(folder / "judgments.jsonl"), logs), indent=2))
