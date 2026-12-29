"""Local paired field pilot. Keep tasks, decisions and adjudications outside Git."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import time

ARMS = ("full", "reduced")
CALLS = ("act", "accept")
FIELDS = {"present", "edits", "messages", "children"}


def validate(tasks):
    """One block contains two distinct tasks for one reviewer and project."""
    if not isinstance(tasks, list) or len(tasks) != 2:
        raise ValueError("supply exactly two tasks")
    for task in tasks:
        if set(task) != {"id", "context", "before", "after"}:
            raise ValueError("expected id, context, before and after")
        if not all(isinstance(task[k], str) and task[k].strip() for k in ("id", "context")):
            raise ValueError("empty task identifier or context")
        for key in ("before", "after"):
            view = task[key]
            if (not isinstance(view, dict) or set(view) != FIELDS or type(view["present"]) is not bool
                    or any(not isinstance(view[k], list) for k in FIELDS - {"present"})):
                raise ValueError("invalid or unavailable observation")
    if tasks[0]["id"] == tasks[1]["id"]:
        raise ValueError("duplicate task")


def display(task, arm):
    if arm not in ARMS:
        raise ValueError("unknown arm")
    fields = FIELDS if arm == "full" else {"present", "edits"}
    return {key: {k: v for k, v in task[key].items() if k in fields}
            for key in ("before", "after")}


def collect(task, arm, ask=input, clock=time.monotonic):
    start = clock()
    pauses = 0.0
    escalated = False
    decision = "abandoned"
    try:
        print(json.dumps({"context": task["context"], **display(task, arm)}, indent=2))
        while True:
            choice = ask("act / accept / full / pause / abandon > ").strip()
            if choice in CALLS:
                decision = choice
                break
            if choice == "abandon":
                break
            if choice == "pause":
                stopped = clock()
                ask("Press Enter to resume > ")
                pauses += clock() - stopped
            if choice == "full":
                escalated = arm == "reduced"
                print(json.dumps(display(task, "full"), indent=2))
    except (KeyboardInterrupt, EOFError):
        pass
    return dict(id=task["id"], arm=arm, active_seconds=clock() - start - pauses,
                paused_seconds=pauses, escalated=escalated, decision=decision)


def run(source, output):
    raw = source.read_bytes()
    tasks = json.loads(raw)
    validate(tasks)
    if output.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("keep private records outside this repository")
    rng = random.SystemRandom()
    arms = list(ARMS)
    rng.shuffle(tasks)
    rng.shuffle(arms)
    with output.open("x", encoding="utf-8") as stream:
        def save(data):
            print(json.dumps(data), file=stream, flush=True)
        save(dict(sha256=hashlib.sha256(raw).hexdigest(),
                  assignment={t["id"]: arm for t, arm in zip(tasks, arms)}))
        for task, arm in zip(tasks, arms):
            save(collect(task, arm))


def score(records, truth):
    """Use separately supplied blind adjudications. Never impute unfinished tasks."""
    assignment = records[0]["assignment"]
    if sorted(assignment.values()) != sorted(ARMS) or set(assignment) != set(truth):
        raise ValueError("assignment and adjudication mismatch")
    if any(v not in CALLS for v in truth.values()):
        raise ValueError("unresolved adjudication")
    rows = {}
    for row in records[1:]:
        key, arm = row["id"], row["arm"]
        if assignment.get(key) != arm or arm in rows or arm not in ARMS:
            raise ValueError("unexpected result")
        if row["decision"] not in (*CALLS, "abandoned"):
            raise ValueError("invalid decision")
        rows[arm] = row
    result = {}
    for arm in ARMS:
        row = rows.get(arm)
        if not row or row["decision"] == "abandoned":
            result[arm] = {"status": "abandoned" if row else "missing",
                           "seconds": row["active_seconds"] if row else None}
            continue
        label = truth[row["id"]]
        result[arm] = dict(status="complete", seconds=row["active_seconds"],
                           escalated=row["escalated"], error=row["decision"] != label,
                           missed=label == "act" and row["decision"] == "accept")
    complete = all(result[a]["status"] == "complete" for a in ARMS)
    result["reduced_minus_full_seconds"] = (
        result["reduced"]["seconds"] - result["full"]["seconds"] if complete else None)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["run", "score"])
    parser.add_argument("source", type=Path)
    parser.add_argument("other", type=Path)
    args = parser.parse_args()
    if args.mode == "run":
        run(args.source, args.other)
    else:
        entries = [json.loads(line) for line in args.source.read_text().splitlines()]
        print(json.dumps(score(entries, json.loads(args.other.read_text())), indent=2))
