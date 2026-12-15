"""Verify native compiletest evidence. Never infer pass from build success alone."""
from pathlib import Path
import json,re,sys
p=Path(sys.argv[1])
t=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",(p/"compiletest.log").read_text(errors="replace"))
summaries=re.findall(r"test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;", t)
assert summaries, "missing successful test summary"
rows={}
for line in t.splitlines():
    m=re.search(r"test .*?rustc_public[/\\]([^\s/\\]+\.rs)(.*?)\s+\.\.\.\s+(ok|FAILED|ignored)(?:\s|$)",line)
    if m:
        name,revision,status=m.groups()
        key=name+revision
        assert key not in rows or rows[key]==status, key
        rows[key]=status
for test in ("private_required_consts.rs","private_required_consts_boundary.rs"):
    assert any(k.startswith(test) and v=="ok" for k,v in rows.items()), f"new regression did not report pass: {test}"
assert all(v!="FAILED" for v in rows.values())
report={"successful_summaries":summaries,"reported_test_rows":rows,"stage2_version":(p/"stage2-version.txt").read_text()}
(p/"result.json").write_text(json.dumps(report,indent=2)+"\n")
print("E7e native stage-2 regression evidence checked")
