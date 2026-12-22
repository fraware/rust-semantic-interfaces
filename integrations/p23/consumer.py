"""Use the observer as an additional acceptance check alongside two stock tools."""
import json
import os
import shutil
import sys
from trial import Trial, HERE, OUT, ROOT
from compatkit.identity import decision
sys.path.insert(0, str(ROOT/"integrations/kani"))
from build import workdir, build_env
from probe import extract_verdict

pin = sys.argv[1]
strict = "--focused" in sys.argv
os.environ["RUSTUP_TOOLCHAIN"] = pin
t = Trial(OUT,pin)
t.setup(consumer=True)
src = OUT/"case.rs"
shutil.copyfile(HERE/("focused.rs" if strict else "consumer.rs"), src)
rows = t.capture(OUT,"evaluate")
(OUT/"observe").unlink()
labels = ("reference","same","equivalent","different")
records = {}
for label in labels:
    offset = src.read_bytes().index(b"Hub.evaluate", src.read_bytes().index(("fn "+label+"()").encode()))+4
    records[label], = [v for site,v in rows.items() if site[0]==offset]
gate = {k: decision(records["reference"],v) for k,v in records.items()}
(OUT/"gate.json").write_text(json.dumps(gate,indent=2))
for control in (False,True):
    flags = ["--cfg","lint_control"] if control else []
    t.run("clippy-control" if control else "clippy", "clippy-driver","--edition=2021",
          "--crate-type=lib","--emit=metadata","--error-format=json","-Dclippy::len_zero",
          *flags,"case.rs",check=False)
t.run("native-build","rustc","--edition=2021","--cfg","native_guard","case.rs","-o","guard")
for label in labels:
    t.run("native-"+label,"./guard",label,check=False)
(OUT/"guard").unlink()
(OUT/"libcase.rmeta").unlink(missing_ok=True)
t.run("kani-build",sys.executable,ROOT/"integrations/kani/build.py",cwd=ROOT,timeout=1100)
target, _, _ = workdir()
env = build_env()
env["PATH"] = str(target/"scripts")+os.pathsep+env["PATH"]
results = {}
for label in labels:
    info = {}
    props = ["broad","exact"]
    if strict:
        props.append("policy")
    for prop in props:
        name = prop+"_"+label
        p = t.run(name,target/"scripts/kani",src,"--harness",name,"--exact","--output-format=regular",
                  cwd=target,env=env,check=False,timeout=210)
        output = (p.stdout+b"\n"+p.stderr).decode(errors="replace")
        info[prop] = extract_verdict(output,p.returncode,name)[0]
    info["identity"] = gate[label]
    info["kani_with_policy"] = info["broad"] == "SUCCESSFUL" and gate[label] == "match"
    info["clippy_with_policy"] = next(r["rc"] for r in t.records if r["label"]=="clippy")==0 and gate[label]=="match"
    if strict:
        info["triggered"] = gate[label] != "match"
        info["selective_accept"] = (info["broad"] == "SUCCESSFUL" and
            (not info["triggered"] or info["policy"] == "SUCCESSFUL"))
    results[label] = info
    (OUT/"decisions.json").write_text(json.dumps(results,indent=2))
