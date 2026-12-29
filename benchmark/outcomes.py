"""Compare complete ordered historical observations, ignoring only elapsed times."""
import json
from pathlib import Path


def verify(kind, records):
    expected = json.loads(Path(__file__).with_suffix(".json").read_text())[kind]
    actual = []
    for record in records:
        row = record.copy()
        if kind == "MIGRATION":
            for key in ("check", "clippy", "test"):
                row[key] = row[key].copy()
                del row[key]["seconds"]
        actual.append(row)
    if actual != expected:
        raise RuntimeError(f"{kind} changed or incomplete. Compare job output with outcomes.json")
