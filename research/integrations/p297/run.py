"""Replay a source-only obligation campaign. No network access for the extractor."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time
from discover import discover, inputs
from history import OUT, call

HERE = Path(__file__).resolve().parent


def tree(root,repo,rev,tag):
    target = root/tag
    target.mkdir()
    raw = subprocess.check_output(["git","archive",rev],cwd=repo,timeout=90)
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        archive.extractall(target,filter="data")
    return target


def draws(root):
    path = root/"strategy"
    path.mkdir()
    (path/"Cargo.toml").write_text('[package]\nname="strategy"\nversion="0.1.0"\nedition="2021"\n'
                                   '[[bin]]\nname="draw"\npath="draw.rs"\n[dependencies]\nproptest="=1.6.0"\n')
    (path/"draw.rs").write_bytes((HERE/"draws.rs").read_bytes())
    raw = call(path,"strategy","cargo","+stable","run","--quiet",limit=180)
    (OUT/"strategy.lock").write_bytes((path/"Cargo.lock").read_bytes())
    return [json.loads(s) for s in raw.splitlines()]


def arguments(case,values):
    return ",".join(f"{v}{ty}" for v,ty in zip(values,case["types"],strict=True))


def emit(case,index):
    types = case["types"]
    pattern = ",".join("a"+str(i) for i in range(len(types)))+","
    code = [f"#[cfg(test)] #[test] fn p297_case_{index}() {{", "extern crate std;"]
    for arm,rows in case["rows"].items():
        items = ",".join("("+arguments(case,r)+",)" for r in rows)
        code.append(f'for (i,&({pattern})) in [{items}].iter().enumerate() {{')
        code.append(f'std::eprintln!("P297_BEGIN {index} {arm} {{}}",i);')
        code.append(f'let ok = std::panic::catch_unwind(|| {{ let _ = {case["name"]}({pattern}); }}).is_ok();')
        code.append(f'std::println!("\\nP297 {index} {arm} {{}} {{}}",i,ok); }}')
    return "\n"+"\n".join(code)+"\n}\n"


def append(target,cases):
    for i,c in enumerate(cases):
        with (target/c["path"]).open("a") as out:
            out.write(emit(c,i))


def campaign(target,tag,cases):
    append(target,cases)
    report = call(target,tag+"-test","cargo","+stable","test","--lib","p297_case_",
                  "--","--nocapture","--test-threads=1",limit=240,required=False)
    return report


def proof(target,tag,case,values):
    path = target/case["path"]
    original = path.read_bytes()
    try:
        args = arguments(case,values) if values is not None else ",".join(
            f"kani::any::<{ty}>()" for ty in case["types"])
        with path.open("a") as f:
            f.write('\n#[cfg(kani)] #[kani::proof]\nfn p297_obligation() {\n')
            f.write('    let _ = '+case["name"]+'('+args+');\n')
            f.write('    kani::cover!(true,"P297_RETURN");\n}\n')
        call(target,tag,"cargo","kani","--lib","--harness","p297_obligation",limit=120,required=False)
    finally:
        path.write_bytes(original)


def execute(root,repo,rev,*,reveal=False):
    git = root/"checkout"
    git.mkdir()
    call(root,"compiler","rustc","+stable","-vV")
    call(root,"verifier","kani","--version")
    call(git,"init","git","init","-q")
    call(git,"fetch","git","fetch","--depth=2","--no-tags","https://github.com/"+repo+".git",rev,limit=180)
    if call(git,"head","git","rev-parse","FETCH_HEAD").strip()!=rev:
        raise ValueError("revision")
    target = tree(root,git,rev,"source")
    if reveal:
        cases = json.loads((HERE/"sealed"/(sys.argv[1]+".json")).read_text())
        campaign(target,"reveal",cases)
        return
    prev = call(git,"prev","git","rev-parse",rev+"^").strip()
    previous = tree(root,git,prev,"previous")
    sample = draws(root)
    start = time.monotonic()
    report = discover(target,previous)
    report.update(repo=repo,revision=rev,prior=prev)
    sources = {p.relative_to(target).as_posix():p.read_text().splitlines()
               for p in (target/"src").rglob("*.rs")}
    cases = report["candidates"][:8]
    for case in cases:
        case["rows"] = inputs(case,sources,sample)
    report["analysis_seconds"] = time.monotonic()-start
    (OUT/"plan.json").write_text(json.dumps(report,indent=2))
    print("Selected",[(c["name"],c["score"]) for c in cases],flush=True)
    if not cases:
        return
    results = campaign(target,"discovery",cases)
    failed = []
    for line in results.splitlines():
        if line.startswith("P297 ") and line.endswith(" false"):
            _,index,arm,row,_ = line.split()
            failed.append((int(index),arm,int(row)))
    # Restore a clean tree for Kani. Symbolic selection is independent of outcomes.
    clean = tree(root,git,rev,"kani")
    if (target/"Cargo.lock").exists():
        (clean/"Cargo.lock").write_bytes((target/"Cargo.lock").read_bytes())
        (OUT/"subject.lock").write_bytes((target/"Cargo.lock").read_bytes())
    if failed:
        index,arm,row = failed[0]
        proof(clean,"replay",cases[index],cases[index]["rows"][arm][row])
    proof(clean,"symbolic",cases[0],None)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        execute(Path(tmp),sys.argv[2],sys.argv[3],reveal="--reveal" in sys.argv)
