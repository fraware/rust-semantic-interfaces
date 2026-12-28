"""Replay both domains on the local P27 candidate. A clean run needs assertion hits."""
from pathlib import Path
import sys
import json
import tempfile
from runner import Trial
from execute import run
from derive import derive

if __name__=="__main__":
    case = json.loads(Path(sys.argv[1]).read_text())[sys.argv[2]]
    with tempfile.TemporaryDirectory() as tmp:
        t = Trial(Path(tmp),case["repo"],case["commit"],single=True)
        patch = Path("integrations/p27/strict-delete.patch").resolve()
        t.call("apply","git","apply",patch,check=True)
        t.call("candidate","git","diff",check=True)
        # Allow execute.run's host-file restoration check to remain active.
        run(t,case)
