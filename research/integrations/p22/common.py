"""Run only on trusted, disposable runners. Preserve failed attempts."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "integrations/p22"
OUT = Path("results").resolve()
PINS = {"before": "nightly-2025-03-01", "after": "nightly-2025-07-15"}


class Trial:
    def __init__(self, base):
        self.base = base
        self.commands = []
        self.env = {}
        OUT.mkdir()

    def run(self, tag, *args, cwd=None, env=None, check=True, data=None):
        start = time.perf_counter()
        p = subprocess.run(args, cwd=cwd or self.base, env=env, input=data,
                           capture_output=True, timeout=480)
        dt = time.perf_counter()-start
        self.commands.append(dict(label=tag, seconds=dt, rc=p.returncode, argv=list(map(str, args))))
        (OUT/"commands.json").write_text(json.dumps(self.commands, indent=2))
        for ext, raw in (("out", p.stdout), ("err", p.stderr)):
            (OUT/(tag+"."+ext)).write_bytes(raw)
        print("P22", tag, p.returncode, round(dt, 3), flush=True)
        if check and p.returncode:
            print(p.stderr.decode(errors="replace")[-1100:])
            p.check_returncode()
        return p

    def setup(self):
        for side, pin in PINS.items():
            self.run(side+"-install", "rustup", "toolchain", "install", pin,
                     "--profile", "minimal", "-c", "clippy")
            self.run(side+"-identity", "rustc", "+"+pin, "-vV")
            self.run(side+"-components", "rustup", "component", "add", "--toolchain", pin,
                     "rustc-dev", "llvm-tools-preview")
            root = self.run(side+"-root", "rustc", "+"+pin, "--print", "sysroot").stdout.decode().strip()
            env = dict(os.environ, LD_LIBRARY_PATH=root+"/lib", P22_SYSROOT=root,
                       P22_DRIVER=str(self.base/side))
            self.env[side] = env
            self.run(side+"-adapter", "rustc", "+"+pin, "--edition=2021", HERE/"observer.rs",
                     "-L", root+"/lib", "-o", self.base/side, env=env)
        self.run("parser", sys.executable, "-m", "pip", "install", "-r",
                 ROOT/"integrations/p21/requirements.txt")
