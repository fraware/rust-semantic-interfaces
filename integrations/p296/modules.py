"""Follow-up adapter for file-backed proof modules. Preserve their Rust bodies."""
import re
import sys
import tempfile
import time
from pathlib import Path, PurePosixPath
from bind import git, sha
from history import call
from run import execute, context
import trial


def expand(root,rev,path,seen):
    if path in seen or ".." in PurePosixPath(path).parts:
        raise ValueError("ambiguous module")
    source = git(root,"show",rev+":"+path)
    seen[path] = sha(source)
    if b"#[path" in source or b"include!(" in source:
        raise ValueError("unsupported path resolution")
    directory = PurePosixPath(path).with_suffix("")
    def inline(m):
        child = str(directory/(m[1].decode()+".rs"))
        return b"mod "+m[1]+b" {\n"+expand(root,rev,child,seen)+b"\n}"
    return re.sub(rb"^mod (\w+);$",inline,source,flags=re.M)


def main(root,repo,rev,path,*selected):
    config = context(root)
    src = root/"repo"
    src.mkdir()
    call(src,"init","git","init","-q")
    call(src,"fetch","git","fetch","--depth=2","--no-tags","https://github.com/"+repo+".git",rev,limit=240)
    started = time.monotonic()
    files = {}
    raw = expand(src,rev,path,files)
    facts,data = trial.controlled(src,rev,path,selected[0],source=raw)
    facts.update(repository=repo,modules=files,binding_seconds=time.monotonic()-started)
    started = time.monotonic()
    facts["native"] = trial.native_choices(data["old"],facts)
    facts["selection_seconds"] = time.monotonic()-started
    execute(root,facts,data,config,selected,limit=240,flags=("-Z","stubbing"))


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp),*sys.argv[1:])
