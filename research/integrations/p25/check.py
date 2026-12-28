"""Require named native Kani cover properties in one regular-format harness log."""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from integrations.kani.probe import ANSI, extract_verdict


def assess(log, rc, harness, expected):
    """Distinguish a missing observation from a reported but unsatisfied cover."""
    if not expected or any(not name.strip() for name in expected) or len(set(expected))!=len(expected):
        raise ValueError("require unique nonempty labels")
    outcome,_ = extract_verdict(log,rc,harness)
    if outcome!="SUCCESSFUL":
        return {"proof":outcome,"accept":False,"covers":{}}
    clean = ANSI.sub("",log)
    if clean.count("Complete - 1 successfully verified harnesses, 0 failures, 1 total.")!=1:
        raise ValueError("incomplete or multiple harness summaries")
    observed = {}
    for block in re.split(r"(?m)^\s*Check\s+\d+:\s*",clean)[1:]:
        if not re.search(r"\.cover\.\d+$",block.splitlines()[0].strip()):
            continue
        labels = re.findall(r'(?m)^\s*- Description: "(.*)"\s*$',block)
        statuses = re.findall(r"(?m)^\s*- Status: (\w+)\s*$",block)
        if len(labels)!=1 or len(statuses)!=1 or labels[0] in observed:
            raise ValueError("ambiguous or malformed cover")
        observed[labels[0]] = statuses[0]
    values = {label:observed.get(label,"MISSING") for label in expected}
    return dict(proof=outcome,accept=all(v=="SATISFIED" for v in values.values()),covers=values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("harness")
    parser.add_argument("stdout",type=Path)
    parser.add_argument("stderr",type=Path)
    parser.add_argument("--exit-code",type=int,required=True)
    parser.add_argument("--require",action="append",required=True)
    args = parser.parse_args()
    try:
        log = args.stdout.read_text()+"\n"+args.stderr.read_text()
        result = assess(log,args.exit_code,args.harness,args.require)
    except (OSError,ValueError) as exc:
        print(json.dumps(dict(accept=False,error=str(exc))))
        return 2
    print(json.dumps(result,indent=2))
    return 0 if result["accept"] else 1


if __name__=="__main__":
    raise SystemExit(main())
