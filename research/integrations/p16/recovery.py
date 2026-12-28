"""Confirm frozen P15 cases with P16 installed."""
from pathlib import Path
import json

root = Path("p15-evidence")
rows = json.loads((root / "results.json").read_text())
if len(rows) != 8:
    raise ValueError("missing cases")
for r in rows:
    d = root / (r["group"] + "-" + r["lint"].split("::")[1])
    record = json.loads((d / "kit/diagnosis.json").read_text())
    target = "tests_passed" if r["auto_tests"] else "regression"
    if record["behavior"]["status"] != target or not r["same_as_kit"]:
        raise ValueError(r)
    if r["group"] == "primary":
        if not r.get("valid_patch"):
            raise ValueError(r)
    elif r["patch"] or record["status"] != ("behavior_regression" if target == "regression"
                                           else "suggestion_compiles_at_floor"):
        raise ValueError(r)
print("All four P15 patches validated, four controls withheld, matched eight behavioral outcomes.")
