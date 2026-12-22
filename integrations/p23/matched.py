"""Matched machine arms. No task labels or hidden oracle outputs are consumed."""
from trial import Trial, OUT, HERE, ROOT
import json
import re
import sys
import time
from compatkit.identity import decision


def arm(trial, task, source, mode):
    folder = OUT/task/mode
    start = time.perf_counter()
    attempts = []
    outcome = "unresolved"
    for index in range(2):
        work = folder/str(index)
        work.mkdir(parents=True)
        (work/"case.rs").write_text(source)
        label = f"{task}-{mode}-{index}"
        if mode == "direct":
            values = trial.capture(work, "apply", label=label)
            if len(values) != 2:
                break
            a, b = [v for _,v in sorted(values.items())]
            finding = decision(a,b)
        elif mode == "metadata":
            # Use Rust's type checker directly. An E0308 in our guard is
            # evidence of a mismatch only if no other primary errors occur.
            guard = source + "\nfn verify(value: Candidate) -> Expected { value }\n"
            (work/"typed.rs").write_text(guard)
            p = trial.run(label,"rustc","--edition=2021","--crate-type=lib","--emit=metadata",
                          "--error-format=json","typed.rs",cwd=work,check=False)
            errors = [d for d in map(json.loads,p.stderr.splitlines())
                      if d.get("level")=="error" and d.get("spans")]
            finding = "unknown"
            if p.returncode == 0:
                finding = "match"
            elif p.returncode == 1 and len(errors) == 1 and (errors[0]["code"] or {}).get("code") == "E0308":
                if any(s["is_primary"] and s["byte_start"] >= len(source.encode()) for s in errors[0]["spans"]):
                    finding = "changed"
        else:
            trial.run(label, "rustc", "--edition=2021", "--cfg", "native_guard",
                      "case.rs", "-o","guard",cwd=work)
            output = trial.run(label+"-guard","./guard",cwd=work).stdout
            (work/"guard").unlink()
            finding = {b"true\n":"match", b"false\n":"changed"}.get(output, "unknown")
        attempts.append(finding)
        if finding == "match":
            outcome = "preserve" if index == 0 else "repair"
            break
        if index or finding != "changed":
            break
        source, count = re.subn(r"(?m)^type Candidate = [^\n]+;$", "type Candidate = Expected;", source)
        if count != 1:
            break
    return dict(outcome=outcome, attempts=attempts, seconds=time.perf_counter()-start)


def main():
    trial = Trial(OUT,sys.argv[1])
    trial.setup()
    plan = json.loads((ROOT/"tasks/order.json").read_text())
    answers = {}
    for task, order in plan.items():
        source = (ROOT/"tasks"/task/"case.rs").read_text()
        answers[task] = {m:arm(trial,task,source,m) for m in order}
        (OUT/"answers.json").write_text(json.dumps(answers,indent=2))
    (OUT/"observe").unlink()


if __name__ == "__main__":
    main()
