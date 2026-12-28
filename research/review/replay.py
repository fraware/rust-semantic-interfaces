"""Replay actual Cargo rustc arguments with the private analysis driver."""
import json, os, pathlib, subprocess, sys
p=pathlib.Path(sys.argv[1]).resolve()
driver=p/"driver"
for name in ("arrayvec","smallvec","num_traits"):
    data=json.loads((p/f"{name}.json").read_text())
    env=os.environ.copy()
    env.pop("RUSTC_WRAPPER",None)
    env.update(data["env"])
    # Keep captured compiler args, features, dependencies and build-script cfg.
    # Redirect output to a distinct directory to avoid altering Cargo's products.
    args=data["args"]
    if "--out-dir" not in args: raise SystemExit("missing out-dir")
    dest=p/"replay-output"/name
    dest.mkdir(parents=True,exist_ok=True)
    args[args.index("--out-dir")+1]=str(dest)
    with (p/f"{name}.tsv").open("w") as out, (p/f"{name}.stderr").open("w") as err:
        run=subprocess.run([str(driver),*args],cwd=data["cwd"],env=env,stdout=out,stderr=err,timeout=240)
    print(name,"driver return",run.returncode,flush=True)
    if run.returncode:
        print((p/f"{name}.stderr").read_text()[-6000:])
        raise SystemExit(run.returncode)
