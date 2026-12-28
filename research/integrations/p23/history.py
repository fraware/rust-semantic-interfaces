"""Chronological compiler history and controlled changes using identical file bytes."""
from trial import Trial, HERE, OUT
import shutil
import sys

t = Trial(OUT,sys.argv[1])
t.setup()
for variant in ("fixed","changed"):
    folder = OUT/variant
    folder.mkdir()
    flags = [] if variant == "fixed" else ["--cfg","changed"]
    shutil.copyfile(HERE/"history.rs",folder/"case.rs")
    t.capture(folder,"inherited,associated,width,special,monomorphic,unlock", *flags, label=variant)
    t.run(variant+"-build","rustc","--edition=2021","-Copt-level=0","-Csymbol-mangling-version=v0",
          *flags,"case.rs","-o","guard",cwd=folder)
    t.run(variant+"-run","./guard",cwd=folder)
    symbols = t.run(variant+"-symbols","nm","-C","guard",cwd=folder)
    names = [s for s in symbols.stdout.splitlines() if b"case::monomorphic" in s]
    print("P23", variant, names, flush=True)
    (folder/"guard").unlink()
