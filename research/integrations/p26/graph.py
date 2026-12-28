"""Build bounded proof dependencies from Kani metadata, logs and model-entry probes."""
import re
from evidence import extract


def graph(log, rc, harness, metadata, spec):
    # The frozen paired reader abstains on multiline text. Fold continuations
    # only for this separate development analysis, never to rescore that trial.
    blocks = re.split(r"(?m)(?=^Check \d+: )", log)
    records = []
    for block in blocks[1:]:
        desc = re.search(r'(?ms)^\s*- Description: "(.*?)"$',block)
        if not desc:
            raise ValueError("unparsed description")
        records.append(block[:desc.start(1)] + desc[1].replace("\n"," ") + block[desc.end(1):])
    normalized = (blocks[0]+"".join(records)).replace("- Status: UNSATISFIABLE\n","- Status: UNSATISFIED\n")
    event = extract(normalized, rc, harness)
    if event["status"]!="verified":
        return event
    totals = re.findall(r"^ \*\* 0 of (\d+) failed",log,re.M)
    covers = re.findall(r"^ \*\* (\d+) of (\d+) cover properties satisfied",log,re.M)
    states = [status for group in event["covers"].values() for status in group]
    expected = [(str(states.count("SATISFIED")),str(len(states)))] if states else []
    if covers!=expected or totals!=[str(len(records)-len(states))]:
        raise ValueError("summary disagrees with property ledger")
    row, = [h for doc in metadata for h in doc["proof_harnesses"] if h["pretty_name"]==event["harness"]]
    attrs = row["attributes"]
    pairs = sorted([[s["original"].replace(" ",""),s["replacement"].replace(" ","")] for s in attrs["stubs"]])
    if pairs!=sorted(event["stubs"]) or pairs!=sorted(spec["stubs"]):
        raise ValueError("declared and executed model sets differ")
    edges = []
    for target,model in pairs:
        short = model.split("::")[-1]
        labels = [k for k in event["covers"] if re.fullmatch(
            r"(?:P26 |local |module )"+re.escape(short)+r"(?: at \d+)?", k)]
        if len(labels)>1:
            raise ValueError("ambiguous probe")
        label = labels[0] if labels else "P26 "+short
        hits = event["covers"].get(label,[])
        key = location = None
        if hits:
            hit, = hits
            block, = [b for b in records if f'- Description: "{label}"' in b]
            key = block.splitlines()[0].split(": ",1)[1]
            location, = re.findall(r"- Location: (.+)",block)
            if ".cover." not in key:
                raise ValueError("non-cover evidence")
        edges.append(dict(target=target,replacement=model,probe=label if hits else None,property=key,location=location,
                          reach=hit if hits else "unobserved",
                          assumptions=spec.get("assumptions",{}).get(model)))
    event.update(edges=edges,kind=attrs["kind"],verified_stubs=attrs["verified_stubs"],
                 source=row["original_file"],unwind=attrs["unwind_value"])
    return event


def partition(whole, zero, one, model):
    """Report partial reach only with two feasible inputs and an explicit negative."""
    states = []
    for i,run in enumerate((whole,zero,one)):
        if run.get("status")!="verified" or run["harness"]!=whole["harness"]:
            return "unknown"
        if i and run["covers"].get("P26 feasible")!=["SATISFIED"]:
            return "unknown"
        states.append(run["covers"].get("P26 "+model,[]))
    if states[0]!=["SATISFIED"]:
        return "unknown"
    if states[1:]==[["SATISFIED"],["SATISFIED"]]:
        return "witness in each"
    if states[1:] in ([["SATISFIED"],["UNREACHABLE"]],[["UNREACHABLE"],["SATISFIED"]]):
        return "partial"
    return "unknown"
