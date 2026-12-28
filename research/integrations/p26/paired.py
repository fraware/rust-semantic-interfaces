"""Run identical repository checkouts and share the transcript between both readers."""
from runner import Trial, OUT, Path, tempfile
from evidence import decision, native
import json
import sys
import time

case = json.loads(Path("integrations/p26/cases.json").read_text())[sys.argv[1]]
record = {}
with tempfile.TemporaryDirectory() as tmp:
    t = Trial(Path(tmp),case["repo"],case["commit"])
    for tag,rev in (("before",t.parent),("after",t.fix)):
        t.checkout(tag,rev)
        log = t.call(tag,"cargo","kani",*case["args"],"--harness",case["harness"],
                     "--output-format=regular",timeout=180)
        rc = t.events[-1]["rc"]
        record[tag] = {}
        for reader in ((native,decision) if tag=="before" else (decision,native)):
            start = time.perf_counter_ns()
            answer = reader(log,rc,case["harness"],case["label"])
            record[tag][reader.__name__] = [answer,time.perf_counter_ns()-start]
        (OUT/"decisions.json").write_text(json.dumps(record,indent=2))
        if (t.base/"Cargo.lock").read_bytes()!=t.lock:
            raise ValueError("lock drift")
