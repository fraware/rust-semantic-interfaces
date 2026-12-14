#!/usr/bin/env python3
"""Inject the candidate rlib only in the actual Kani compiler crate."""
import os,sys,pathlib
args=sys.argv[1:]
if "--crate-name" in args and args[args.index("--crate-name")+1]=="kani_compiler":
    path=os.environ["E7_PATCHED_RLIB"]
    if not pathlib.Path(path).is_file(): raise SystemExit("missing patched rlib")
    args+=["--extern",f"rustc_public={path}","-L",f"native={os.environ['E7_SYSROOT']}/lib"]
    with open(os.environ["E7_WRAPPER_LOG"],"a",encoding="utf-8") as f: f.write("kani_compiler\t"+path+"\n")
os.execv(args[0],args)
