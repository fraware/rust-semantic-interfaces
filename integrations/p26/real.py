"""Compare unmodified proofs with automatically generated reach and consistency checks."""
from runner import Trial, OUT, Path, tempfile
from generate import inventory, observe, comparison
import json
import sys


def cobalt(t):
    t.checkout("pinned",t.fix)
    path = t.base/"crates/kobo-browser/src/kani_checks.rs"
    data = path.read_bytes()
    (OUT/"inventory.json").write_text(json.dumps(inventory(data),indent=2))
    names = [name for name in inventory(data) if name.startswith(("populated_back_","populated_forward_"))]
    if len(names)!=2:
        raise ValueError("expected two directional harnesses")
    t.call("suite","cargo","test","--lib","-p","kobo-browser-core","-p","kobo-web-document")
    for idx,name in enumerate(names):
        args = ["cargo","kani","-p","kobo-browser-core","--lib","-Z","stubbing",
                "--harness",name,"--output-format=regular","--keep-temps"]
        for mode,body in (("original",data),("all",observe(data,name)),
                          ("zero",observe(data,name,0)),("one",observe(data,name,1))):
            tag = str(idx)+"-"+mode
            path.write_bytes(body)
            t.call(tag,*args,timeout=140)
            if mode=="original":
                t.snapshot(tag)
            else:
                t.call(tag+"-patch","git","diff","--",path)
    path.write_bytes(data)
    lib = t.base/"crates/kobo-web-document/src/url.rs"
    added = comparison(data,names[0],lib.read_bytes(),"parse")
    lib.write_bytes(lib.read_bytes()+added)
    t.call("obligation","git","diff","--",lib)
    t.call("production","cargo","test","-p","kobo-web-document","--lib","p26::agreement","--","--nocapture")


def fluids(t):
    t.checkout("next",t.fix)
    args = ["cargo","kani","-p","tpt-fluids-verify","--features","kani","--keep-temps"]
    t.call("enabled",*args,"--harness","moc_courant_condition_is_exact_at_its_limit")
    t.snapshot("enabled")
    t.call("default","cargo","kani","-p","tpt-fluids-verify")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        if sys.argv[1]=="browser":
            cobalt(Trial(Path(tmp),"BandarLabs/Cobalt","0eb00fc17f0dae739b77432d873828c2ce74da6f",single=True))
        else:
            fluids(Trial(Path(tmp),"tpt-solutions/tpt-fluids","af421607bb2817545400e95708081006c6356501"))
