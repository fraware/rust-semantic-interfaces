"""Audit contract generalization on a complete five-consumer Boolean domain."""
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compatkit.contracts import discover
from projects import PROJECTS


def table():
    for bits in product([False, True], repeat=5):
        yield {"observations": dict(zip(PROJECTS, bits)), "decision": any(bits)}


def main():
    # The five inputs denote mismatch flags against independent expectations.
    rows = list(table())
    training = [rows[0], rows[16], rows[-1]]
    proposal = discover(training)
    keys = proposal["contracts"][0]["keys"]
    learned = {tuple(r["observations"][k] for k in keys): r["decision"] for r in training}
    held_out = [r for r in rows if r not in training]
    misses = [r for r in held_out if learned[tuple(r["observations"][k] for k in keys)] != r["decision"]]
    complete = discover(rows)
    if len(misses) != 15 or complete["minimum"] != 5:
        raise RuntimeError("unexpected projection or counterexample count")
    print(json.dumps({"training": proposal, "held_out": len(held_out), "misses": len(misses),
                      "first_counterexample": misses[0], "exhaustive": complete}, indent=2))


if __name__ == "__main__":
    main()
