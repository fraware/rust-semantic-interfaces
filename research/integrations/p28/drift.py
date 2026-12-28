"""Conservative source alerts and exact artifact identity for reviewed pure tests."""
import hashlib
import json
import re
from generate import functions, walk
from derive import digest


def footprint(source, name):
    """Syntactic estimate for linear byte readers. Never a proof of minimum length."""
    index = functions(source)
    entry, = index[name]
    if b"mut &[u8]" not in entry.text:
        raise ValueError("not a slice reader")
    terms = [int(x) for x in re.findall(rb"\*\w+\s*=\s*&\w+\[(\d+)\.\.\]",entry.text)]
    deps = {name:digest(entry.text)}
    for node in walk(entry):
        if node.type!="call_expression":
            continue
        fn = node.child_by_field_name("function").text.decode()
        if not re.fullmatch(r"read_[ui]\d+",fn):
            continue
        helper, = index[fn]
        widths = re.findall(rb"\.split_at\((\d+)\)|=\s*&\w+\[(\d+)\.\.\]",helper.text)
        pair, = widths
        terms.append(int(pair[0] or pair[1]))
        deps[fn] = digest(helper.text)
    if not terms:
        raise ValueError("unknown widths")
    return dict(widths=terms,fixed=sum(terms),syntax=deps)


def assess(harness, source, name):
    node, = functions(harness)[name]
    bounds = [int(n) for n in re.findall(rb"\[\s*u8\s*;\s*(\d+)\s*\]",node.text)]
    lengths = [int(n) for n in re.findall(rb"\[\s*0u8\s*;\s*(\d+)\s*\]",node.text)]
    length, = bounds+lengths
    calls = [n.child_by_field_name("function").text.decode() for n in walk(node) if n.type=="call_expression"]
    index = functions(source)
    candidates = [k for k in calls if len(index.get(k,[]))==1 and b"mut &[u8]" in index[k][0].text]
    reader, = candidates
    info = footprint(source,reader)
    info.update(reader=reader,length=length,slack=length-info["fixed"],
                domain="symbolic array" if bounds else "initialized array",
                proof=digest(node.text))
    return info


def key(binary, command, lock, compiler, program, context, *, pure=False):
    """Only for explicitly reviewed deterministic observations inside one environment."""
    if not pure or not all((binary,command,lock,compiler,program,context)):
        return None
    payload = [digest(x) for x in (binary,lock,compiler,program)]
    return digest(json.dumps([payload,command,context],sort_keys=True).encode())


def reusable(old,new,status):
    return bool(old and old==new and status=="sampled")
