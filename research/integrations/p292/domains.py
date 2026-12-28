"""Bounded native constructors for directly typed draws in ordinary Rust proofs.

Values are reviewable challenges, not an implementation of Kani Arbitrary.
Never construct raw representations or bypass Rust's type checker.
"""
import re

from derive import DRAW, derive, digest, samples
from generate import attributes, functions, walk
from obligation import _parse, _project

TRIALS = 512
MAX_LEN = 8
BOUNDED = re.compile(rb"let\s+(?:mut\s+)?\w+\s*=\s*kani::vec::any_vec::<(.+),\s*(\d+)>\(\)\s*;", re.S)
TURBO = re.compile(rb"let\s+(?:mut\s+)?\w+\s*=\s*kani::any::<(.+)>\(\)\s*;", re.S)


class Plan:
    def __init__(self, source, body):
        self.types = {}
        self.constants = {}
        self.axes = 0
        self.cost = 0
        self.kind = set()
        for item in source.named_children:
            if item.type in ("enum_item", "struct_item"):
                name = item.child_by_field_name("name").text.decode()
                self.types.setdefault(name, []).append(item)
        for item in body.named_children:
            if item.type == "const_item":
                m = re.fullmatch(rb"const\s+(\w+)\s*:\s*usize\s*=\s*(\d+)\s*;", item.text)
                if m and not any(a.startswith("#[") for a in attributes(item)):
                    self.constants[m[1].decode()] = int(m[2])

    def pick(self, n, offset):
        self.axes += 1
        return f"p29_pick(p29_seed, {self.axes}, {offset}, {n})"

    def value(self, ty, depth=0, offset="0usize", weight=1, bound=MAX_LEN):
        self.cost += weight
        if depth > 6 or self.cost > 2048:
            raise ValueError("recursive or oversized domain")
        ty = re.sub(r"\s+", "", ty)
        def child(t):
            return self.value(t, depth+1, offset, weight)

        if ty in ("f32", "f64"):
            self.kind.add("float")
            vals = ["0.0", "-0.0", "1.0", "-1.0", "0.5", "2.0"] + [
                ty+"::"+c for c in ("MIN", "MAX", "MIN_POSITIVE", "NAN", "INFINITY", "NEG_INFINITY")
            ] + [ty+"::from_bits(1)"]
        elif ty == "bool":
            vals = samples(ty)
        elif re.fullmatch(r"[iu](8|16|32|64|128|size)", ty):
            vals = list(dict.fromkeys(samples(ty)+["4","5","6","9","10","11","12","13","14","17","43","65"]))
        else:
            vals = None
        if vals:
            return "["+",".join(vals)+"]["+self.pick(len(vals), offset)+"]"

        opt = re.fullmatch(r"Option<(.+)>", ty)
        if opt:
            self.kind.add("option")
            flag = self.pick(2, offset)
            return ("if "+flag+" == 0 { ::core::option::Option::None } else { "
                    "::core::option::Option::Some("+child(opt[1])+") }")

        arr = re.fullmatch(r"\[(.+);(\w+)\]", ty)
        vec = re.fullmatch(r"Vec<(.+)>", ty)
        if arr or vec:
            if arr:
                self.kind.add("array")
                n = int(arr[2]) if arr[2].isdecimal() else self.constants.get(arr[2])
                if n is None or n > 512:
                    raise ValueError("unresolved or oversized array")
                elem = arr[1]
            else:
                self.kind.add("vector")
                n, elem = bound, vec[1]
            index = f"p29_i{depth}"
            inner = self.value(elem, depth+1, f"({offset} * {n} + {index})", weight*max(n,1))
            if arr:
                return f"::core::array::from_fn::<_, {n}, _>(|{index}| {inner})"
            length = self.pick(bound+1, offset)
            return f"(0usize..{length}).map(|{index}| {inner}).collect::<::std::vec::Vec<_>>()"

        defs = self.types.get(ty, [])
        if len(defs) != 1:
            raise ValueError("unsupported or ambiguous type "+ty)
        item = defs[0]
        if (item.child_by_field_name("type_parameters") or
                any(a.startswith(("#[cfg", "#[non_exhaustive")) and
                    re.sub(r"\s+", "", a) != "#[cfg_attr(kani,derive(kani::Arbitrary))]"
                    for a in attributes(item))):
            raise ValueError("conditional or generic type")

        def construct(prefix, fields):
            if fields is None:
                return prefix
            if fields.type not in ("field_declaration_list", "ordered_field_declaration_list"):
                raise ValueError("unsupported field form")
            named = fields.type == "field_declaration_list"
            parts = []
            for field in fields.named_children:
                if field.type in ("line_comment", "block_comment", "visibility_modifier"):
                    continue
                if field.type == "attribute_item":
                    raise ValueError("attributed field")
                if named:
                    key = field.child_by_field_name("name").text.decode()
                    parts.append(key+": "+child(field.child_by_field_name("type").text.decode()))
                else:
                    parts.append(child(field.text.decode()))
            return prefix+(" { " if named else "(")+", ".join(parts)+(" }" if named else ")")

        fields = item.child_by_field_name("body")
        if item.type == "struct_item":
            self.kind.add("struct")
            return construct(ty, fields)
        self.kind.add("enum")
        variants = [v for v in fields.named_children if v.type not in ("line_comment", "block_comment")]
        if not 1 <= len(variants) <= 32 or any(v.type != "enum_variant" for v in variants):
            raise ValueError("empty, oversized or attributed enum")
        selector = self.pick(len(variants), offset)
        arms = []
        for i,v in enumerate(variants):
            prefix = ty+"::"+v.child_by_field_name("name").text.decode()
            case = str(i) if i+1 < len(variants) else "_"
            arms.append(case+" => "+construct(prefix, v.child_by_field_name("body")))
        return "match "+selector+" { "+", ".join(arms)+" }"


# First sweep each marginal range. Later seeds mix the axis and element indices.
# Explicit wrapping arithmetic keeps the schedule identical in debug and release.
PICK = """
    fn p29_pick(seed: u16, axis: u64, index: usize, n: usize) -> usize {
        if seed < 32 { return (seed as usize + index) % n; }
        let mut x = u64::from(seed) ^ (axis << 20) ^ ((index as u64) << 32);
        x = x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        x ^= x >> 29;
        x = x.wrapping_mul(1442695040888963407);
        ((x ^ (x >> 31)) % n as u64) as usize
    }
"""


def emit_structured(raw, name):
    """Reuse the checked P28 assertion projection and replace only typed initializers."""
    tree, _ = _parse(raw)
    projected, assertions, _ = _project(raw, name)
    node, = functions(projected)[name]
    body = node.child_by_field_name("body")
    if b"p29_" in projected or b"@exercise" in projected:
        raise ValueError("reserved name")
    plan = Plan(tree.root_node, body)
    edits, types, bounds = [], [], {}
    for item in walk(body):
        if item.type != "let_declaration":
            continue
        direct = DRAW.fullmatch(item.text)
        turbo = TURBO.fullmatch(item.text)
        bounded = BOUNDED.fullmatch(item.text)
        if not direct and not turbo and not bounded:
            continue
        if item.parent != body or len(types) >= 8 or any(a.startswith("#[") for a in attributes(item)):
            raise ValueError("conditional or excessive draws")
        bound = MAX_LEN
        if bounded:
            ty = b"Vec<"+bounded[1]+b">"
            bound = int(bounded[2])
            if bound > MAX_LEN:
                raise ValueError("explicit vector bound exceeds sampling limit")
            bounds[str(len(types))] = bound
        else:
            ty = direct[2] if direct else turbo[1]
        value = item.child_by_field_name("value")
        if not value or (direct and value.text != b"kani::any()"):
            raise ValueError("noncanonical initializer")
        types.append(ty.decode())
        # Preserve the type annotation even for turbofish draws.
        expr = "{ let p29_value: "+types[-1]+" = "+plan.value(types[-1], bound=bound)+"; p29_value }"
        edits.append((value.start_byte, value.end_byte, expr.encode()))
    if not plan.kind.intersection({"array", "vector", "struct", "enum", "option"}):
        raise ValueError("no structured draw")
    for start,end,expr in reversed(edits):
        projected = projected[:start]+expr+projected[end:]
    start = body.start_byte+1
    projected = projected[:start]+b"let p29_seed: u16 = kani::any();"+projected[start:]
    meta, test = derive(projected, name)
    if meta["inputs"] != ["u16"] or [a.encode().removesuffix(b";") for a in meta["assertions"]] != assertions:
        raise ValueError("projection changed assertion or draw inventory")
    marker = "for p28_arg0 in ["+",".join(samples("u16"))+"]"
    if test.count(marker) != 1 or test.count("mod p28_auto {") != 1:
        raise ValueError("unexpected template")
    test = test.replace(marker, f"for p28_arg0 in 0u16..{TRIALS}")
    test = test.replace("mod p28_auto {", "mod p28_auto {\n    extern crate std;\n    use self::std::println;"+PICK)
    meta.update(inputs=types, explicit_vec_bounds=bounds, shapes=sorted(plan.kind), trials=TRIALS, generated=digest(test.encode()))
    return meta, test
