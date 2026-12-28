"""Apply unchanged automatic binding inside the complete upstream checkout."""
import json
from pathlib import Path
import tempfile
import time
import sys
from bind import identity, standalone, sha
from history import OUT, call, EVENTS
from run import context
from trial import native_choices

REPO = "nyx-space/hifitime"
WITNESS = """
#[test]
fn calendar_boundary() {
    let result = hifitime::Epoch::maybe_from_gregorian_tai(i32::MIN, 1, 1, 0, 0, 0, 0);
    println!("calendar returned, is_err={}", result.is_err());
}
"""


def main(root, rev):
    config = context(root)
    call(root,"init","git","init","-q")
    call(root,"fetch","git","fetch","--depth=2","--no-tags","https://github.com/"+REPO+".git",rev)
    start = time.monotonic()
    facts, data = standalone(root,rev)
    facts.update(repository=REPO,binding_seconds=time.monotonic()-start)
    start = time.monotonic()
    facts["native"] = native_choices(data["old"],facts)
    facts["selection_seconds"] = time.monotonic()-start
    path = root/next(iter(facts["old"]))
    call(root,"checkout","git","checkout","--detach",facts["parent"])
    call(root,"cargo","cargo","+stable","-V")
    if not (root/"Cargo.lock").exists():
        call(root,"lock","cargo","+stable","generate-lockfile")
    config["lock"] = sha((root/"Cargo.lock").read_bytes())
    # One original upstream time-scale harness, unchanged in both revisions.
    key = "formal_epoch_reciprocity_tai"
    if key not in facts["harnesses"]:
        raise ValueError("unbound proof")
    args = ["cargo","kani","--lib","--harness",key]
    measurements = {}
    for phase in ("old","probe","new"):
        path.write_bytes(data[phase])
        call(root,phase,*args,limit=240,required=False)
        measurements[phase] = dict(rc=EVENTS[-1]["rc"],source=sha(path.read_bytes()),
                                   lock=sha((root/"Cargo.lock").read_bytes()))
    # Separate diagnostic observation. Do not mix the new test into any proof.
    test = root/"tests/p296_calendar.rs"
    if test.exists():
        raise ValueError("test collision")
    test.parent.mkdir(exist_ok=True)
    test.write_text(WITNESS)
    for phase in ("old","new"):
        path.write_bytes(data[phase])
        call(root,phase+"-native","cargo","+stable","test","--locked","--test",
             "p296_calendar","--","--nocapture",limit=180,required=False)
    (OUT/"cargo.json").write_text(json.dumps(dict(binding=facts,config=config,
        context=identity([config,args]),args=args,runs=measurements),indent=2))


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp),sys.argv[1])
