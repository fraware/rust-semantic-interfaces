"""Replay the known floating-point refusal with an explicitly typed contract."""
import json
from pathlib import Path
import tempfile

import run as trial


if __name__ == "__main__":
    case = json.loads(Path(__file__).with_name("cases.json").read_text())[3]
    case["contract"]["cases"] = [[[{"f64": 3.01}], {"f64": 4}]]
    trial.OUT.mkdir()
    trial.report = dict(case=case, commands=[], writes={}, sources={})
    with tempfile.TemporaryDirectory() as folder:
        trial.report["outcome"] = trial.execute(Path(folder), case)
    trial.save()
