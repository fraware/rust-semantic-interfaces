"""Replay complete pinned binary repositories. Keep failures and native evidence."""
import hashlib
from pathlib import Path
import tempfile
import sys
import json
from control import Run, PINS, OUT

REPOS = {
    "dotslash": ("meta/dotslash","e17abd742c0575cca10d1b2f62d64269e7f91921"),
    "hld": ("glehmann/hld","90d494056a177fbcf434bbc2dd56519e5c95213f"),
}


def replay(base, name):
    origin, fix = REPOS[name]
    repo = base/"checkout"
    repo.mkdir()
    wrapper = base/"wrapper"
    wrapper.write_text("""#!/bin/bash
set -eu
if [[ " $* " == *" --crate-name $P24_BIN "* && " $* " == *" src/main.rs "* ]]; then
    shift
    exec "$P24_DRIVER" --sysroot "$P24_ROOT" "$@"
fi
exec "$@"
""")
    wrapper.chmod(0o700)
    for i, pin in enumerate(PINS):
        t = Run(base, pin)
        t.setup()

        def git(label, *args):
            return t.run(label,"git",*args,cwd=repo).stdout.decode().strip()

        if not i:
            git("init","init")
            git("fetch","fetch","--depth=2","https://github.com/"+origin+".git",fix)
            parent = git("parent","rev-parse",fix+"^")
            git("diff","diff",parent,fix)
            git("checkout","checkout","--detach",parent)
            t.run("deps","cargo","fetch","--locked",cwd=repo)
            lock = (repo/"Cargo.lock").read_bytes()
            (OUT/"Cargo.lock").write_bytes(lock)
            (OUT/"repo.json").write_text(json.dumps(dict(origin=origin,parent=parent,fix=fix,
                lock=hashlib.sha256(lock).hexdigest()),indent=2))
        target = base/pin
        t.env.update(CARGO_TARGET_DIR=str(target), CARGO_INCREMENTAL="0")
        for stage, rev in (("parent",parent), ("repair",fix)):
            git(stage+"-checkout","checkout","--detach",rev)
            if git(stage+"-head","rev-parse","HEAD") != rev or (repo/"Cargo.lock").read_bytes()!=lock:
                raise ValueError("repository drift")
            def cargo(kind, command, *args, **env):
                return t.run(stage+"-"+kind,"cargo",command,"--frozen",*args,
                             cwd=repo,check=False,**env)

            cargo("test","test","--no-fail-fast","--","--test-threads=1")
            cargo("clippy","clippy","--all-targets","--message-format=json")
            native = cargo("native","rustc","--bin",name,"--","--emit=mir","-Cmetadata=n"+stage)
            if not native.returncode:
                path = max((target/"debug/deps").glob(name+"-*.mir"),key=lambda p:p.stat().st_mtime_ns)
                (t.out/(stage+".mir")).write_bytes(path.read_bytes())
                path.unlink()
            cargo("capture","rustc","--bin",name,"--","-Cmetadata=d"+stage,
                  RUSTC_WORKSPACE_WRAPPER=str(wrapper), P24_BIN=name, P24_DRIVER=str(t.driver),
                  P24_ROOT=t.root, P24_OUTPUT=str(t.out/(stage+".tsv")))
            if git(stage+"-status","status","--porcelain","--untracked-files=no"):
                raise ValueError("tracked files changed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        replay(Path(tmp), sys.argv[1])
