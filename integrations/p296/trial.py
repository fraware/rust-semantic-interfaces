"""Run a strict historical pair or a declared intervention on an intact file."""
from pathlib import Path
import re
import sys
import tempfile
import time
from bind import bind, git, inventory, standalone, walk
from history import call
from run import execute, context


def native_choices(raw, facts):
    """Optimistic informed baseline. Name matching overapproximates direct calls.
    Keep unresolved harnesses. Never use as a proof of independence.
    """
    items, proofs = inventory(raw)
    edges = {}
    for key, node in items.items():
        name = key.split("::")[-1]
        edges.setdefault(name,set()).update(re.findall(
            r"\b(\w+)\s*\(",node.child_by_field_name("body").text.decode()))
    changed = {s["function"].split("::")[-1] for s in facts["sites"]}
    result = []
    for key in proofs:
        seen = set()
        todo = [key.split("::")[-1]]
        while todo:
            name = todo.pop()
            if name not in seen:
                seen.add(name)
                todo.extend(edges.get(name,()))
        if changed & seen:
            result.append(key)
    return result


def controlled(root, revision, path, harness, *, source=None):
    """Select first named production callee with an if branch in source order.
    Put a failing assertion in the first such then block. Never edit a harness.
    """
    old = git(root,"show",revision+":"+path) if source is None else source
    items, proofs = inventory(old)
    names = re.findall(r"\b(\w+)\s*\(",proofs[harness].child_by_field_name("body").text.decode())
    for name in names:
        choices = [node for key,node in items.items()
                   if key not in proofs and key.split("::")[-1]==name]
        if len(choices)!=1:
            continue
        for node in walk(choices[0]):
            if node.type=="if_expression":
                p = node.child_by_field_name("consequence").start_byte+1
                new = old[:p]+b' assert!(false, "CONTROL_INTERVENTION"); '+old[p:]
                facts, probe = bind({path:old},{path:new})
                facts.update(revision=revision,intervention=True)
                return facts, dict(old=old,new=new,probe=probe[path])
    raise ValueError("no direct conditional")


def main(root, args):
    repo, rev, path, *harnesses = args
    if not re.fullmatch("[a-f0-9]{40}",rev):
        raise ValueError("expected revision")
    config = context(root)
    src = root/"repo"
    src.mkdir()
    call(src,"init","git","init","-q")
    call(src,"fetch","git","fetch","--depth=2","--no-tags","https://github.com/"+repo+".git",rev,limit=240)
    start = time.monotonic()
    if path=="history":
        facts,data = standalone(src,rev)
    else:
        facts,data = controlled(src,rev,path,harnesses[0])
    facts["binding_seconds"] = time.monotonic()-start
    start = time.monotonic()
    facts["native"] = native_choices(data["old"],facts)
    facts["selection_seconds"] = time.monotonic()-start
    facts["repository"] = repo
    execute(root,facts,data,config,harnesses or list(facts["harnesses"]),limit=240)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp),sys.argv[1:])
