"""P14 historical transfer. Uses the installed CLI only, never its Python APIs."""
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import tomllib
import traceback

DATA = json.loads(Path(__file__).with_name("cases.json").read_text())
OUT = Path("p14-evidence").resolve()
LOW, HIGH = "1.70.0", "1.90.0"
BASE = '[package]\nname = "transfer"\nversion = "0.1.0"\nedition = "2021"\n'


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(root):
    return {str(p.relative_to(root)): digest(p) for p in root.rglob("*") if p.is_file()}


def source(case, key="body"):
    return case["signature"] + " {\n    " + case[key] + "\n}\n"


def invoke(folder, label, cwd, args):
    start = time.perf_counter()
    p = subprocess.run(args, cwd=cwd, timeout=220, capture_output=True)
    elapsed = time.perf_counter() - start
    for channel in ("stdout", "stderr"):
        (folder / f"{label}.{channel}").write_bytes(getattr(p, channel))
    with (folder / "commands.jsonl").open("a") as log:
        print(json.dumps(dict(command=args, label=label, exit=p.returncode,
                              cwd=str(cwd), seconds=elapsed)), file=log)
    return p


class Row:
    def __init__(self, case, group, floor, scratch):
        self.case, self.group, self.floor = case, group, floor
        self.before = max("1.72.0", floor)  # all selected minor versions have two digits
        self.tmp = scratch
        self.folder = OUT / (group + "-" + case["lint"].split("::")[-1])
        self.folder.mkdir()
        self.original = self.folder / "input"
        (self.original / "src").mkdir(parents=True)
        self.rs = self.original / "src/lib.rs"
        self.rs.write_text(source(case) + "\n#[test]\nfn behavior() {\n    " + case["test"] + "\n}\n")
        (self.original / "Cargo.toml").write_text(BASE)
        p = invoke(self.folder, "lock", self.original,
                   ["cargo", "+" + LOW, "generate-lockfile", "--offline"])
        require(p.returncode == 0, "lock generation")
        self.files = inventory(self.original)
        self.result = dict(group=group, lint=case["lint"], floor=floor, before=self.before)

    def clone(self, name):
        return shutil.copytree(self.original, self.tmp / name)

    def cargo(self, root, label, pin, action):
        args = ["cargo", "+" + pin, action, "--offline", "--locked", "--all-targets",
                "--target-dir", str(self.tmp / ("build-" + label))]
        if action == "test":
            p = invoke(self.folder, label, root, args)
            return p.returncode == 0 and b"1 passed; 0 failed" in p.stdout
        args.append("--message-format=json")
        if action == "clippy":
            args.extend(["--", "-D", "warnings"])
        p = invoke(self.folder, label, root, args)
        events = [json.loads(line) for line in p.stdout.splitlines() if line.strip()]
        finish = [e["success"] for e in events if e["reason"] == "build-finished"]
        require(p.returncode in (0, 101) and len(finish) == 1 and finish[0] is (p.returncode == 0),
                label + " incomplete compilation")
        errors = [e["message"] for e in events if e["reason"] == "compiler-message"
                  and e["message"]["level"] == "error"]
        require(bool(errors) == bool(p.returncode), label + " missing diagnostics")
        sites = set()
        for error in errors:
            code = (error.get("code") or {}).get("code", "")
            primary = [s for s in error["spans"] if s["is_primary"]]
            # Older rustc appends a spanless error count. It is not a second source site.
            if (not primary and not code and not error["spans"]
                    and re.fullmatch(r"aborting due to (?:[0-9]+ )?previous errors?", error["message"])):
                continue
            require(primary, label + " unlocated diagnostic")
            for span in primary:
                sites.add((code, span["file_name"], span["line_start"], span["column_start"]))
        require(bool(sites) == bool(errors), label + ' missing primary errors')
        return sorted(sites)

    def gates(self, root, tag):
        return dict(floor=self.cargo(root, tag + "-low", self.floor, "test"),
                    latest=self.cargo(root, tag + "-high", HIGH, "test"),
                    before=self.cargo(root, tag + "-old", self.before, "clippy"),
                    after=self.cargo(root, tag + "-new", HIGH, "clippy"))

    def native(self):
        original = self.clone("baseline")
        r = self.result
        r["original"] = self.gates(original, "original")
        if self.group == "control":
            return
        edit = self.clone("edit")
        path = edit / "src/lib.rs"
        path.write_text(path.read_text().replace(source(self.case), source(self.case, "edit")))
        r["reference_floor"] = self.cargo(edit, "edit-check", self.floor, "check")
        r["reference_high"] = self.cargo(edit, "edit-lint", HIGH, "clippy")
        r["reference_tests"] = self.cargo(edit, "edit-tests", HIGH, "test")
        policy = self.clone("policy")
        (policy / "Cargo.toml").write_text(BASE + f'rust-version = "{self.floor[:-2]}"\n')
        r["policy"] = self.gates(policy, "policy")
        r["policy_pass"] = green(r["policy"])
        errors = r["original"]["after"]
        transition = (r["original"]["floor"] and r["original"]["latest"]
                      and not r["original"]["before"] and len(errors) == 1
                      and errors[0][:3] == (self.case["lint"], "src/lib.rs", 2))
        r["opportunity"] = bool(transition and r["reference_floor"]
                                and all(site[1:3] == ("src/lib.rs", 2) and site[0].startswith("E")
                                        for site in r["reference_floor"])
                                and not r["reference_high"] and r["reference_tests"]
                                and r["policy_pass"])

    def diagnose(self):
        output = self.folder / "kit"
        p = invoke(self.folder, "kit", self.tmp, [
            "rust-semantic-compat", "diagnose", str(self.original / "Cargo.toml"),
            "--floor", self.floor, "--before", self.before, "--after", HIGH, "--out", str(output)])
        self.result.update(exit=p.returncode, message=p.stderr.decode().strip())
        require(inventory(self.original) == self.files, "input changed")
        self.report = json.loads((output / "diagnosis.json").read_text())
        self.result["recorded_lint"] = self.report.get("lint")
        self.result.update(status=self.report["status"], patch=(output / "candidate.patch").exists())

    def autofix(self):
        auto = self.clone("automatic")
        p = invoke(self.folder, "fix", auto, ["cargo", "+" + HIGH, "clippy", "--fix",
                   "--offline", "--locked", "--allow-no-vcs", "--allow-dirty", "--all-targets",
                   "--target-dir", str(self.tmp / "fix")])
        edited = (auto / "src/lib.rs").read_bytes()
        (self.folder / "automatic.rs").write_bytes(edited)
        self.result.update(auto_exit=p.returncode, auto_changed=edited != self.rs.read_bytes(),
                           auto_floor=self.cargo(auto, "automatic-check", self.floor, "check"))

    def score(self):
        r, d = self.result, self.report
        root = self.folder / "kit"
        require(d["inputs"] == self.files, "incorrect input hashes")
        for version in (self.floor, self.before, HIGH):
            require(d["commits"][version] == DATA["versions"][version], "pin drift")
        for entry in d["commands"].values():
            for channel in ("stdout", "stderr"):
                require(digest(root / entry[channel]) == entry[channel + "_sha256"], "stream mismatch")
        if not r["patch"]:
            require(r["exit"] in (1, 2) and r["status"] != "validated_candidate", "bad refusal")
            return
        r["valid_patch"] = False
        path = root / "candidate.patch"
        require(digest(path) == d["patch_sha256"] and r["exit"] == 0
                and r["status"] == "validated_candidate", "patch status")
        repaired = self.clone("applied")
        p = invoke(self.folder, "apply", repaired, ["git", "apply", "--no-index", str(path)])
        require(p.returncode == 0, "patch application")
        expected = tomllib.loads(BASE)
        expected["package"]["rust-version"] = self.floor[:-2]
        require(tomllib.loads((repaired / "Cargo.toml").read_text()) == expected, "wrong policy")
        other = inventory(repaired)
        other["Cargo.toml"] = self.files["Cargo.toml"]
        require(other == self.files, "other source changes")
        r["verified"] = self.gates(repaired, "verified")
        r["diagnosis_matches"] = ([(d["lint"], d["file"], d["line"], d["column"])]
                                  == r["original"]["after"]
                                  and d["floor_errors"] == sorted({s[0] for s in r["reference_floor"]}))
        r["valid_patch"] = r.get("opportunity", False) and green(r["verified"]) and r["diagnosis_matches"]


def green(gates):
    return gates["floor"] and gates["latest"] and not gates["before"] and not gates["after"]


def main():
    OUT.mkdir()
    shutil.copyfile(Path(__file__).with_name("cases.json"), OUT / "cases.json")
    for pin, sha in DATA["versions"].items():
        p = invoke(OUT, pin, OUT, ["rustc", "+" + pin, "-vV"])
        require(p.returncode == 0 and "commit-hash: " + sha in p.stdout.decode().splitlines(), pin)
    cases = DATA["cases"]
    batch = [(c, "primary", LOW, i) for i, c in enumerate(cases)]
    batch += [(c, "reported", c["floor"], i) for i, c in enumerate(cases) if c["floor"] != LOW]
    batch += [(c, "support", c["support"], i) for i, c in enumerate(cases)]
    batch += [(dict(lint="control::clean", signature="pub fn id(n: usize) -> usize",
                    body="n", test="assert_eq!(id(4), 4);"), "control", LOW, 0),
              (dict(lint="control::multi", signature=cases[0]["signature"],
                    body=cases[0]["body"] + "\n}\n" + cases[1]["signature"] + " {\n    " + cases[1]["body"],
                    test=cases[0]["test"] + "\n    " + cases[1]["test"]), "control", LOW, 1)]
    results = []
    for case, group, floor, i in batch:
        result = dict(group=group, lint=case["lint"], floor=floor)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                row = Row(case, group, floor, Path(tmp))
                result = row.result
                steps = [row.native, row.diagnose]
                if i % 2:
                    steps.reverse()
                for fn in steps + [row.score, row.autofix]:
                    start = time.monotonic()
                    fn()
                    result[fn.__name__ + "_s"] = round(time.monotonic() - start, 4)
        except Exception as exc:
            traceback.print_exc()
            result["error"] = str(exc)
        print("P14 " + json.dumps(result), flush=True)
        results.append(result)
        (OUT / "results.json").write_text(json.dumps(results, indent=2))
    require(all("error" not in r and r.get("valid_patch", True) for r in results),
            "unresolved execution or invalid recommendation")


if __name__ == "__main__":
    main()
