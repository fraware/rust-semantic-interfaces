"""Post hoc automatic binding pilot on a real library."""
from history import OUT, need, Path, json, tempfile, subprocess, time, difflib
from cargo_binding import bind, target


def replay(repo):
    case = json.loads(Path(__file__).with_name("history.json").read_text())[0]
    commands = []

    def run(label, *args, check=True):
        t = time.perf_counter()
        p = subprocess.run(args, cwd=repo, capture_output=True, timeout=300)
        commands.append(dict(label=label, args=args, rc=p.returncode, seconds=time.perf_counter()-t))
        (OUT / "commands.json").write_text(json.dumps(commands, indent=2))
        (OUT / (label + ".out")).write_bytes(p.stdout)
        (OUT / (label + ".err")).write_bytes(p.stderr)
        print("P20", label, p.returncode, flush=True)
        need(not check or p.returncode == 0, label)
        return p

    for side in ("before", "after"):
        run("install-"+side, "rustup", "toolchain", "install", case[side], "--profile", "minimal")
    run("init", "git", "init")
    run("fetch", "git", "fetch", "--depth=1", "https://github.com/" + case["repo"] + ".git", case["rev"])
    run("checkout", "git", "checkout", "--detach", case["rev"])
    need(run("head", "git", "rev-parse", "HEAD").stdout.decode().strip() == case["rev"], "head")
    run("deps", "cargo", "+" + case["before"], "fetch", "--locked")
    (OUT / "Cargo.lock").write_bytes((repo / "Cargo.lock").read_bytes())
    mir = {}
    method = "try_lock_shared"
    for phase in ("original", "qualified"):
        for side in ("before", "after"):
            label = phase + "-" + side
            flags = ["--lib", "--locked", "--offline", "--target-dir", label]
            cargo = ["cargo", "+" + case[side]]
            p = run(label, *cargo, "rustc", *flags, "--message-format=json", "--", "--emit=mir")
            path, = (repo / label / "debug/deps").glob("ironbarrel*.mir")
            mir[label] = path.read_text()
            (OUT / (label + ".mir")).write_bytes(path.read_bytes())
            print("P20", label, target(mir[label], method), flush=True)
            if label == "original-before":
                messages = p.stdout.decode()
        if phase == "original":
            old, new = mir["original-before"], mir["original-after"]
            patch = bind(repo, messages, old, new, method)
            need(patch, "no patch")
            (OUT / "candidate.patch").write_text(patch)
            run("apply", "git", "apply", str(OUT / "candidate.patch"))
        else:
            for side in ("before", "after"):
                current = mir["qualified-" + side]
                need(target(current, method) == target(old, method), "target mismatch")
                run("test-" + side, "cargo", "+" + case[side], "test", "--lib", "--offline",
                    "--locked", "--target-dir", "qualified-" + side, "--", "--test-threads=1")
            need(bind(repo, messages, mir["qualified-before"], mir["qualified-after"], method)
                 is None, "stable control changed")


if __name__ == "__main__":
    OUT.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        replay(Path(tmp))
