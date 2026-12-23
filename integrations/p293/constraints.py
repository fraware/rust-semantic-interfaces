"""Conservative sampling hints for explicitly typed Rust draws. Keep every guard."""
import re

from domains import Plan, emit_structured
from generate import functions, walk
from obligation import _parse


def restrictions(node):
    """Record assumptions and branch predicates separately. Guards are not global facts."""
    facts = {"assumptions": [], "guards": [], "bytes": [], "local": [], "digit_loops": []}
    body = node.child_by_field_name("body")
    for item in walk(body):
        if item.type == "call_expression" and item.child_by_field_name("function").text == b"kani::assume":
            args = item.child_by_field_name("arguments")
            expr = args.text[1:-1].decode()
            if item.parent.type == "expression_statement" and item.parent.parent == body:
                facts["assumptions"].append(expr)
            else:
                facts["local"].append(expr)
        if item.type == "while_expression":
            # Restrict the hint to a whole-array loop with literal zero start,
            # unit stride, a single membership test and no early exit.
            stmt = item.parent if item.parent.type == "expression_statement" else item
            previous = stmt.prev_named_sibling
            if stmt.parent == body and previous and previous.type == "let_declaration":
                init = re.fullmatch(rb"let\s+mut\s+(\w+)\s*=\s*0;", previous.text)
                if init:
                    i = re.escape(init[1].decode())
                    loop = re.fullmatch(r"while"+i+r"<(\w+)\{kani::assume\((\w+)\["+i+
                                        r"\]\.is_ascii_digit\(\)\);"+i+r"\+=1;\}",
                                        re.sub(r"\s+", "", item.text.decode()))
                    if loop:
                        facts["digit_loops"].append([loop[2],loop[1]])
        if item.type in ("if_expression", "while_expression", "let_declaration"):
            field = "value" if item.type == "let_declaration" else "condition"
            expr = item.child_by_field_name(field)
            if expr is None or (field == "value" and expr.type != "binary_expression"):
                continue
            facts["guards"].append(expr.text.decode())
            for token in walk(expr):
                literal = re.fullmatch(rb"""b(?:'([ -~])'|"([ -~])")""", token.text)
                if literal:
                    byte = (literal[1] or literal[2])[0]
                    if byte not in facts["bytes"]:
                        facts["bytes"].append(byte)
    return facts


# Only simple local paths, field access and len() may be read by constructors.
PATH = r"[a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)?"
REL = re.compile(rf"({PATH}(?:\.len\(\))?|\d+)(<=|>=|==|<|>)({PATH}(?:\.len\(\))?|\d+)")


def relations(facts):
    result = []
    for expr in facts["assumptions"]:
        for atom in re.sub(r"\s+", "", expr).split("&&"):
            match = REL.fullmatch(atom)
            if match:
                result.append(match.groups())
    return result


def readable(name, ty, plan):
    """Only take extra length observations on syntactic arrays and Vec fields."""
    compact = re.sub(r"\s+", "", ty)
    def paths(path, kind):
        if kind == "usize":
            return {path}
        if kind.startswith(("[", "Vec<")):
            return {path+".len()"}
        return set()
    result = paths(name, compact)
    items = plan.types.get(compact, [])
    if len(items) == 1 and items[0].type == "struct_item":
        fields = items[0].child_by_field_name("body")
        for field in fields.named_children if fields else []:
            if field.type == "field_declaration":
                path = name+"."+field.child_by_field_name("name").text.decode()
                result.update(paths(path, field.child_by_field_name("type").text.decode()))
    return result


def refine(name, ty, original, facts, available, current):
    """Construct left-to-right. Impossible ranges fall back to the original input."""
    compact = re.sub(r"\s+", "", ty)
    arr = re.fullmatch(r"\[u8;(\w+)\]", compact)
    if arr:
        width = arr[1]
        digit = [name, width] in facts["digit_loops"]
        if digit:
            return ("::core::array::from_fn(|i| b'0' + "
                    "p29_pick(p29_seed, 1, i, 10) as u8)")
        if facts["bytes"]:
            pool = str(facts["bytes"][:16])
            return (f"if p29_seed % 4 == 0 {{ [{pool}[p29_seed as usize / 4 % {len(facts['bytes'][:16])}]; {width}] }}"
                    f" else {{ {original} }}")
        return original

    updates = {}
    for lhs, op, rhs in relations(facts):
        for target, cmp, other in [(lhs,op,rhs), (rhs,{"<":">",">":"<","<=":">=",">=":"<=","==":"=="}[op],lhs)]:
            if target not in current or target.endswith(".len()"):
                continue
            if target == name and compact == "usize":
                dest = "p293_value"
            elif re.fullmatch(re.escape(name)+r"\.\w+", target):
                dest = "p293_value"+target[len(name):]
            else:
                continue
            if other in current and other.endswith(".len()"):
                value = "p293_value"+other[len(name):]
            elif other.isdecimal():
                value = other+"usize"
            elif other in available:
                value = other
            else:
                continue
            low,high = updates.setdefault(dest, (["0usize"],["usize::MAX"]))
            if cmp in (">=", "=="):
                low.append(value)
            if cmp in ("<=", "=="):
                high.append(value)
            if cmp == "<":
                high.append(f"({value}).saturating_sub(1usize)")
            if cmp == ">":
                low.append(f"({value}).saturating_add(1usize)")
    if not updates:
        return original
    lines = ["{ let mut p293_value = "+original+";"]
    for dest,(low,high) in updates.items():
        lines.append("let lo = *["+ ",".join(low)+"].iter().max().unwrap();")
        lines.append("let hi = *["+ ",".join(high)+"].iter().min().unwrap();")
        lines.append("if lo <= hi { let span = hi - lo; "+dest+
                     " = lo + if span == usize::MAX { p29_seed as usize } else { p29_seed as usize % (span+1) }; }")
    return " ".join(lines)+" p293_value }"


def generate(raw, name, external=None):
    """Construct the P29.2 probe, replacing only generated direct draw initializers."""
    from domains import BOUNDED, TURBO
    from derive import DRAW, digest
    tree, _ = _parse(raw)
    node, = [n for n in walk(tree.root_node) if n.type == "function_item" and
             n.child_by_field_name("name").text.decode() == name]
    facts = restrictions(node)
    body = node.child_by_field_name("body")
    names = []
    for item in body.named_children:
        if item.type == "let_declaration" and any(p.fullmatch(item.text) for p in (DRAW,TURBO,BOUNDED)):
            ident = item.child_by_field_name("pattern").text.decode()
            if ident in names or not re.fullmatch(r"\w+", ident):
                raise ValueError("ambiguous draw name")
            names.append(ident)
    meta, test = emit_structured(raw, name)
    code = test.encode()
    run, = functions(code)["run"]
    draws = [n for n in walk(run) if n.type == "let_declaration" and
             n.child_by_field_name("pattern").text == b"p29_value"]
    plan = Plan(tree.root_node, body)
    available = set(plan.constants)
    edits = []
    for index,(var,ty,draw) in enumerate(zip(names,meta["inputs"],draws,strict=True)):
        rhs = draw.child_by_field_name("value")
        original = rhs.text.decode()
        current = readable(var, ty, plan)
        replacement = (external(name, index, ty) if external else
                       refine(var, ty, original, facts, available, current))
        available.update(current)
        if replacement != original:
            edits.append((rhs.start_byte,rhs.end_byte,replacement.encode()))
    for start,end,value in reversed(edits):
        code = code[:start]+value+code[end:]
    meta.update(facts=facts, edits=len(edits), generated=digest(code))
    return meta,code.decode()
