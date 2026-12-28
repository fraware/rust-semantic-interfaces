"""Independent plain-rustc baseline and validator. No kit imports."""
import json
from pathlib import Path
import subprocess
import tempfile
import time

OUT = Path("evidence-run").resolve()


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def evaluate(case, log, root):
    commands = []
    def run(label, *args):
        start = time.perf_counter()
        p = subprocess.run(args, cwd=root, capture_output=True, timeout=180)
        commands.append(dict(label=label, args=list(map(str, args)), rc=p.returncode,
                             seconds=time.perf_counter()-start))
        (log / "commands.json").write_text(json.dumps(commands, indent=2))
        (log / (label + ".out")).write_bytes(p.stdout)
        (log / (label + ".err")).write_bytes(p.stderr)
        return p

    def native(side, phase):
        tag = phase + "-" + side
        pin = "+" + case[side]
        p = run(tag, "rustc", pin, "--edition=2021", "--error-format=json", "probe.rs")
        events = [json.loads(line) for line in p.stderr.splitlines()]
        info = dict(rc=p.returncode, codes=[d["code"]["code"] for d in events if d.get("code")],
                    advice=case["trait"].encode() + b"::" in p.stderr)
        if p.returncode == 0:
            app = run(tag + "-execute", "./probe")
            need(app.returncode == 0, "execution failure")
            info.update(value=app.stdout.decode().strip(), marker=app.stderr == b"TRAIT\n")
        return info

    file = root / "probe.rs"
    file.write_text(case["src"])
    result = {s: native(s, "native") for s in ("before", "after")}
    kit = log / "kit"
    p = run("review", "rust-semantic-compat", "resolve", file, "--before", case["before"],
            "--after", case["after"], "--trait", case["trait"], "--expect", case["expect"], "--out", kit)
    report = json.loads((kit / "resolution.json").read_text())
    result.update(status=report["status"], rc=p.returncode, patch=(kit / "candidate.patch").exists())
    need(file.read_text() == case["src"], "source changed")
    for side in ("before", "after"):
        obs = report["results"].get(case[side] + "/original", {})
        need(obs.get("compiled") == (result[side]["rc"] == 0), "incomplete native comparison")
    need(result["before"].get("marker"), "no prior trait execution")
    if result["patch"]:
        need(run("apply", "git", "apply", kit / "candidate.patch").returncode == 0, "patch application")
        body = case["src"].split("fn observe", 1)[1].split("{", 1)[1].split("}", 1)[0].strip()
        need(case["qualification"] and file.read_text() == case["src"].replace(body, case["qualification"], 1),
             "wrong repair extent")
        for side in ("before", "after"):
            checked = native(side, "patched")
            need(checked.get("marker") and checked["value"] == case["expect"], "invalid repair")
        # A buildable tampered repair must fail the separate marker check.
        file.write_text(file.read_text().replace('eprintln!("TRAIT");', 'eprintln!("OTHER");'))
        corrupt = native("after", "tampered")
        need(corrupt.get("marker") is False and corrupt["value"] == case["expect"], "weak negative control")
        result["independent"] = True
    result.update(native_s=sum(c["seconds"] for c in commands if c["label"].startswith("native-")),
                  review_s=next(c["seconds"] for c in commands if c["label"] == "review"),
                  validation_s=sum(c["seconds"] for c in commands if c["label"].startswith(("apply", "patched"))))
    result["correct"] = (result["status"] == case["verdict"]
                         and result["patch"] == bool(case["qualification"])
                         and result["rc"] == (1 if case["qualification"] or case["id"] == "drift"
                                             else 0 if case["verdict"] == "stable" else 2))
    return result


if __name__ == "__main__":
    OUT.mkdir()
    rows = []
    for case in json.loads(Path(__file__).with_name("cases.json").read_text()):
        log = OUT / case["id"]
        log.mkdir()
        with tempfile.TemporaryDirectory() as folder:
            try:
                row = evaluate(case, log, Path(folder))
            except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
                row = {"error": str(exc)}
        row["id"] = case["id"]
        print("P20", case["id"], row.get("status"), row.get("correct"), row.get("error"), flush=True)
        rows.append(row)
        (OUT / "results.json").write_text(json.dumps(rows, indent=2))
    need(all(r.get("correct") for r in rows), "review incomplete slots")
