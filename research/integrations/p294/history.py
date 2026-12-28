"""Replay a documented proof repair and controlled source changes in clean builds."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import time

REV = "61e27c3d555263ccb3c7418b5107b20468f86e82"
REPO = "https://github.com/Mudcrab-Team/mudcrab.git"
OUT = Path("results").resolve()
FULL = "placed_npc_reference_scale_keeps_the_retail_grouping"
OTHER = "a_placed_reference_without_an_npc_base_keeps_its_scale"
EVENTS = []


def edit(data, mode):
    if mode == "base":
        return data
    if mode == "regroup":
        old = "reference_scale(base_scale, base_form_scale_factor(base_form_type, npc))"
        new = """if base_form_type == NPC_FORM_TYPE {
        (base_scale * race_height(npc.race, npc.sex_index))
            * npc.npc_height.unwrap_or(DEFAULT_NPC_HEIGHT)
    } else {
        base_scale
    }"""
    elif mode == "neutral":
        old = "reference_scale(base_scale, base_form_scale_factor(base_form_type, npc))"
        new = """{ let extra = base_form_scale_factor(base_form_type, npc);
        reference_scale(base_scale, extra) }"""
    elif mode == "flag":
        old, new = "const ACBS_FEMALE: u32 = 0x1;", "const ACBS_FEMALE: u32 = 0x2;"
    elif mode == "default":
        old, new = "const DEFAULT_NPC_HEIGHT: f32 = 1.0;", "const DEFAULT_NPC_HEIGHT: f32 = 2.0;"
    elif mode == "unrelated":
        old, new = "sex_index(form_type == NPC_FORM_TYPE, acbs_flags)", "sex_index(false, acbs_flags)"
    else:
        raise ValueError(mode)
    if data.count(old) != 1:
        raise ValueError("ambiguous mutation "+mode)
    return data.replace(old, new)


def call(cwd, tag, *args, limit=120, required=True):
    start = time.monotonic()
    p = subprocess.run(["timeout","-k","5",str(limit),*args],cwd=cwd,capture_output=True)
    EVENTS.append(dict(tag=tag,args=args,rc=p.returncode,seconds=time.monotonic()-start))
    (OUT/"commands.json").write_text(json.dumps(EVENTS,indent=2))
    (OUT/(tag+".out")).write_bytes(p.stdout)
    (OUT/(tag+".err")).write_bytes(p.stderr)
    print(tag,p.returncode,round(EVENTS[-1]["seconds"],3),flush=True)
    if required:
        p.check_returncode()
    return p.stdout.decode(errors="replace")


def checkout(root):
    call(root,"init","git","init","-q")
    call(root,"fetch","git","fetch","--depth=2","--no-tags",REPO,REV,limit=300)
    parent = call(root,"parent","git","rev-parse",REV+"^").strip()
    call(root,"diff","git","diff",parent,REV,"--","crates/retail-rules")
    versions = {}
    for label,revision in [("before",parent), ("after",REV)]:
        call(root,label+"-checkout","git","checkout","--detach",revision)
        if call(root,label+"-head","git","rev-parse","HEAD").strip()!=revision:
            raise ValueError("revision mismatch")
        src = root/"crates/retail-rules/src"
        files = {f.name:f.read_text() for f in src.glob("*.rs")}
        if set(files) != {"lib.rs","placement.rs","scale.rs"}:
            raise ValueError("unexpected source inventory")
        versions[label] = files
        for path,data in files.items():
            (OUT/(label+"-"+path)).write_text(data)
    return versions


def builds(root, versions, task):
    for label, files in versions.items():
        modes = ("base","regroup") if task=="native" else ("regroup",)
        for mode in modes:
            tag = label+"-"+mode
            text = edit(files["scale.rs"],mode)
            (OUT/(tag+".rs")).write_text(text)
            if task == "native":
                run = root/tag
                run.mkdir()
                for path,data in files.items():
                    (run/path).write_text(text if path=="scale.rs" else data)
                call(run,tag+"-build","rustc","--edition=2024","--test","lib.rs","-o","suite")
                out = call(run,tag,"./suite","--test-threads=1",required=False)
                print(out[-600:])
            else:
                checks = [("other",OTHER)] if label=="before" else [("whole",FULL),("other",OTHER)]
                for short,harness in checks:
                    case = tag+"-"+short
                    run = root/case
                    run.mkdir()
                    (run/"scale.rs").write_text(text)
                    out = call(run,case,"kani","scale.rs","--harness",harness,
                               limit=180,required=False)
                    print(out[-850:])


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        call(root,"compiler","rustc","-vV")
        if sys.argv[1]=="kani":
            call(root,"verifier","kani","--version")
        builds(root,checkout(root),sys.argv[1])
