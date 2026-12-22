"""Positive and negative controls. Native binaries are the behavior oracle."""
from common import OUT, ROOT, HERE, Trial, PINS
from pathlib import Path
import tempfile
import json
import sys


def evaluate(t):
    t.setup()
    import json
    from zipfile import ZipFile
    source = (HERE/"controls.rs").read_text()
    path = t.base/"controls.rs"
    path.write_text(source)
    t.run("init", "git", "init")
    with ZipFile(ROOT/"evidence/p22/controls-0.zip") as z:
        for mode in ("value", "shared", "mutable"):
            path.write_text(source)
            diff = z.read("stamp/"+mode+".diff")
            t.run(mode+"-apply", "git", "apply", "-", data=diff)
            (OUT/(mode+".rs")).write_text(path.read_text())
            for side, pin in PINS.items():
                tag = mode+"-"+side
                args = ["--edition=2021", "controls.rs", "-o", "main"]
                if side == "after":
                    args += ["--cfg", "changed"]
                p = t.run(tag, "rustc", "+"+pin, *args, check=False)
                if p.returncode == 0:
                    t.run(tag+"-run", "./main")
    for case in json.loads((HERE/"probes.json").read_text()):
        path.write_text(case["source"])
        prefix = case["method"]+"-"

        def pair(mode):
            for side, pin in PINS.items():
                tag = prefix+mode+"-"+side
                env = dict(t.env[side], P22_OUTPUT=str(OUT/(tag+".tsv")))
                args = ["--edition=2021", "controls.rs", "-o", "main"]
                p = t.run(tag+"-native", "rustc", "+"+pin, *args, "--emit=mir=proof.mir,link=main", check=False)
                if not p.returncode:
                    (OUT/(tag+".mir")).write_bytes((t.base/"proof.mir").read_bytes())
                    t.run(tag+"-run", "./main")
                q = t.run(tag+"-direct", t.base/side, "--sysroot", env["P22_SYSROOT"], *args,
                          env=env, check=False)
                if not q.returncode:
                    t.run(tag+"-observed", "./main")
        pair("base")
        t.run(prefix+"review", sys.executable, "-m", "compatkit.direct", "--root", t.base,
              "--before", OUT/(prefix+"base-before.tsv"), "--after", OUT/(prefix+"base-after.tsv"),
              "--method", case["method"], "--out", OUT/case["method"], "--policy", "preserve",
              cwd=ROOT, check=False)
        path.write_text(case["source"].replace(case["call"], case["qualification"]))
        (OUT/(prefix+"prepared.rs")).write_bytes(path.read_bytes())
        pair("prepared")
        report = json.loads((OUT/case["method"]/"report.json").read_text())
        for mode in report["patches"]:
            path.write_text(case["source"])
            t.run(prefix+mode+"-apply", "git", "apply", OUT/case["method"]/(mode+".diff"))
            (OUT/(prefix+mode+".rs")).write_bytes(path.read_bytes())
            pair(mode)
            if path.read_bytes() == (OUT/(prefix+"prepared.rs")).read_bytes():
                break


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        evaluate(Trial(Path(tmp)))
