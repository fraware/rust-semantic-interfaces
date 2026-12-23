"""Run one predeclared development checkout on a disposable CI runner."""
import collections
import json
from pathlib import Path
import sys
import tempfile

from bind import discover
from observe import execute
from runner import Trial, OUT

if __name__ == "__main__":
    case = json.loads(Path(__file__).with_name("development.json").read_text())[sys.argv[1]]
    with tempfile.TemporaryDirectory() as tmp:
        trial = Trial(Path(tmp), case["repo"], case["commit"], single=True)
        trial.call("prepared", "git", "diff", "--binary", "--")
        trial.call("sources", "git", "diff", "--exit-code", "--", ".", ":(exclude)Cargo.lock", check=True)
        inventory = list(discover(trial.base))
        entries = [e for e, _ in inventory]
        (OUT/"inventory.json").write_text(json.dumps(entries, indent=2))
        print("P29", len(entries), collections.Counter(e.get("package") for e in entries))
        for entry, test in inventory:
            if test:
                print("READY", entry["package"], entry["harness"])
        print("unresolved", collections.Counter(e["unresolved"] for e in entries if "unresolved" in e).most_common(10))
        execute(trial, inventory)
