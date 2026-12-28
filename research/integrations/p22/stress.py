"""Positive and negative controls. Native binaries are the behavior oracle."""
from common import OUT, ROOT, HERE, Trial, PINS
from pathlib import Path
import tempfile
import json
import sys


def evaluate(t):
    t.setup()
    source = (HERE/"stress.rs").read_text()
    path = t.base/"stress.rs"
    path.write_text(source)
    (OUT/"stress.rs").write_text(source)
    t.run("init", "git", "init")

    def build(phase):
        for side, pin in PINS.items():
            tag = phase+"-"+side
            args = ["--edition=2021", "stress.rs", "-o", "main"]
            if side == "after":
                args += ["--cfg", "changed"]
            if phase == "compiler":
                args += ["--cfg", "changed"] if side == "before" else []
            plain = t.run(tag+"-plain", "rustc", "+"+pin, *args, check=False)
            if plain.returncode == 0:
                t.run(tag+"-execute", "./main")
            env = dict(t.env[side], P22_OUTPUT=str(OUT/(tag+".tsv")))
            observed = t.run(tag+"-observe", t.base/side, "--sysroot", env["P22_SYSROOT"],
                             *args, env=env, check=False)
            if observed.returncode == 0:
                t.run(tag+"-repeat", "./main")

    build("base")
    build("compiler")

    for method in ("explicit", "inherited"):
        t.run(method, sys.executable, "-m", "compatkit.direct", "--root", t.base,
              "--before", OUT/"base-before.tsv", "--after", OUT/"base-after.tsv",
              "--method", method, "--out", OUT/method, "--policy", "review", cwd=ROOT, check=False)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        evaluate(Trial(Path(tmp)))
