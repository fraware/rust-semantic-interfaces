#!/usr/bin/env python3
"""Record only the selected library rustc invocations, then execute rustc normally."""
import json, os, pathlib, sys
args=sys.argv[1:]
if "--crate-name" in args:
    name=args[args.index("--crate-name")+1]
    if name in {"arrayvec","smallvec","num_traits"} and "--crate-type" in args and args[args.index("--crate-type")+1] in {"lib","rlib"}:
        out=pathlib.Path(os.environ["PROFILE_CAPTURE"])/f"{name}.json"
        # Record Cargo-provided compilation context, not arbitrary process environment.
        env={k:v for k,v in os.environ.items() if k.startswith(("CARGO_PKG_","CARGO_CFG_","CARGO_FEATURE_")) or k in {"OUT_DIR","CARGO_MANIFEST_DIR","CARGO_MANIFEST_PATH","CARGO_CRATE_NAME","CARGO_PRIMARY_PACKAGE","CARGO_BIN_NAME","CARGO_ENCODED_RUSTFLAGS","OPT_LEVEL","DEBUG","PROFILE","TARGET","HOST","LD_LIBRARY_PATH"}}
        if out.exists(): raise SystemExit(f"duplicate invocation: {name}")
        out.write_text(json.dumps({"args":args,"cwd":os.getcwd(),"env":env},indent=2)+"\n")
os.execv(args[0],args)
