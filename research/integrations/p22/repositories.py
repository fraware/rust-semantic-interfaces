from common import OUT, ROOT, HERE, Trial, PINS
from pathlib import Path
import json
import sys
import tempfile


def replay(t, case):
    repo = t.base/"repo"
    repo.mkdir()
    package = repo/case["package"]
    method = case["method"]
    (OUT/"case.json").write_text(json.dumps(case, indent=2))
    t.setup()

    def git(tag, *args, **kw):
        return t.run(tag, "git", *args, cwd=repo, **kw)

    git("init", "init")
    git("fetch", "fetch", "--depth=1", "https://github.com/"+case["repo"]+".git", case["rev"])
    git("checkout", "checkout", "--detach", case["rev"])
    if git("head", "rev-parse", "HEAD").stdout.decode().strip() != case["rev"]:
        raise ValueError("unexpected revision")
    t.run("deps", "cargo", "+"+PINS["before"], "fetch", cwd=package)
    (OUT/"Cargo.lock").write_bytes((repo/"Cargo.lock").read_bytes())
    wrapper = t.base/"wrapper"
    wrapper.write_text("""#!/bin/bash
set -eu
if [[ " $* " == *" --crate-name $P22_CRATE "* ]]; then
    shift
    exec "$P22_DRIVER" --sysroot "$P22_SYSROOT" "$@"
fi
exec "$@"
""")
    wrapper.chmod(0o700)

    def cargo(tag, side, command, *args, observe=False):
        env = None
        if observe:
            env = dict(t.env[side], RUSTC_WORKSPACE_WRAPPER=str(wrapper), P22_CRATE=case["crate"],
                       P22_OUTPUT=str(OUT/(tag+".tsv")))
        return t.run(tag, "cargo", "+"+PINS[side], command, "--locked", "--offline",
                     "--lib", "--target-dir", t.base/("target-"+side), *args,
                     cwd=package, env=env, check=False)

    def pair(phase):
        for side in PINS:
            name = phase+"-"+side
            cargo(name+"-test", side, "test", "--", "--test-threads=1")
            if phase == "base":
                cargo(name+"-clippy", side, "clippy", "--message-format=json")
            result = cargo(name+"-native", side, "rustc", "--message-format=json", "--",
                           "--emit=mir", "-Cmetadata=n"+phase)
            if result.returncode == 0:
                folder = t.base/("target-"+side)/"debug/deps"
                path = max(folder.glob(case["crate"]+"-*.mir"), key=lambda p:p.stat().st_mtime_ns)
                lines = [s for s in path.read_text().splitlines() if "::"+method+"(" in s]
                (OUT/(name+".calls")).write_text("\n".join(lines))
                path.unlink()
            tag = name+"-direct"
            p = cargo(tag, side, "rustc", "--", "-Cmetadata=d"+phase, observe=True)
            if p.returncode == 0 and not (OUT/(tag+".tsv")).exists():
                raise ValueError("no compiler observations")

    pair("base")
    paths = [OUT/("base-"+s+"-direct.tsv") for s in PINS]
    if not all(p.is_file() for p in paths):
        return
    t.run("review", sys.executable, "-m", "compatkit.direct", "--root", repo,
          "--before", paths[0], "--after", paths[1], "--method", method,
          "--out", OUT/"plan", "--policy", "preserve", cwd=ROOT, check=False)
    if "upstream" in case:
        git("get-fix", "fetch", "--depth=1", "https://github.com/"+case["repo"]+".git", case["upstream"])
        diff = git("native-edit", "diff", case["rev"], case["upstream"], "--", "shared/src").stdout
        if diff and git("apply-native", "apply", "-", data=diff, check=False).returncode == 0:
            pair("upstream")
            git("undo-native", "apply", "-R", "-", data=diff)
    report = json.loads((OUT/"plan/report.json").read_text())
    for mode in report["patches"]:
        diff = (OUT/"plan"/(mode+".diff")).read_bytes()
        if git("apply-"+mode, "apply", "-", data=diff, check=False).returncode:
            continue
        pair(mode)
        git("undo-"+mode, "apply", "-R", "-", data=diff)
        if all((OUT/(mode+"-"+s+"-direct.tsv")).exists() and
               b"test result: ok." in (OUT/(mode+"-"+s+"-test.out")).read_bytes() for s in PINS):
            break


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        replay(Trial(Path(tmp)), json.loads((HERE/"repositories.json").read_text())[int(sys.argv[1])])
