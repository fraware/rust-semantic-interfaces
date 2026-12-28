"""Custodian-side scoring for matched first exposures. No identity data or simulated times."""
import json
import sys
from pathlib import Path
from secrets import SystemRandom, token_hex

PHASES = {"install", "configure", "investigate", "false_alarm", "failed_attempt",
          "repair", "validate", "other"}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def assign(pairs):
    """Pairs are selected before randomization by an independent custodian."""
    assignments = {}
    seen = set()
    for pair in pairs:
        people = pair["people"]
        require(len(people)==2 and len(set(people))==2 and not seen.intersection(people),"reuse")
        seen.update(people)
        arms = ["native","kit"]
        SystemRandom().shuffle(arms)
        for person,arm in zip(people,arms):
            assignments[token_hex(12)] = dict(case=pair["case"],arm=arm,person=person)
    require(assignments,"empty allocation")
    return assignments


def score(key, sessions, grades):
    """Two masked reviewers grade final decisions. Missing sessions remain unresolved."""
    require(key and sessions.keys()<=key.keys() and grades.keys()<=sessions.keys(),"unknown id")
    results = []
    for code,assignment in key.items():
        row = dict(case=assignment["case"],arm=assignment["arm"],status="missing")
        results.append(row)
        if code not in sessions:
            continue
        s = sessions[code]
        events = s["events"]
        require(events and type(s["first_exposure"]) is bool,"incomplete record")
        total = 0
        costs = dict.fromkeys(sorted(PHASES),0)
        for phase,seconds in events:
            require(phase in PHASES and type(seconds) is int and seconds>=0,"cost")
            costs[phase] += seconds
            total += seconds
        require(total==s["elapsed_seconds"] and total>0,"unaccounted time")
        row.update(costs=costs,elapsed_seconds=total,status="ungraded")
        if not s["first_exposure"]:
            row.update(status="prior_exposure")
            continue
        if code not in grades:
            continue
        votes = grades[code]
        require(len(votes)==2 and len({v["grader"] for v in votes})==2,"two graders required")
        decisions = {v["grade"] for v in votes}
        require(decisions<={"correct","incorrect","unresolved"},"invalid grade")
        row["status"] = next(iter(decisions)) if len(decisions)==1 else "disagreement"
        if row["status"]=="correct":
            require(costs["validate"]>0,"missing validation")
            row["time_to_validated_decision"] = total
    return results


if __name__=="__main__":
    action,*paths = sys.argv[1:]
    documents = [json.loads(Path(p).read_text()) for p in paths]
    print(json.dumps({"assign":assign,"score":score}[action](*documents),indent=2))
