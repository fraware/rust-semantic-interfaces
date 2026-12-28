"""Offline P20 acceptance checks. Run from the repository root after sha256sum -c."""
import hashlib
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile

HERE = Path(__file__).parent


def need(test, message):
    if not test:
        raise ValueError(message)


def archive(name):
    path, = Path("evidence/p20").glob(name + "-*.zip")
    return ZipFile(path)


def probes():
    cases = json.loads((HERE / "cases.json").read_text())
    with archive("probes") as z, archive("suggestions") as n:
        results = json.loads(z.read("results.json"))
        native = json.loads(n.read("results.json"))
        need(len(cases) == len(results) == 11 and len(native) == 6, "counts")
        for case, row in zip(cases, results):
            key = case["id"]
            prefix = key + "/kit/"
            report = json.loads(z.read(prefix + "resolution.json"))
            need(key == row["id"] and row["correct"] and
                 case["verdict"] == report["status"] == row["status"], key)
            need(hashlib.sha256(case["src"].encode()).hexdigest() == report["source_sha256"], key)
            for record in report["commands"].values():
                for stream in ("stdout", "stderr"):
                    data = z.read(prefix + record[stream])
                    need(hashlib.sha256(data).hexdigest() == record[stream + "_sha256"], key)
            for label, obs in report["results"].items():
                if obs["compiled"]:
                    mir = z.read(prefix + "logs/" + label + ".mir")
                    need(hashlib.sha256(mir).hexdigest() == obs["mir_sha256"], label)
            patch = prefix + "candidate.patch"
            if not case["qualification"]:
                need(patch not in z.namelist() and not row["patch"], key)
                continue
            need(row["independent"] and row["before"]["advice"] and
                 "unstable_name_collisions" in row["before"]["codes"], key)
            need(row["after"]["codes"] == (["dead_code"] if row["status"] == "redirected"
                                           else ["E0308"]), key)
            data = z.read(patch)
            need(hashlib.sha256(data).hexdigest() == report["patch_sha256"] and
                 case["qualification"].encode() in data, key)
            for side in ("before", "after"):
                pin = case[side]
                run = key + "/patched-" + side + "-execute"
                need(z.read(run + ".err") == b"TRAIT\n" and
                     z.read(run + ".out") == (case["expect"] + "\n").encode(), run)
                label = pin + "/" + report["validated"]
                obs = report["results"][label]
                need(obs["agrees"] and obs["target"] ==
                     report["results"][case["before"] + "/original"]["target"], label)
                need(z.read(prefix + "logs/" + label + ".rs") == n.read(key + "/prepared.rs"), key)
                need(n.read(key + "/prepared-" + side + "-run.err") == b"TRAIT\n", key)
            need(z.read(key + "/tampered-after-execute.err") == b"OTHER\n", key)
            for kind, attempt in native[key].items():
                if kind == "prepared":
                    need(all(o["marker"] and o["agrees"] for o in attempt["outcomes"].values()), key)
                else:
                    after = attempt["outcomes"]["after"]
                    need(after["agrees"] and not after["marker"] and
                         not n.read(key + "/" + kind + "-after-run.err"), key)
                    need(attempt["outcomes"]["before"]["compiled"] == (key == "fs2"), key)
        need({(k, t) for k, v in native.items() for t in v if t != "prepared"} ==
             {("integer", "after-MachineApplicable"), ("ceil", "after-MachineApplicable"),
              ("fs2", "after-MaybeIncorrect")}, "suggestion set")
        positives = [r for r in results if r["patch"]]
        for field in ("native_s", "review_s", "validation_s"):
            print(field, median(r[field] for r in positives))
        print("combined", median(r["review_s"] + r["validation_s"] for r in positives))
        print("prepared", median(v["prepared"]["seconds"] for v in native.values()))


def suite(z, label, passed, errors=None):
    records = {r["label"]: r for r in json.loads(z.read("commands.json"))}
    need(records[label]["rc"] == (0 if passed else 101), label)
    if passed:
        need(f"test result: ok. {passed} passed; 0 failed" in z.read(label + ".out").decode(), label)
    for code, count in (errors or {}).items():
        need(z.read(label + ".err").count(f"error[{code}]".encode()) == count, label)


def downstream():
    cases = json.loads((HERE / "history.json").read_text())
    for slot, case in enumerate(cases):
        with archive(f"real-{slot}") as z:
            need(z.read("head.out").decode().strip() == case["rev"], case["id"])
            count = [18, 0, 93, 11][slot]
            for phase in ("original", "patched"):
                for side in ("before", "after"):
                    label = phase + "-" + side
                    if slot == 1:
                        suite(z, label, 0, {"E0554": 1, "E0599": 0 if side == "before" else
                                           (3 if phase == "original" else 1)})
                    elif slot in (2, 3) and label == "original-after":
                        suite(z, label, 0, {"E0308": 15 if slot == 2 else 4})
                    else:
                        suite(z, label, count)
                    if slot == 0:
                        expected = "File" if label == "original-after" else "<File as fs2::FileExt>"
                        need(("= " + expected + "::try_lock_shared(") in
                             z.read(label + ".calls").decode(), label)
    with archive("recovery") as z, archive("real-1") as prior:
        need(z.read("two.patch") == prior.read("repair.patch"), "partial patch")
        for phase in ("original", "two", "third"):
            suite(z, phase + "-before", 10)
            suite(z, phase + "-after", 10 if phase == "third" else 0,
                  {"E0599": {"original": 3, "two": 1, "third": 0}[phase]})


def binding():
    with archive("binding") as z, archive("real-0") as prior:
        need(z.read("head.out") == prior.read("head.out") and
             z.read("Cargo.lock") == prior.read("Cargo.lock"), "replay identity")
        for phase in ("original", "qualified"):
            for side in ("before", "after"):
                label = phase + "-" + side
                lines = [s for s in z.read(label + ".mir").splitlines() if b"::try_lock_shared(" in s]
                expected = b"File" if label == "original-after" else b"<File as fs2::FileExt>"
                need(len(lines) == 1 and b"= " + expected + b"::try_lock_shared(" in lines[0], label)
        need(z.read("candidate.patch") == prior.read("repair.patch").replace(
            b"+            FileExt::", b"+            fs2::FileExt::"), "patch extent")
        for side in ("before", "after"):
            suite(z, "test-" + side, 18)


if __name__ == "__main__":
    probes()
    downstream()
    binding()
