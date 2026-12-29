"""Minimum decision-preserving projections on an explicitly finite observation set."""
from itertools import combinations
from pathlib import Path
import json

from .schema import canonical, load_json


def discover(rows: list) -> dict:
    """Find all minimum-cardinality separators, with a collision for each omission."""
    if type(rows) is not list or not 2 <= len(rows) <= 512:
        raise ValueError("provide 2–512 rows")
    features = None
    samples = []
    for row in rows:
        if type(row) is not dict or set(row) != {"observations", "decision"}:
            raise ValueError("each row needs observations and decision")
        values = row["observations"]
        if type(values) is not dict or not 1 <= len(values) <= 14:
            raise ValueError("provide 1–14 observation keys")
        if features is None:
            features = sorted(values)
        if sorted(values) != features:
            raise ValueError("observation keys differ")
        samples.append(([canonical(values[key]) for key in features], canonical(row["decision"])))
    # An observation subset suffices exactly when it intersects every difference
    # mask induced by two rows with different downstream decisions.
    witnesses = {}
    for (i, (x, a)), (j, (y, b)) in combinations(enumerate(samples), 2):
        if a != b:
            mask = sum(1 << k for k, (u, v) in enumerate(zip(x, y)) if u != v)
            witnesses.setdefault(mask, [i, j])
    if 0 in witnesses:
        return {"status": "insufficient", "collision": witnesses[0]}
    if not witnesses:
        return {"status": "constant", "minimum": 0, "contracts": [{"keys": [], "omissions": {}}]}
    # Mark all subsets that fail using downward closure of the complement masks.
    full = (1 << len(features)) - 1
    fails = [None] * (full + 1)
    for mask, pair in witnesses.items():
        fails[full ^ mask] = pair
    for mask in range(full, 0, -1):
        if fails[mask] is not None:
            for k in range(len(features)):
                if mask & (1 << k):
                    fails[mask ^ (1 << k)] = fails[mask]
    minimum = min(m.bit_count() for m, pair in enumerate(fails) if pair is None)
    contracts = []
    for mask, pair in enumerate(fails):
        if pair is None and mask.bit_count() == minimum:
            omissions = {name: fails[mask ^ (1 << k)] for k, name in enumerate(features)
                         if mask & (1 << k)}
            contracts.append({"keys": list(omissions), "omissions": omissions})
    return {"status": "finite", "minimum": minimum, "contracts": contracts}


def read_contracts(path: Path) -> str:
    raw = path.read_bytes()
    if len(raw) > 1024 * 1024:
        raise ValueError("input exceeds 1 MiB")
    return json.dumps(discover(load_json(raw)), indent=2)
