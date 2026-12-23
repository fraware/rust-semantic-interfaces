"""Post-freeze diagnostic runs of the public-facing generator on disposable clones."""
import json
from pathlib import Path
import sys
import tempfile
from obligation import emit
from runner import OUT,Trial

case = json.loads(Path(sys.argv[1]).read_text())[sys.argv[2]]
with tempfile.TemporaryDirectory() as tmp:
    t = Trial(Path(tmp),case["repo"],case["commit"],single=True)
    spec,test = emit((t.base/case["source"]).read_bytes(),case["harness"])
    (OUT/"spec.json").write_text(json.dumps(spec,indent=2))
    host = t.base/case.get("host",case["source"])
    host.write_bytes(host.read_bytes()+test.encode())
    t.call("patch","git","diff","--",host)
    for tag in ("fixed","repeat"):
        t.call(tag,"cargo","test","--lib","-p",case["package"],"p28_auto::p28_challenge","--","--nocapture",check=True,timeout=240)
