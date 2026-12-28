"""Run the upstream std-only meter module as its own crate, without the parent build graph."""
from runner import Trial, Path, tempfile, OUT
from replay import EDM
from infer import instrument
import sys
import hashlib

def run(tmp, mode, projection):
    t = Trial(Path(tmp),*EDM)
    t.checkout(mode,t.parent if mode=="old" else t.fix)
    name = "verify_meter_spent" if mode=="old" else "verify_meter_roll"
    file = t.base/"crates/edm-core/src/quota.rs"
    data = file.read_bytes()
    (OUT/"module.sha256").write_text(hashlib.sha256(data).hexdigest())
    t.base = t.base/"p27-module"
    t.base.mkdir()
    (t.base/"Cargo.toml").write_text('[package]\nname="quota-probe"\nversion="0.0.0"\nedition="2021"\n[lib]\npath="lib.rs"\n[workspace]\n')
    path = t.base/"lib.rs"
    path.write_bytes(data)
    t.call("suite","cargo","test","--lib")
    args = ["prlimit","--as=8500000000","--","cargo","kani","--lib","-Z","function-contracts",
            "--default-unwind","3","--harness",name]
    projected = data
    if projection:
        marker = b"#[kani::proof_for_contract(Meter::spent)]"
        if data.count(marker)!=1:
            raise ValueError("unexpected proof shape")
        projected = data.replace(marker,b"#[kani::proof]")
    else:
        t.call("original",*args,timeout=80)
    path.write_bytes(instrument(instrument(projected,name),"roll"))
    t.call("patch","git","diff","--no-index",file,path)
    t.call("observed",*args,timeout=80)
    needle = b"if over {"
    if data.count(needle)!=1:
        raise ValueError("ambiguous branch")
    path.write_bytes(data.replace(needle,needle+b'\n eprintln!("P27 period reset");'))
    t.call("native","cargo","test","--lib","the_allowance_is_spent_and_comes_back_after_its_period","--","--nocapture")


def main(projection=False):
    with tempfile.TemporaryDirectory() as tmp:
        run(tmp,sys.argv[1],projection)


if __name__=="__main__":
    main()
