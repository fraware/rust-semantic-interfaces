"""Adjudicate sealed machine answers using separately executed Rust markers."""
from pathlib import Path
import json
import subprocess
import tempfile
import statistics

ART = Path("submitted")


def marker(path):
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp)/"oracle"
        subprocess.run(["rustc","--edition=2021","--cfg","oracle",str(path),"-o",str(binary)],
                       check=True, capture_output=True)
        a,b = subprocess.check_output([binary], text=True).split()
        return [int(a),int(b)]


def score():
    responses = json.loads((ART/"answers.json").read_text())
    plan = json.loads((ART/"order.json").read_text())
    if set(plan) != set(responses) or len(plan) != 24:
        raise ValueError("invalid task coverage")
    result = {}
    for task in plan:
        original = ART/task/"native/0/case.rs"
        if any(original.read_bytes() != (ART/task/m/"0/case.rs").read_bytes() for m in ("direct","metadata")):
            raise ValueError("input drift")
        a,b = marker(original)
        truth = "preserve" if a == b else "repair"
        row = dict(markers=[a,b], expected=truth)
        for arm in ("native","direct","metadata"):
            decision = responses[task][arm]["outcome"]
            final = marker(ART/task/arm/"1/case.rs") if decision == "repair" else [a,b]
            row[arm] = dict(final=final, correct=decision==truth and final==[a,a])
        result[task] = row
    if sum(r["expected"]=="repair" for r in result.values()) != 12:
        raise ValueError("imbalanced oracle")
    Path("scores.json").write_text(json.dumps(result,indent=2))
    for arm in ("native","direct","metadata"):
        print("P23", arm, sum(r[arm]["correct"] for r in result.values()),
              statistics.median(r[arm]["seconds"] for r in responses.values()))


if __name__ == "__main__":
    score()
