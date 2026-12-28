"""Bounded read-only historical search. Does not execute repository code."""
import json
import sys
from pathlib import Path
import subprocess
import tempfile
from bind import git, standalone
from history import OUT, call
from trial import native_choices


def scan(root,repo,rev,i):
    call(root,f"init-{i}","git","init","-q")
    call(root,f"fetch-{i}","git","fetch","--depth=220","--no-tags","--filter=blob:none",
         "https://github.com/"+repo+".git",rev,limit=120)
    history = git(root,"rev-list","--first-parent",rev).decode().splitlines()
    result = {}
    for commit in history[:-1]:
        files = git(root,"diff","--name-only",commit+"^",commit).decode().splitlines()
        if len(files)!=1 or not files[0].endswith(".rs"):
            continue
        path = files[0]
        try:
            if b"#[kani::proof]" not in git(root,"show",commit+":"+path):
                continue
            facts, data = standalone(root,commit)
            result[commit] = dict(file=path,harnesses=list(facts["harnesses"]),
                                  native=native_choices(data["old"],facts),
                                  functions=[s["function"] for s in facts["sites"]])
        except (ValueError,subprocess.CalledProcessError) as err:
            result[commit] = dict(file=path,error=str(err)[:160])
    return dict(count=len(history)-1,results=result)


if __name__=="__main__":
    call(OUT,"compiler","rustc","-vV")
    pins = json.loads(Path(__file__).with_name("pins.json").read_text())
    for i,(repo,rev) in enumerate(pins.items()):
        if len(sys.argv) > 1 and repo != sys.argv[1]:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            try:
                row = scan(Path(tmp),repo,rev,i)
            except (subprocess.SubprocessError,ValueError) as err:
                row = dict(error=str(err)[:180])
            (OUT/f"scan-{i}.json").write_text(json.dumps(dict(repo=repo,rev=rev,**row),indent=2))
            print(repo,row.get("count"),len(row.get("results",{})))
