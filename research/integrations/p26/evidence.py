"""Conservative one-harness Kani 0.68 regular-output reader. No inference from silence."""
import re

COMPLETE = "Complete - 1 successfully verified harnesses, 0 failures, 1 total."


def extract(log, rc, harness):
    roots = re.findall(r"^Checking harness (.+?)\.\.\.$", log, re.M)
    if rc or len(roots) != 1 or roots[0].split("::")[-1] != harness:
        return {"status": "unresolved", "rc": rc}
    if log.count(COMPLETE) != 1 or re.findall(r"^VERIFICATION:- (.*)$", log, re.M) != ["SUCCESSFUL"]:
        return {"status": "unresolved", "rc": rc}
    checks = re.findall(r'^Check (\d+): (.+)\n\s*- Status: (\w+)\n\s*- Description: "(.*)"', log, re.M)
    if not checks or [int(row[0]) for row in checks] != list(range(1, len(checks)+1)):
        return {"status": "incomplete"}
    if log.count("\nCheck ") != len(checks) or not any(c[2]=="SUCCESS" for c in checks):
        return {"status": "incomplete"}
    covers = {}
    for _, key, state, label in checks:
        if state in ("SATISFIED", "UNSATISFIED", "UNREACHABLE") and (
                ".cover." in key or state != "UNREACHABLE" or label.startswith("P26 ")):
            covers.setdefault(label, []).append(state)
        elif state not in ("SUCCESS", "UNREACHABLE"):
            return {"status": "incomplete"}
    stubs = [s.replace(" ", "").split("->") for s in re.findall(r"^ +- Stub: (.*)$",log,re.M)]
    return dict(status="verified", harness=roots[0], checks=len(checks), covers=covers, stubs=stubs)


def decision(log, rc, harness, label):
    event = extract(log, rc, harness)
    if event["status"] != "verified":
        return "unresolved"
    states = event["covers"].get(label, [])
    if not states:
        return "require evidence"
    if len(states) != 1:
        return "unresolved"
    return "accept" if states == ["SATISFIED"] else "require evidence"


def native(log, rc, harness, label):
    """Same policy using only the ordinary Kani transcript and literal text checks."""
    if rc or log.count("Checking harness ") != 1 or not re.search(
            r"^Checking harness (?:.*::)?"+re.escape(harness)+r"\.\.\.$", log, re.M):
        return "unresolved"
    if log.count("VERIFICATION:-") != 1 or "VERIFICATION:- SUCCESSFUL" not in log or COMPLETE not in log:
        return "unresolved"
    if "- Status: SUCCESS\n" not in log:
        return "unresolved"
    statuses = re.findall(r'- Status: (\w+)\n\s*- Description: "'+re.escape(label)+r'"', log)
    if len(statuses)>1:
        return "unresolved"
    return "accept" if statuses == ["SATISFIED"] else "require evidence"
