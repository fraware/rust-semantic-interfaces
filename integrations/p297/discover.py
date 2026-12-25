"""Static scope inventory and input generation for fallible integer APIs.

All name edges are candidates. A missing edge is not a reachability proof.
"""
from collections import defaultdict, deque
import hashlib
import re
from generate import PARSER, attributes, walk

INTEGER = re.compile(r"[iu](?:8|16|32|64|128|size)$")
CALL = re.compile(r"\b(\w+)\s*\(")
RISK = re.compile(r"(?:saturating_|checked_|wrapping_|overflowing_|[+*/%-]|\s<<|\s>>)")
LIMIT = 64


def sha(data):
    return hashlib.sha256(data).hexdigest()


def string(node):
    return node.text.decode()


def bounds(ty):
    bits = 64 if ty.endswith("size") else int(ty[1:])
    hi = 1 << (bits-int(ty.startswith("i")))
    return (-hi if ty.startswith("i") else 0, hi-1)


def syntax(root):
    for path in sorted((root/"src").rglob("*.rs")):
        data = path.read_bytes()
        yield path.relative_to(root).as_posix(), data, PARSER.parse(data).root_node


def public(node):
    return any(c.type=="visibility_modifier" and c.text==b"pub" for c in node.named_children)


def signature(fn):
    """Only non-generic free functions and inherent associated constructors."""
    if not public(fn) or fn.child_by_field_name("type_parameters"):
        return
    ret = fn.child_by_field_name("return_type")
    if ret is None or not re.match(r"(?:Result|Option)\s*<",string(ret)):
        return
    if re.search(rb"\b(?:unsafe|async|extern)\b",fn.text.split(b"{")[0]):
        return
    args = []
    for arg in fn.child_by_field_name("parameters").named_children:
        if arg.type!="parameter":
            return
        ty = string(arg.child_by_field_name("type"))
        if not INTEGER.fullmatch(ty):
            return
        args.append(ty)
    if not 1<=len(args)<=8:
        return
    owner = ""
    parent = fn.parent
    if parent.type=="declaration_list" and parent.parent.type=="impl_item":
        impl = parent.parent
        name = string(impl.child_by_field_name("type"))
        if impl.child_by_field_name("trait") or not re.fullmatch(r"\w+",name):
            return
        owner = name+"::"
        parent = impl.parent
    if parent.type!="source_file":
        return
    return owner+string(fn.child_by_field_name("name")),args


def fields(body):
    """Track lexical propagation from checked/saturating values to later operations."""
    seen, lines = set(), []
    for node in walk(body):
        if node.type not in ("let_declaration","binary_expression","assignment_expression",
                             "compound_assignment_expr","call_expression"):
            continue
        identifiers = {string(c) for c in walk(node) if c.type=="identifier"}
        incoming = seen & identifiers
        if node.type=="let_declaration":
            if incoming or re.search(rb"\b(?:checked|saturating|wrapping|overflowing)_",node.text):
                seen.update(string(c) for c in walk(node.child_by_field_name("pattern"))
                            if c.type=="identifier")
        elif incoming and RISK.search(string(node)):
            lines.append([node.start_point.row+1,sorted(incoming)])
    return lines


def reach(start,edges):
    paths = {}
    queue = deque([[s] for s in sorted(start)])
    while queue:
        path = queue.popleft()
        key = path[-1]
        if key in paths:
            continue
        paths[key] = path
        queue.extend(path+[s] for s in sorted(edges.get(key,())))
    return paths


def seeds(assertions,name,types):
    """Reuse exact literal inputs. Never generalize the expected result to neighbors."""
    result = []
    pat = r"\b"+re.escape(name)+r"\s*\(([-+_0-9,\s]+)\)"
    for text in assertions:
        for raw in re.findall(pat,text):
            try:
                vals = [int(x.replace("_","")) for x in raw.strip().rstrip(",").split(",")]
            except ValueError:
                continue
            if len(vals)==len(types) and all(lo<=v<=hi for v,(lo,hi) in zip(vals,map(bounds,types))):
                if vals not in result:
                    result.append(vals)
    return result[:4]


def discover(root, previous):
    edges, info = defaultdict(set),defaultdict(list)
    candidates, proofs, assertions, skipped = [],{},[],[]
    prior = {}
    for path,_,tree in syntax(previous):
        for fn in walk(tree):
            if fn.type=="function_item":
                prior.setdefault((path,string(fn.child_by_field_name("name"))),set()).add(sha(fn.text))
    for path,data,tree in syntax(root):
        if tree.has_error:
            skipped.append(path)
            continue
        for n in walk(tree):
            if n.type=="macro_invocation" and n.text.startswith((b"assert!",b"assert_eq!",b"assert_ne!")):
                assertions.append(string(n))
            if n.type!="function_item":
                continue
            key = string(n.child_by_field_name("name"))
            attrs = list(attributes(n))
            body = n.child_by_field_name("body")
            calls = set(CALL.findall(string(body)))
            if any(a.startswith("#[kani::proof") for a in attrs):
                proofs[f"{path}:{key}:{n.start_point.row+1}"] = dict(
                    calls=sorted(calls),assumptions=re.findall(r"kani::assume\(([^;]+)\);",string(body)))
                continue
            if "#[test]" in attrs:
                continue
            edges[key].update(calls)
            changed = sha(n.text) not in prior.get((path,key),set())
            risk = [c.start_point.row+1 for c in walk(body)
                    if c.type in ("binary_expression","compound_assignment_expr","call_expression")
                    and RISK.search(string(c))]
            info[key].append(dict(file=path,line=n.start_point.row+1,changed=changed,
                                  arithmetic=sorted(set(risk)),propagation=fields(body)))
            sig = signature(n)
            if sig:
                candidates.append(dict(path=path,name=sig[0],types=sig[1],key=key,
                                       line=n.start_point.row+1,file_sha=sha(data)))
    covered = {h:reach(p["calls"],edges) for h,p in proofs.items()}
    ranked = []
    for c in candidates:
        paths = reach([c["key"]],edges)
        ops = [dict(chain=chain,**site) for k,chain in paths.items() if len(chain)<=4
               for site in info[k] if site["arithmetic"] or site["changed"]]
        matches = [h for h,r in covered.items() if c["key"] in r]
        literals = seeds(assertions,c["key"],c["types"])
        score = (10*any(o["changed"] for o in ops)+6*any(o["propagation"] for o in ops)
                 +3*bool(ops)+2*bool(literals)+int(not matches))
        c.update(score=score,proofs=matches,seeds=literals,operations=ops[:24])
        ranked.append(c)
    ranked.sort(key=lambda c:(-c["score"],c["path"],c["line"]))
    return dict(candidates=ranked,proofs=proofs,skipped=skipped,assertions=len(assertions))


def inputs(case,source,draws):
    limits = list(map(bounds,case["types"]))
    n = len(limits)
    bases = [[1]*n,[0]*n]+case["seeds"]
    def boundaries(kit):
        result = []
        def add(vals):
            if vals not in result and len(result)<LIMIT:
                result.append(vals)
        for vals in bases:
            add(vals)
        constants = []
        if kit:
            for site in case["operations"]:
                lines = source[site["file"]]
                for line in site["arithmetic"]:
                    constants.extend(int(x) for x in re.findall(r"\b\d{1,9}\b",lines[line-1]))
        for base in bases:
            for i,(lo,hi) in enumerate(limits):
                for v in (lo,hi,lo+1,hi-1):
                    add(base[:i]+[v]+base[i+1:])
        if kit:
            for k in dict.fromkeys(constants):
                for i,(lo,hi) in enumerate(limits):
                    for threshold in (k,hi//max(1,k),lo//max(1,k),lo+k,hi-k):
                        for v in (threshold,threshold+1,threshold-1):
                            if lo<=v<=hi:
                                add([1]*i+[v]+[1]*(n-i-1))
        for row in draws:
            add([lo+x%(hi-lo+1) for (lo,hi),x in zip(limits,row)])
        return result
    prop = []
    for draw in draws[:LIMIT]:
        row = []
        for i,(lo,hi) in enumerate(limits):
            mode = draw[i+8]%8
            row.append([lo,hi,0,1,lo+1,hi-1][mode] if mode<6 else lo+draw[i]%(hi-lo+1))
        prop.append(row)
    return dict(native=boundaries(False),property=prop,kit=boundaries(True))
