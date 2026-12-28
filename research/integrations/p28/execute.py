"""Replay in disposable checkouts. A reported failure needs independent validation."""
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from runner import Trial,OUT
from derive import derive,digest


def inspect(log,rc):
    if rc in (124,137,-9):
        return "limit"
    if not re.search(r"^running 1 test$",log,re.M):
        return "no-single-test"
    failed = re.findall(r"^P28 witness .+ active (\d+) count \d+ hits (\[.*\])$",log,re.M)
    done = re.findall(r"^P28 completed (\d+) hits (\[.*\])$",log,re.M)
    if rc and len(failed)==1 and not done and "test result: FAILED" in log:
        return "assertion-site panic" if int(failed[0][0]) else "earlier panic"
    if not rc and len(done)==1 and not failed and "test result: ok. 1 passed;" in log:
        hits = json.loads(done[0][1])
        if hits and int(done[0][0])>0:
            return "sampled" if all(hits) else "missing assertion coverage"
    return "unresolved"


def run(t,case):
    started = time.monotonic()
    src = t.base/case["source"]
    dest = t.base/case.get("host",case["source"])
    spec,test = derive(src.read_bytes(),case["harness"])
    spec["generation_seconds"] = time.monotonic()-started
    (OUT/"spec.json").write_text(json.dumps(spec,indent=2))
    (OUT/"derived.rs").write_text(test)
    flags = ["-p",case["package"],"--lib",*case.get("flags",[])]
    if case.get("kani",True):
        t.call("kani","prlimit","--as=8500000000","--","cargo","kani",*flags,
               "--harness",case["harness"],timeout=100)
    before = dest.read_bytes()
    try:
        dest.write_bytes(before+test.encode())
        t.call("patch","git","diff","--",dest,check=True)
        args = ["cargo","test",*flags,"p28_auto::p28_challenge","--","--nocapture"]
        outcomes = {}
        for tag in ("fixed","expanded","repeat"):
            if tag=="fixed":
                os.environ.pop("P28_EXTENDED",None)
            else:
                os.environ["P28_EXTENDED"]="1"
            log = t.call(tag,*args,timeout=240)
            outcomes[tag] = inspect(log,t.events[-1]["rc"])
            (OUT/"outcomes.json").write_text(json.dumps(outcomes,indent=2))
    finally:
        os.environ.pop("P28_EXTENDED",None)
        dest.write_bytes(before)
    t.call("clean","git","diff","--exit-code","--",dest,check=True)
    t.call("suite","cargo","test",*flags,timeout=180)
    if (t.base/"Cargo.lock").read_bytes()!=t.lock:
        raise ValueError("lock drift")


if __name__=="__main__":
    case = json.loads(Path(sys.argv[1]).read_text())[sys.argv[2]]
    with tempfile.TemporaryDirectory() as tmp:
        run(Trial(Path(tmp),case["repo"],case["commit"],single=True),case)
