"""Local-only candidate. Compare the December rule with checked addition."""
from pathlib import Path
import tempfile
from consumer import PIN, CHECK
from history import OUT, call
from run import tree

OBLIGATION = """
#[cfg(kani)]
#[kani::proof]
fn p297_december() {
    let y: i32 = kani::any();
    let leap = match y.checked_add(1) {
        Some(next) => january_years(next),
        None => false,
    };
    assert!(is_gregorian_valid(y,12,31,23,59,1,1));
    assert_eq!(is_gregorian_valid(y,12,31,23,59,60,0),leap);
    kani::cover!(y==i32::MAX,"upper edge");
    kani::cover!(leap,"leap year");
}
"""


def main(root):
    call(root,"compiler","rustc","+stable","-vV")
    call(root,"verifier","kani","--version")
    repo=root/"git"
    repo.mkdir()
    call(repo,"init","git","init","-q")
    call(repo,"fetch","git","fetch","--depth=1","--no-tags","https://github.com/nyx-space/hifitime.git",PIN)
    call(repo,"head","git","rev-parse","FETCH_HEAD")
    src=tree(root,repo,PIN,"upstream")
    path=src/"src/epoch/gregorian.rs"
    original=path.read_text()
    guard="month == 12 && january_years(year + 1)"
    if original.count(guard)!=1:
        raise ValueError("unexpected source")
    fixed=original.replace(guard,"month == 12 && year != i32::MAX && january_years(year + 1)")
    for tag,code in [("before",original),("after",fixed)]:
        path.write_text(code+OBLIGATION)
        call(src,tag,"cargo","kani","--lib","--harness","p297_december",limit=120,required=False)
    path.write_text(fixed)
    call(src,"unit","cargo","+stable","test","--lib",limit=240,required=False)
    client=root/"client"
    client.mkdir()
    (client/"Cargo.toml").write_text('[package]\nname="consumer"\nversion="0.1.0"\nedition="2021"\n'
        '[[bin]]\nname="check"\npath="main.rs"\n[dependencies]\nhifitime={path="../upstream"}\n')
    (client/"main.rs").write_text(CHECK)
    for name,args in [("debug",[]),("release",["--release"])]:
        call(client,name,"cargo","+stable","run","--quiet",*args,required=False)
    (OUT/"consumer.lock").write_bytes((client/"Cargo.lock").read_bytes())


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
