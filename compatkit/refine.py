"""Counterexample-guided minimum projections for integer linear observations."""
from fractions import Fraction
from itertools import combinations
from math import lcm
import json
from pathlib import Path

from .schema import load_json


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def solve(rows, target):
    """Eliminate rows over Q, tracking combinations or a separating integer direction."""
    dimension = len(target)
    basis = {}
    for i, row in enumerate([*rows, target]):
        vector = list(map(Fraction, row))
        combo = [Fraction(int(i == j)) for j in range(len(rows))]
        for pivot, (base, weights) in basis.items():
            factor = vector[pivot]
            vector = [x - factor * y for x, y in zip(vector, base)]
            combo = [x - factor * y for x, y in zip(combo, weights)]
        if i == len(rows):
            break
        if any(vector):
            pivot = next(k for k, x in enumerate(vector) if x)
            scale = vector[pivot]
            basis[pivot] = ([x / scale for x in vector], [x / scale for x in combo])
    if not any(vector):
        scale = lcm(*(x.denominator for x in combo))
        weights = [int(-x * scale) for x in combo]
        if any(sum(w * row[k] for w, row in zip(weights, rows)) != scale * target[k]
               for k in range(dimension)):
            raise ArithmeticError("invalid row certificate")
        return {"scale": scale, "weights": weights}
    direction = [Fraction(0)] * dimension
    direction[next(k for k, x in enumerate(vector) if x)] = Fraction(1)
    for pivot, (base, _) in reversed(list(basis.items())):
        direction[pivot] = -dot(base, direction)
    scale = lcm(*(x.denominator for x in direction))
    point = [int(x * scale) for x in direction]
    if any(dot(row, point) for row in rows) or not dot(target, point):
        raise ArithmeticError("invalid separating witness")
    return {"left": [0] * dimension, "right": point}


def refine(model):
    """Each failed attempt adds a necessary hitting constraint for every future choice."""
    if type(model) is not dict or set(model) != {"observations", "decision"}:
        raise ValueError("expected observations and decision")
    obs, goal = model["observations"], model["decision"]
    if not isinstance(obs, dict) or not 1 <= len(obs) <= 14 or not all(obs):
        raise ValueError("expected 1–14 named integer vectors")
    if type(goal) is not list or not 1 <= len(goal) <= 32:
        raise ValueError("expected an integer decision vector of length 1–32")
    for row in [goal, *obs.values()]:
        if (type(row) is not list or len(row) != len(goal)
                or any(type(x) is not int or abs(x) > 10**9 for x in row)):
            raise ValueError("inconsistent dimension or coefficient outside ±10^9")
    steps = []
    cuts = []
    for size in range(len(obs) + 1):
        for keys in combinations(sorted(obs), size):
            if any(cut.isdisjoint(keys) for cut in cuts):
                continue
            cert = solve([obs[k] for k in keys], goal)
            if "weights" in cert:
                return dict(status="sufficient", keys=list(keys), certificate=cert, history=steps)
            point = cert["right"]
            cut = {k for k, row in obs.items() if dot(row, point)}
            steps.append(dict(keys=list(keys), separates=sorted(cut), **cert))
            if not cut:
                return dict(status="insufficient", history=steps)
            cuts.append(cut)
    raise ArithmeticError("no exhaustive result")


def lean(model, result):
    """Create standalone arithmetic proofs for the selected projection and witnesses."""
    names = [f"x{i}" for i in range(len(model["decision"]))]
    obs, goal = model["observations"], model["decision"]
    def expression(row, values):
        return " + ".join(f"({v} : Int) * ({a} : Int)" for v, a in zip(values, row)) or "0"
    lines = ["import Std", ""]
    for i, step in enumerate(result["history"]):
        def eq(row):
            return expression(row, step["left"]) + " = " + expression(row, step["right"])
        clauses = [f"({eq(row)})" if k not in step["separates"] else f"¬ ({eq(row)})"
                   for k, row in sorted(obs.items())] + [f"¬ ({eq(goal)})"]
        lines.append(f"theorem collision{i} : " + " ∧ ".join(clauses) + " := by decide")
    if result["status"] == "sufficient":
        right = [f"y{i}" for i in range(len(names))]
        def same(row):
            return expression(row, names) + " = " + expression(row, right)
        hypotheses = [f"(h{i} : {same(obs[k])})" for i, k in enumerate(result["keys"])]
        lines.append("theorem sufficient (" + " ".join(names + right) + " : Int) "
                     + " ".join(hypotheses) + " : " + same(goal) + " := by omega")
    return "\n".join(lines) + "\n"


def run(path: Path, proof: Path | None):
    if path.stat().st_size > 1024 * 1024:
        raise ValueError("model exceeds 1 MiB")
    model = load_json(path.read_bytes())
    result = refine(model)
    if proof:
        with proof.open("x", encoding="utf-8") as output:
            output.write(lean(model, result))
    print(json.dumps(result, indent=2))
    return int(result["status"] == "insufficient")
