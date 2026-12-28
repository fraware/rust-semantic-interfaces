"""Private custodian utilities. Never put identifying data or assignments in Git."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import secrets
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from integrations.p23.sessions import keyed, summarize, TERMINAL


def allocate(roster):
    """Balance each incident by experience. Caller retains the original roster."""
    blocks = defaultdict(list)
    people = set()
    for person in roster:
        code = person["participant"]
        if not code or code in people or person["consented"] is not True or person["fresh"] is not True:
            raise ValueError("need unique consenting first exposures")
        people.add(code)
        blocks[person["incident"],person["experience"]].append(code)
    if not people or any(len(group) % 2 for group in blocks.values()):
        raise ValueError("require nonempty paired blocks")
    plan = []
    rng = secrets.SystemRandom()
    for (incident, experience), group in blocks.items():
        rng.shuffle(group)
        for i, code in enumerate(group):
            plan.append(dict(trial=secrets.token_hex(12), participant=code,
                             incident=incident, experience=experience, arm=("kit","native")[i%2]))
    rng.shuffle(plan)
    return plan


def blinded(plan, logs):
    """Only trial, incident and final action leave the timing custodian."""
    if set(plan) != set(logs):
        raise ValueError("missing or extra trial")
    rows = []
    for trial, events in logs.items():
        if not events or events[-1]["action"] not in TERMINAL:
            raise ValueError("incomplete timer")
        if any(e["case"] != trial or e["arm"] != plan[trial]["arm"] for e in events):
            raise ValueError("trial mismatch")
        rows.append(dict(trial=trial, incident=plan[trial]["incident"], action=events[-1]["action"]))
    return sorted(rows, key=lambda x:x["trial"])


def report(plan, logs, grades):
    blinded(plan, logs)
    groups = summarize(plan, grades, logs)
    for arm, row in groups.items():
        costs = defaultdict(float)
        for events in logs.values():
            if events[0]["arm"] == arm:
                for e in events:
                    costs[e["stage"]] += e["duration"]
        row["recorded_stage_seconds"] = dict(costs)
    return groups


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def save(path, data):
    with path.open("x") as f:
        for record in data:
            print(json.dumps(record), file=f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["allocate","blind","score"])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    base = args.folder
    if args.step == "allocate":
        save(base/"plan.jsonl", allocate(lines(base/"roster.jsonl")))
    else:
        plan = keyed(base/"plan.jsonl")
        logs = {p.stem:lines(p) for p in (base/"logs").glob("*.jsonl")}
        if args.step == "blind":
            save(base/"blind.jsonl", blinded(plan, logs))
        else:
            print(json.dumps(report(plan, logs, keyed(base/"judgments.jsonl")), indent=2))
