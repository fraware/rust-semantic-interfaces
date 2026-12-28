"""Infer finite receiver partitions from unexpanded Rust and reuse archived covers."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import zipfile

from generate import functions, inventory, walk
from runner import Trial, OUT

ROOT = Path(__file__).resolve().parents[2]
NAME = "kani_harness_to_duration_since_j1900"
REV = "f4f9e4a7ae0e4930fc345142be90dff0001c46af"


def calls(root):
    for n in walk(root):
        if n.type=="call_expression":
            yield n, n.child_by_field_name("function").text.decode()


def infer(data, files, name):
    """Follow a simple local receiver through at most one self forwarding call."""
    harness, = functions(data)[name]
    targets = {a.split("::")[-1]:b for a,b in inventory(data)[name]["stubs"]}
    index = {}
    for path in files:
        for key,nodes in functions(path.read_bytes()).items():
            index.setdefault(key,[]).extend(nodes)
    choices = []
    for call,expr in calls(harness):
        m = re.fullmatch(r"(\w+)\.(\w+)",expr)
        if not m or len(index.get(m[2],[]))!=1:
            continue
        entry, = index[m[2]]
        methods = [(m[2],entry)]
        for _,forward in calls(entry):
            fm = re.fullmatch(r"self\.(\w+)",forward)
            if fm and len(index.get(fm[1],[]))==1:
                methods.append((fm[1],index[fm[1]][0]))
        for method,node in methods:
            for match in walk(node):
                if match.type!="match_expression":
                    continue
                selector = match.child_by_field_name("value").text.decode()
                if not re.fullmatch(r"self\.\w+",selector):
                    continue
                mapping = {}
                for arm in match.child_by_field_name("body").named_children:
                    if arm.type!="match_arm":
                        continue
                    pattern = arm.child_by_field_name("pattern").text.decode()
                    if not re.fullmatch(r"\w+::\w+",pattern) or pattern in mapping:
                        mapping = {}
                        break
                    leaves = {re.split(r"::|\.",c)[-1] for _,c in calls(arm)}
                    mapping[pattern] = sorted(targets[k] for k in targets.keys() & leaves)
                if mapping and any(mapping.values()):
                    stmt = call
                    while stmt.parent.type!="block":
                        stmt = stmt.parent
                    choices.append((stmt.start_byte,dict(receiver=m[1],entry=m[2],method=method,
                                  field=selector[5:],arms=mapping)))
    choice, = choices
    return choice


def reuse(t, era, plan):
    # This adapter only understands the precise P26 probe template.
    data = ROOT/"evidence/p26"
    record = json.loads((data/"manifest.json").read_text())["domain-"+era]
    path = data/("domain-"+era+".zip")
    if hashlib.sha256(path.read_bytes()).hexdigest()!=record["sha256"]:
        raise ValueError("archive drift")
    with zipfile.ZipFile(path) as z:
        read = lambda k:z.read(k).decode()
        event, = [e for e in json.loads(read("commands.json")) if e["label"]=="domain"]
        log = read("domain.out")
        if (event["rc"] or read(era+"-head.out").strip()!=t.log_rev
            or z.read("Cargo.lock")!=t.lock or z.read("compiler.txt")!=(OUT/"compiler.txt").read_bytes()
            or event["argv"]!=ARGS or "VERIFICATION:- SUCCESSFUL" not in log
            or "Kani Rust Verifier 0.68.0" not in log or log.count("Checking harness ")!=1
            or NAME+"..." not in log):
            return {}
        prior = {}
        for variant in plan["arms"]:
            label = variant.split("::")[-1]
            expr = plan["receiver"]+"."+plan["field"]+" == "+variant
            probe = f'kani::cover!({expr}, "domain {label}");'
            states = re.findall(r'\.cover\.\d+\n\s*- Status: (\w+)\n\s*- Description: "domain '+re.escape(label)+'"',log)
            if read("patch.out").count(probe)==1 and states in (["SATISFIED"],["UNSATISFIABLE"]):
                prior[variant] = states[0]
        return prior


ARGS = ["prlimit","--as=9500000000","--","cargo","kani","--lib","-Z","function-contracts",
        "-Z","loop-contracts","-Z","stubbing","--harness",NAME,"--keep-temps"]


def run(t, era, *, reverse=False):
    t.log_rev = t.parent if era=="old" else t.fix
    t.checkout(era,t.log_rev)
    folder = t.base/"src/epoch"
    path = folder/"kani_verif.rs"
    data = path.read_bytes()
    start,plan = infer(data, [folder/"mod.rs",folder/"initializers.rs"], NAME)
    plan["prior"] = reuse(t,era,plan)
    plan["pending"] = sorted(plan["arms"].keys()-plan["prior"].keys())
    (OUT/"plan.json").write_text(json.dumps(plan,indent=2))
    trials = [("delta",plan["pending"]),("full",sorted(plan["arms"]))]
    for mode,variants in (reversed(trials) if reverse else trials):
        if not variants:
            continue
        lines = [f'kani::cover!({plan["receiver"]}.{plan["field"]} == {v}, "P27 {v}");' for v in variants]
        path.write_bytes(data[:start]+"\n".join(lines).encode()+b"\n"+data[start:])
        t.call(mode+"-patch","git","diff","--",path)
        t.call(mode,*ARGS,timeout=185)
        t.snapshot(mode)
        path.write_bytes(data)


def main(reverse=False):
    with tempfile.TemporaryDirectory() as tmp:
        run(Trial(Path(tmp),"nyx-space/hifitime",REV),sys.argv[1],reverse=reverse)


if __name__=="__main__":
    main()
