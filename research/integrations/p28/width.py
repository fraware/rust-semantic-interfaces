"""Post-freeze diagnostic adapter. Never pool its results with the holdout."""
import json
from pathlib import Path
import re
import sys
import tempfile
from generate import PARSER,walk,attributes
from derive import derive,digest
from runner import Trial,OUT
from execute import inspect


def diagnostic(data,name):
    # Resolve Rust's contextual raw identifier in borrow position.
    # This optional projection is restricted to the registered control.
    original_tree = PARSER.parse(data)
    errors = [n for n in walk(original_tree.root_node) if n.type=="ERROR" or n.is_missing]
    (OUT/"errors.json").write_text(json.dumps([(n.start_point.row,n.text.decode()[:60]) for n in errors]))
    data = re.sub(rb"&raw(?=[,)])",b"&(raw)",data)
    tree = PARSER.parse(data)
    node, = [n for n in walk(tree.root_node) if n.type=="function_item" and
             n.child_by_field_name("name").text.decode()==name]
    if node.has_error or "#[kani::proof]" not in list(attributes(node)):
        raise ValueError("invalid target")
    uses = [n.text.decode() for n in node.parent.named_children if n.type=="use_declaration"]
    if any(n.has_error for n in node.parent.named_children if n.type=="use_declaration"):
        raise ValueError("invalid import")
    edits = []
    for n in walk(node):
        if n.type=="call_expression" and n.child_by_field_name("function").text==b"kani::assert":
            fn = n.child_by_field_name("function")
            edits.append((fn.start_byte,fn.end_byte,b"assert!"))
        if n.type=="macro_invocation" and n.parent.type=="match_arm" and n.text.startswith(b"assert"):
            edits.append((n.start_byte,n.end_byte,b"{ "+n.text+b"; }"))
    body = node.text
    for start,end,raw in sorted(edits,reverse=True):
        body = body[:start-node.start_byte]+raw+body[end-node.start_byte:]
    projected = ("\n".join(uses)+"\n"+"\n".join(attributes(node))+"\n").encode()+body
    (OUT/"projected.rs").write_bytes(projected)
    spec,test = derive(projected,name)
    test = test.replace("mod p28_auto {","mod p28_auto {\n    extern crate std;\n    use self::std::println;")
    if spec["inputs"][0].startswith("["):
        # Keep nominal width in this secondary control. No widened-domain claim.
        size = int(spec["inputs"][0].split(";")[1][:-1])
        test = test.replace("<const P28_N:usize>","").replace("P28_N",str(size))
        test = re.sub(r"(?s)if extended \{ visit!.*?\} else \{ visit!\(\d+\); \}",f"visit!({size});",test)
        if "if extended" in test:
            raise ValueError("fixed-width projection failed")
    spec["generated"] = digest(test.encode())
    return spec,test


def replay(t,case):
    name = case["harness"]
    flags = ["-p",case["package"],"--lib"]
    spec,test = diagnostic((t.base/case["source"]).read_bytes(),name)
    (OUT/"spec.json").write_text(json.dumps(spec,indent=2))
    dest = t.base/case.get("host",case["source"])
    dest.write_bytes(dest.read_bytes()+test.encode())
    t.call("patch","git","diff","--",dest)
    for tag in ("fixed","repeat"):
        log = t.call(tag,"cargo","test",*flags,"p28_auto::p28_challenge","--","--nocapture")
        print(tag,inspect(log,t.events[-1]["rc"]))


if __name__=="__main__":
    case = json.loads(Path(sys.argv[1]).read_text())[sys.argv[2]]
    with tempfile.TemporaryDirectory() as tmp:
        replay(Trial(Path(tmp),case["repo"],case["commit"],single=True),case)
