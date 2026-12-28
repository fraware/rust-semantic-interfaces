"""Follow-up to the native replay, outside the frozen one-file sample."""
import json
from pathlib import Path
import tempfile
import time
from bind import bind, git, revisions, sha
from history import OUT, call
from run import context
from cargo_trial import REPO

REV = "509a79ae3482bd5644f3c3dfe48de45531f53e7b"
ADDITIONAL = b"""
#[cfg(kani)]
#[kani::proof]
fn p296_calendar_boundary() {
    let result = Epoch::maybe_from_gregorian_tai(i32::MIN, 1, 1, 0, 0, 0, 0);
    assert!(matches!(result, Err(Errors::Overflow)));
}
"""


def main(root):
    config = context(root)
    call(root,"init","git","init","-q")
    call(root,"fetch","git","fetch","--depth=3","--no-tags","https://github.com/"+REPO+".git",REV)
    start = time.monotonic()
    parent,changed,left,right = revisions(root,REV)
    earlier = git(root,"rev-parse",parent+"^").decode().strip()
    sources = {key:{p:git(root,"show",rev+":"+p) for p in changed}
               for key,rev in [("initial",earlier),("old",parent),("new",REV)]}
    facts, sources["probe"] = bind(sources["old"],sources["new"])
    facts.update(earlier=earlier,parent=parent,revision=REV,trees=[left,right],
                 binding_seconds=time.monotonic()-start)
    call(root,"checkout","git","checkout","--detach",parent)
    call(root,"lock","cargo","+stable","generate-lockfile")
    for phase in ("initial","old","probe","new"):
        for path,raw in sources[phase].items():
            (root/path).write_bytes(raw)
        with (root/"src/epoch.rs").open("ab") as out:
            out.write(ADDITIONAL)
        call(root,phase,"cargo","kani","--lib","--harness","p296_calendar_boundary",
             limit=240,required=False)
    facts.update(config=config,witness=sha(ADDITIONAL),lock=sha((root/"Cargo.lock").read_bytes()))
    (OUT/"boundary.json").write_text(json.dumps(facts,indent=2))


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
