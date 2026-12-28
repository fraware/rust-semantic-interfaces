"""Development incidents. Unknowns and timeouts are retained."""
from runner import Trial, OUT, Path, tempfile
import sys


def fluids(t):
    for name,sha in (("before",t.parent),("after",t.fix)):
        t.checkout(name,sha)
        args = ["cargo","kani","-p","tpt-fluids-verify"]
        if name=="before":
            t.call(name,*args)
        else:
            t.call(name+"-default",*args)
        args += ["--features","kani","--keep-temps"]
        t.call(name+"-enabled",*args,"--harness","moc_courant_condition_is_exact_at_its_limit")
        t.snapshot(name)


def clock(t):
    for name,sha in (("before",t.parent),("after",t.fix)):
        t.checkout(name,sha)
        args = ["cargo","kani","--lib","-Z","function-contracts","-Z","loop-contracts",
                "--harness","verify_from_ptp_duration_contract","--output-format=regular"]
        if name=="before":
            t.call(name,*args)
        t.call(name+"-enabled",*args,"-Z","stubbing","--keep-temps")
        t.snapshot(name)
        src = t.base/"src/epoch/kani_verif.rs"
        (OUT/(name+".rs")).write_bytes(src.read_bytes())
        if name=="after":
            s = src.read_text()
            i = s.index("{",s.index("fn stub_leap_seconds("))+1
            src.write_text(s[:i]+'\n    kani::cover!(true, "P26 model");\n'+s[i:])
            t.call("observed",*args,"-Z","stubbing")
            t.call("patch","git","diff")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        if sys.argv[1]=="clock":
            clock(Trial(Path(tmp),"nyx-space/hifitime","6e91396b794b1c8d024e5fc4444c1727c05df35c"))
        else:
            fluids(Trial(Path(tmp),"tpt-solutions/tpt-fluids","0feaea90d506810622979cf52f84a6567a4377ca"))
