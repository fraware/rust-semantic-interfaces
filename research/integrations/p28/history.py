"""Replay a fixed, reviewed pure key test and track the changing codec obligation."""
import json
import os
from pathlib import Path
import sys
import tempfile
from derive import derive,digest
from drift import assess,key,reusable
from execute import inspect
from runner import Trial,OUT

CODEC = "decode_is_total_and_reencode_reproduces_the_input"
KEY = "split_key_inverts_point_key_for_every_class_and_ts"
HISTORY = {
    "format": ("bd080033e258f935628d4380bb5803de00533ab2","ldb-kernel"),
    "proof": ("2bb4dc4564ff7aed7393ca7dbb4c3333513aca85","logical-db"),
}


def run(t,package):
    src = t.base/"kernel/src"
    proof, model, lib = (src/n for n in ("verify.rs","model.rs","lib.rs"))
    spec,program = derive(proof.read_bytes(),KEY)
    (OUT/"anchor.rs").write_text(program)
    records = {}
    os.environ.pop("P28_EXTENDED",None)
    for tag,rev in (("before",t.parent),("after",t.fix)):
        t.checkout(tag,rev)
        h = proof.read_bytes()
        m = model.read_bytes()
        record = {"revision":rev,"proof_file":digest(h),"production_file":digest(m),
                  "codec":assess(h,m,CODEC),"original":derive(h,KEY)[0]["original"]}
        records[tag] = record
        (OUT/"history.json").write_text(json.dumps(records,indent=2))
        original = lib.read_bytes()
        lib.write_bytes(original+program.encode())
        try:
            log = t.call(tag+"-build","cargo","test","--locked","--lib","-p",package,
                         "--no-run","--message-format=json",timeout=300,check=True)
            artifacts = [json.loads(line) for line in log.splitlines()]
            exe, = [a["executable"] for a in artifacts if a.get("executable")
                    and a.get("profile",{}).get("test")]
            binary = Path(exe).read_bytes()
            record["binary"] = digest(binary)
            cmd = [exe,"--exact","p28_auto::p28_challenge","--nocapture"]
            context = {"platform":sys.platform,"cwd":str(t.base),"profile":"test","mode":"fixed"}
            record["identity"] = key(binary,cmd,t.lock,(OUT/"compiler.txt").read_bytes(),
                                     program.encode(),context,pure=record["original"]==spec["original"])
            record["reuse"] = tag=="after" and reusable(records["before"]["identity"],
                    record["identity"],records["before"]["status"])
            # Always execute an independent shadow validation during this experiment.
            log = t.call(tag+"-test",*cmd)
            record["status"] = inspect(log,t.events[-1]["rc"])
            record["result"] = [s for s in log.splitlines() if s.startswith("P28 ")]
            if record["reuse"] and (record["result"]!=records["before"]["result"]
                                     or record["status"]!="sampled"):
                raise ValueError("unsound hit")
        finally:
            lib.write_bytes(original)
        (OUT/"history.json").write_text(json.dumps(records,indent=2))


if __name__=="__main__":
    commit,package = HISTORY[sys.argv[1]]
    with tempfile.TemporaryDirectory() as tmp:
        run(Trial(Path(tmp),"Logical-Works-Inc/logical-DB",commit),package)
