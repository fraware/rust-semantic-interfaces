"""Post hoc fs2 replay. Keep lockfile fixed and exclude only nightly benchmarks."""
from history import OUT, need, Path, json, tempfile, subprocess, time, difflib
import zipfile


def recover(repo):
    case = json.loads(Path(__file__).with_name("history.json").read_text())[1]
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
    with zipfile.ZipFile("evidence/p20/real-1-17518058151.zip") as z:
        (repo / "Cargo.lock").write_bytes(z.read("Cargo.lock"))
        (OUT / "two.patch").write_bytes(z.read("repair.patch"))
    run("deps", "cargo", "+" + case["before"], "fetch", "--locked")
    lib = repo / "src/lib.rs"
    src = lib.read_text()
    need(src.count("#[bench]") == 9, "bench count")
    lib.write_text(src.replace("#![cfg_attr(test, feature(test))]", "")
                   .replace("extern crate test;", "").replace("#[bench]", "#[cfg(any())]\n    #[bench]"))
    (OUT / "bench.patch").write_bytes(run("bench", "git", "diff").stdout)
    unix = repo / "src/unix.rs"
    old = unix.read_text()
    need(old.count("file3.try_lock_shared().unwrap_err().raw_os_error()") == 1, "site")
    new = old.replace("file3.try_lock_shared().unwrap_err().raw_os_error()",
                      "FileExt::try_lock_shared(&file3).unwrap_err().raw_os_error()")
    (OUT / "third.patch").write_text("".join(difflib.unified_diff(
        old.splitlines(True), new.splitlines(True), "a/src/unix.rs", "b/src/unix.rs")))
    for phase in ("original", "two", "third"):
        if phase != "original":
            run("apply-"+phase, "git", "apply", str(OUT / (phase + ".patch")))
        for side in ("before", "after"):
            label = phase + "-" + side
            run(label, "cargo", "+" + case[side], "test", "--lib", "--locked", "--offline",
                "--target-dir", label, "--", "--test-threads=1", check=False)


if __name__ == "__main__":
    OUT.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        recover(Path(tmp))
