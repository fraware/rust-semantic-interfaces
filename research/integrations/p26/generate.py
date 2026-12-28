"""Source discovery for simple, unexpanded Rust harnesses. Validate by running Kani."""
import re
from tree_sitter import Language, Parser
import tree_sitter_rust

PARSER = Parser(Language(tree_sitter_rust.language()))


def walk(node):
    yield node
    for child in node.named_children:
        yield from walk(child)


def functions(data):
    tree = PARSER.parse(data)
    if tree.root_node.has_error:
        raise ValueError("unparsed Rust")
    index = {}
    for node in walk(tree.root_node):
        if node.type == "function_item":
            name = node.child_by_field_name("name").text.decode()
            index.setdefault(name,[]).append(node)
    return index


def attributes(node):
    prev = node.prev_named_sibling
    while prev and prev.type in ("attribute_item","line_comment","block_comment"):
        if prev.type=="attribute_item":
            yield prev.text.decode()
        prev = prev.prev_named_sibling


def inventory(data):
    funcs = functions(data)
    result = {}
    for name,nodes in funcs.items():
        for node in nodes:
            attrs = list(attributes(node))
            if not any(re.match(r"#\[kani::proof\b|#\[kani::proof_for_contract\b",a) for a in attrs):
                continue
            if len(nodes)!=1:
                raise ValueError("ambiguous harness")
            stubs = []
            for a in attrs:
                m = re.fullmatch(r"#\[kani::stub\((.*),\s*([\w:]+)\s*,?\s*\)\]",a,re.S)
                if m:
                    target,model = m.groups()
                    stubs.append([target.strip(),model])
            assumptions = {}
            for fn in [name]+[m.split("::")[-1] for _,m in stubs]:
                for item in funcs.get(fn,[]):
                    if item.parent == node.parent and len(funcs[fn])==1:
                        assumptions[fn] = [c.text.decode() for c in walk(item)
                            if c.type=="call_expression" and c.child_by_field_name("function").text==b"kani::assume"]
            result[name] = dict(attributes=attrs,stubs=stubs,assumptions=assumptions)
    return result


def observe(data, harness, value=None):
    """Cover model entries and restrict one finite input if requested."""
    funcs = functions(data)
    spec = inventory(data)[harness]
    edits = {}
    for _,path in spec["stubs"]:
        name = path.split("::")[-1]
        root, = funcs[harness]
        for node in funcs[name]:
            i = node.child_by_field_name("body").start_byte+1
            suffix = "" if len(funcs[name])==1 else f" at {node.start_byte}"
            edits[i] = f'\n kani::cover!(true, "P26 {name}{suffix}");\n'.encode()
    if not edits:
        raise ValueError("no local model")
    end = root.child_by_field_name("body").end_byte - 1
    edits[end] = b'\n kani::cover!(true, "P26 complete");\n'
    if value is not None:
        # Only one eligible small scalar domain in the source is supported.
        candidates = []
        for node in walk(PARSER.parse(data).root_node):
            if node.type!="block":
                continue
            for first,second in zip(node.named_children,node.named_children[1:]):
                m = re.fullmatch(rb"let (\w+): usize = kani::any\(\);", first.text)
                if m and second.text==b"kani::assume("+m[1]+b" < 2);":
                    candidates.append((second.end_byte,m[1].decode()))
        (i,var), = candidates
        if value not in (0,1):
            raise ValueError("out of domain")
        edits[i] = f'\n kani::assume({var} == {value}); kani::cover!(true, "P26 feasible");\n'.encode()
    for pos,body in sorted(edits.items(),reverse=True):
        data = data[:pos]+body+data[pos:]
    return data


def comparison(harnesses, harness, library, entry):
    """Duplicate a pure parser with its local helper calls redirected to deterministic models."""
    funcs = functions(harnesses)
    entry_node, = functions(library)[entry]
    calls = [n for n in walk(entry_node) if n.type=="call_expression"]
    edits = []
    copies = []
    for target,model in inventory(harnesses)[harness]["stubs"]:
        node, = funcs[model]
        if b"kani::" in node.text:
            continue
        helper = target.split("::")[-1].encode()
        matches = [c.child_by_field_name("function") for c in calls
                   if c.child_by_field_name("function").text==helper]
        if len(matches)!=1:
            raise ValueError("not a unique direct helper")
        edits.append((matches[0],model.encode()))
        copies.append(node.text)
    if not edits:
        raise ValueError("no deterministic replacements")
    edits.append((entry_node.child_by_field_name("name"),b"p26_modeled"))
    body = entry_node.text
    for node,replacement in sorted(edits,key=lambda p:p[0].start_byte,reverse=True):
        body = body[:node.start_byte-entry_node.start_byte]+replacement+body[node.end_byte-entry_node.start_byte:]
    literal, = re.findall(rb'Url::parse\(("[^"]*")\)',harnesses)
    return b"\n#[cfg(test)] mod p26 { use super::*;\n"+b"\n".join(copies)+b"""
impl Url {
"""+body+b"""
}
#[test]
fn agreement() {
    let literal = """+literal+b""";
    let a = Url::parse(literal).unwrap();
    let b = Url::p26_modeled(literal).unwrap();
    assert_eq!(a,b);
    println!("P26 literal matches");
    for extra in ["http://B", "http://b/../c", "http://b?q", "http://b#fragment"] {
        let real = Url::parse(extra);
        let modeled = Url::p26_modeled(extra);
        println!("P26 {:?} {:?} {:?}",extra,real,modeled);
    }
}
}
"""
