"""Replay a calibration witness through a separate consumer crate."""
from pathlib import Path
import tempfile
from history import OUT, call
from run import tree

PIN = "73193b7c836794c2a0ea7f73698fa65bb77bd8f5"
CHECK = """
fn main() {
    for year in [2000, i32::MIN, i32::MAX] {
        let v = std::panic::catch_unwind(||
            hifitime::Epoch::maybe_from_gregorian_tai(year,12,31,23,59,1,1));
        println!("YEAR {} {}",year,match v {
            Ok(Ok(_)) => "accepted", Ok(Err(_)) => "error", Err(_) => "panic"
        });
    }
}
"""


def main(root):
    call(root,"compiler","rustc","+stable","-vV")
    git = root/"git"
    git.mkdir()
    call(git,"init","git","init","-q")
    call(git,"fetch","git","fetch","--depth=1","--no-tags","https://github.com/nyx-space/hifitime.git",PIN)
    call(git,"head","git","rev-parse","FETCH_HEAD")
    tree(root,git,PIN,"upstream")
    client = root/"client"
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
