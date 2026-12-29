"""Summarize private paired sessions without exporting participant or task IDs."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from review import ARMS, private, score_files, unique


def randomization(deltas):
    """Two-sided exact sign-flip tail for the sharp null, using integer milliseconds."""
    if not 1 <= len(deltas) <= 20:
        return None
    distribution = Counter({0: 1})
    for d in deltas:
        updated = Counter()
        for subtotal, ways in distribution.items():
            updated[subtotal + d] += ways
            updated[subtotal - d] += ways
        distribution = updated
    extreme = sum(count for x, count in distribution.items() if abs(x) >= abs(sum(deltas)))
    return {"extreme": extreme, "assignments": 2 ** len(deltas)}


def summarize(scores):
    """Preserve all enrolled blocks, bounding missing decisions both ways."""
    if not scores:
        raise ValueError("no enrolled blocks")
    deltas = [s["reduced_minus_full_seconds"] for s in scores
              if s["reduced_minus_full_seconds"] is not None]
    result = dict(enrolled=len(scores), complete=len(deltas),
                  median_paired_seconds=median(deltas) if deltas else None,
                  sharp_null=None)
    if len(deltas) == len(scores):
        result["sharp_null"] = randomization([round(1000 * d) for d in deltas])
    for arm in ARMS:
        rows = [s[arm] for s in scores]
        completed = [r for r in rows if r["status"] == "complete"]
        missed = sum(r["missed"] for r in completed)
        result[arm] = dict(status=dict(Counter(r["status"] for r in rows)),
                           errors=sum(r["error"] for r in completed),
                           escalations_completed=sum(r["escalated"] for r in completed),
                           missed_bounds=[missed, missed + len(rows) - len(completed)])
    a, b = result["reduced"]["missed_bounds"], result["full"]["missed_bounds"]
    result["additional_missed_bounds"] = [a[0] - b[1], a[1] - b[0]]
    return result


def aggregate(folders):
    scores = []
    enrolled = set()
    for folder in folders:
        packet = private(folder / "tasks.json")
        tasks = json.loads(packet.read_bytes(), object_pairs_hook=unique)
        for task in tasks:
            if task["id"] in enrolled:
                raise ValueError("repeated task id across blocks")
            enrolled.add(task["id"])
        scores.append(score_files(folder / "session.jsonl", folder / "key.json", packet))
    return summarize(scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    print(json.dumps(aggregate(parser.parse_args().folders), indent=2))
