"""Emit an inspectable native Rust test. Does not build or edit the supplied crate."""
import argparse
import json
from pathlib import Path
import re

from generate import PARSER, attributes, walk
from derive import derive, digest


def _parse(data):
    """Repair only a parser error at a bare borrow of an identifier named raw."""
    tree = PARSER.parse(data)
    if not tree.root_node.has_error:
        return tree, 0
    errors = [n for n in walk(tree.root_node) if n.type=="ERROR" or n.is_missing]
    for node in sorted(errors,key=lambda n:n.start_byte,reverse=True):
        if node.text!=b"&raw" or data[node.end_byte:node.end_byte+1] not in (b")",b","):
            raise ValueError("unparsed Rust")
        data = data[:node.start_byte]+b"&(raw)"+data[node.end_byte:]
    tree = PARSER.parse(data)
    if tree.root_node.has_error:
        raise ValueError("unparsed Rust after borrow disambiguation")
    return tree,len(errors)


def _project(data, name):
    tree, repairs = _parse(data)
    node, = [n for n in walk(tree.root_node) if n.type=="function_item" and
             n.child_by_field_name("name").text.decode()==name]
    attrs = list(attributes(node))
    if "#[kani::proof]" not in attrs or any("stub" in a or "panic" in a for a in attrs):
        raise ValueError("ordinary unstubbed proof required")
    if node.child_by_field_name("parameters").text!=b"()" or node.child_by_field_name("return_type"):
        raise ValueError("expected parameterless unit harness")
    if re.search(rb"\b(?:p28_\w*|P28_\w*)\b|@(?:args|uses|count|exercise|sig|body)",node.text):
        raise ValueError("reserved generator name")
    edits = []
    assertions = []
    for n in walk(node):
        if n!=node and n.type in ("function_item","closure_expression","async_block"):
            raise ValueError("nested control flow requires manual review")
        if n.type=="call_expression" and n.child_by_field_name("function").text==b"kani::assert":
            fn = n.child_by_field_name("function")
            if n.parent.type!="expression_statement":
                raise ValueError("non-statement kani assertion")
            arguments = n.child_by_field_name("arguments")
            if len(arguments.named_children)!=2 or arguments.named_children[1].type!="string_literal":
                raise ValueError("expected assertion with literal message")
            # Preserve the predicate and avoid interpreting braces in a message.
            predicate,message = arguments.named_children
            replacement = b'assert!('+predicate.text+b', "{}", '+message.text+b')'
            edits.append((n.start_byte,n.end_byte,replacement))
            assertions.append(replacement)
        if n.type=="macro_invocation":
            macro = n.child_by_field_name("macro").text
            if macro in (b"assert",b"assert_eq",b"assert_ne"):
                if n.parent.type=="match_arm":
                    edits.append((n.start_byte,n.end_byte,b"{ "+n.text+b"; }"))
                elif n.parent.type!="expression_statement":
                    raise ValueError("unsupported assertion position")
                assertions.append(n.text)
            elif b"assert" in macro:
                raise ValueError("unsupported assertion macro")
    body = node.text
    for start,end,raw in sorted(edits,reverse=True):
        body = body[:start-node.start_byte]+raw+body[end-node.start_byte:]
    uses = [n.text.decode() for n in node.parent.named_children if n.type=="use_declaration"]
    projected = ("\n".join(uses+attrs)+"\n").encode()+body
    return projected,assertions,repairs


def alphabet(assertions):
    """Bound the Cartesian product. Literal values serve only as sampling hints."""
    seeds = [1,2,255]
    for raw in assertions:
        for node in walk(PARSER.parse(raw+b";").root_node):
            if node.type=="integer_literal":
                token = node.text.decode().replace("_","").removesuffix("u8")
                try:
                    value = int(token,0)
                except ValueError:
                    continue
                if 0<value<=255 and value not in seeds and len(seeds)<12:
                    seeds.append(value)
    return seeds


def emit(data, name, *, widen=False):
    projected,assertions,repairs = _project(data,name)
    meta,test = derive(projected,name)
    if [v.encode().removesuffix(b";") for v in meta["assertions"]]!=assertions:
        raise ValueError("assertion inventory mismatch")
    test = test.replace("mod p28_auto {","mod p28_auto {\n    extern crate std;\n    use self::std::println;",1)
    seeds = []
    if meta["inputs"][0].startswith("["):
        n = int(meta["inputs"][0].split(";")[1][:-1])
        if not widen:
            test = test.replace("<const P28_N:usize>","").replace("P28_N",str(n))
            test,count = re.subn(r"(?s)if extended \{ visit!.*?\} else \{ visit!\(\d+\); \}",f"visit!({n});",test)
            if count!=1:
                raise ValueError("width selection failed")
        seeds = alphabet(assertions)
        # Keep the original three-byte schedule. Add literal-guided pairs separately.
        extra = """
                for i in 0..$n {
                    for j in i+1..$n {
                        for a in SEEDS {
                            for b in SEEDS {
                                let mut x = [0u8;$n];
                                x[i] = a;
                                x[j] = b;
                                probe!(x);
                            }
                        }
                    }
                }
"""
        if len(seeds)>3:
            marker = "probe!([255u8;$n]);"
            if test.count(marker)!=1:
                raise ValueError("ambiguous sampler")
            test = test.replace(marker,marker+extra.replace("SEEDS",str(seeds)))
    if any(test.count(a.decode())<assertions.count(a) for a in assertions):
        raise ValueError("assertion text changed")
    meta.update(source_sha256=digest(data),borrow_repairs=repairs,byte_seeds=seeds,
                widening_enabled=widen and bool(seeds),generated=digest(test.encode()))
    return meta,test


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("harness")
    parser.add_argument("output",type=Path,help="New output directory")
    parser.add_argument("--widen",action="store_true",help="Allow an explicitly separate length challenge")
    args = parser.parse_args()
    try:
        meta,test = emit(args.source.read_bytes(),args.harness,widen=args.widen)
        args.output.mkdir(parents=True,exist_ok=False)
        (args.output/"challenge.rs").write_text(test,encoding="utf-8")
        (args.output/"obligation.json").write_text(json.dumps(meta,indent=2)+"\n")
    except (OSError,ValueError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
