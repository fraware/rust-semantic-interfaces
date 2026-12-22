"""Two real compiler pins, two dependency revisions and a fixed consumer."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import json

HERE = Path(__file__).resolve().parent
OUT = Path("results").resolve()
PINS = ("nightly-2025-05-01", "nightly-2025-07-15")


class Run:
    def __init__(self, base, pin):
        self.base = base
        self.pin = pin
        self.env = dict(os.environ, RUSTUP_TOOLCHAIN=pin)
        self.out = OUT / pin
        self.out.mkdir(parents=True)
        self.commands = []

    def run(self, label, *argv, cwd=None, check=True, **extra):
        start = time.monotonic()
        p = subprocess.run(argv, cwd=cwd or self.base, env=dict(self.env, **extra),
                           capture_output=True, timeout=800)
        self.commands.append(dict(label=label, argv=list(map(str,argv)), rc=p.returncode,
                                  seconds=time.monotonic()-start))
        (self.out/"commands.json").write_text(json.dumps(self.commands, indent=2))
        (self.out/(label+".out")).write_bytes(p.stdout)
        (self.out/(label+".err")).write_bytes(p.stderr)
        print("P24", label, p.returncode, flush=True)
        if check and p.returncode:
            print(p.stderr.decode(errors="replace")[-2000:])
            p.check_returncode()
        return p

    def setup(self):
        self.run("install","rustup","toolchain","install",self.pin,"--profile","minimal",
                 "-c","rustc-dev","-c","llvm-tools-preview","-c","clippy")
        self.run("version","rustc","-vV")
        self.root = self.run("sysroot","rustc","--print","sysroot").stdout.decode().strip()
        self.env.update(LD_LIBRARY_PATH=self.root+"/lib", LIBRARY_PATH=self.root+"/lib")
        self.driver = self.base/("observer-"+self.pin)
        self.run("adapter","rustc","--edition=2021",HERE/"observer.rs","-L",
                 self.root+"/lib","-o",self.driver)


def control(pin):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        t = Run(base,pin)
        t.setup()
        for rev in ("v1","v2","v3"):
            t.run(rev,"rustc","--crate-type=rlib","--crate-name=provider",
                  HERE/(rev+".rs"),"-o","libprovider.rlib")
            for edit in ("original","edited","qualified"):
                name = rev+"-"+edit
                args = ["--edition=2021","--crate-name=consumer","--extern","provider=libprovider.rlib",
                        "--test",HERE/(edit+".rs"),"-o","suite"]
                t.run(name+"-native","rustc",*args)
                t.run(name+"-roots","./suite","--list")
                t.run(name+"-tests","./suite","--skip","obligation")
                t.run(name+"-oracle","./suite","obligation",check=False)
                t.run(name+"-capture",t.driver,"--sysroot",t.root,*args,
                      P24_OUTPUT=str(t.out/(name+".tsv")))


if __name__ == "__main__":
    control(sys.argv[1])
