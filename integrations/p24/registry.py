"""Cross two registry releases and a consumer source edit independently."""
from pathlib import Path
import tempfile
from control import Run, PINS

SOURCE = """use std::fs::File;
use fs2::FileExt;
use itertools::Itertools;

fn release(file: &File) -> std::io::Result<()> {
    file.unlock()
}

fn label() -> String {
    [1, 2, 3].into_iter().join("/")
}

fn main() {
    let file = File::open("Cargo.toml").unwrap();
    FileExt::lock_shared(&file).unwrap();
    release(&file).unwrap();
    assert_eq!(label(), "1/2/3");
}
"""


def run(base):
    t = Run(base, PINS[0])
    t.setup()
    wrapper = base/"wrapper"
    wrapper.write_text("""#!/bin/bash
set -eu
if [[ " $* " == *" --crate-name sample "* && " $* " == *" src/main.rs "* ]]; then
    shift
    exec "$DRIVER" --sysroot "$ROOT" "$@"
fi
exec "$@"
""")
    wrapper.chmod(0o700)
    for rev, fs, it in [("old","0.4.2","0.13.0"), ("new","0.4.3","0.14.0")]:
        repo = base/rev
        (repo/"src").mkdir(parents=True)
        manifest = f"""[package]
name = "sample"
edition = "2021"
version = "0.1.0"
[dependencies]
fs2 = "={fs}"
itertools = "={it}"
"""
        (repo/"Cargo.toml").write_text(manifest)
        (repo/"src/main.rs").write_text(SOURCE)
        t.run(rev+"-fetch","cargo","fetch",cwd=repo)
        (t.out/(rev+".lock")).write_bytes((repo/"Cargo.lock").read_bytes())
        for edit in ("plain","edited"):
            name = rev+"-"+edit
            body = SOURCE if edit=="plain" else (
                "// Authorized source edit\n"+SOURCE.replace("file: &File","input: &File")
                .replace("file.unlock()", "FileExt::unlock(input)"))
            (repo/"src/main.rs").write_text(body)
            (t.out/(name+".rs")).write_text(body)
            t.run(name+"-native","cargo","run","--frozen",cwd=repo)
            t.run(name+"-capture","cargo","rustc","--frozen","--","-Cmetadata="+name,
                  cwd=repo,RUSTC_WORKSPACE_WRAPPER=str(wrapper),DRIVER=str(t.driver),
                  ROOT=t.root,P24_OUTPUT=str(t.out/(name+".tsv")))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
