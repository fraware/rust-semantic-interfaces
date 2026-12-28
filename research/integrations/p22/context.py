"""Exploratory trait-argument probe. Run in a disposable checkout only."""
import os
import tempfile
import subprocess
from pathlib import Path
from common import OUT, HERE, ROOT, Trial, PINS


def experiment(t):
    subprocess.run(["git", "apply", HERE/"context.patch"], cwd=ROOT, check=True)
    t.setup()
    for fixture in ("stress", "const"):
        for side, pin in PINS.items():
            tag = fixture+"-"+side
            args = ["--edition=2021", HERE/(fixture+".rs"), "-o", "check"]
            if side == "after":
                args.extend(["--cfg", "changed"])
            env = dict(t.env[side], P22_OUTPUT=str(OUT/(tag+".tsv")))
            t.run(tag+"-direct", t.base/side, "--sysroot", env["P22_SYSROOT"], *args, env=env)
            t.run(tag+"-run", "./check")
            t.run(tag+"-native", "rustc", "+"+pin, *args)
            t.run(tag+"-repeat", "./check")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        experiment(Trial(Path(tmp)))
