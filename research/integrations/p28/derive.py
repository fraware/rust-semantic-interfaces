"""Derive native, bounded challenges from a narrow subset of Rust Kani proofs."""
import hashlib
import re
from generate import functions, attributes, walk

DRAW = re.compile(rb"let\s+(?:mut\s+)?(\w+)\s*:\s*(.*?)\s*=\s*kani::any\(\)\s*;", re.S)
TURBO = re.compile(rb"let\s+(?:mut\s+)?(\w+)\s*=\s*kani::any::<([^>]+)>\(\)\s*;")
ASSERT = {b"assert", b"assert_eq", b"assert_ne"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def samples(kind):
    if kind=="bool":
        return ["false","true"]
    if not re.fullmatch(r"[iu](8|16|32|64|128|size)",kind):
        raise ValueError("unsupported draw "+kind)
    return [kind+"::MIN",kind+"::MAX","0","1","2","3","7","8","15","16","31","32","63","64","127",
            kind+"::MAX-1"] + (["-1","-2",kind+"::MIN+1"] if kind.startswith("i") else [])


def derive(data, name):
    node, = functions(data)[name]
    attrs = list(attributes(node))
    if "#[kani::proof]" not in attrs or any("stub" in a or "should_panic" in a for a in attrs):
        raise ValueError("only ordinary unstubbed proofs")
    root = node.child_by_field_name("body")
    changes,draws,assertions = [],[],[]
    for child in walk(root):
        if child.type=="let_declaration" and (m:=DRAW.fullmatch(child.text) or TURBO.fullmatch(child.text)):
            if child.parent!=root:
                raise ValueError("conditional draw")
            kind = re.sub(r"\s+","",m[2].decode())
            param = f"p28_arg{len(draws)}"
            draws.append((param,kind))
            value = child.child_by_field_name("value")
            changes.append((value.start_byte,value.end_byte,param.encode()))
        if child.type=="expression_statement":
            if child.text.startswith(b"kani::assume(") and child.text.endswith(b");"):
                changes.append((child.start_byte,child.end_byte,b"if !("+child.text[13:-2]+b") {return;}"))
            if child.text.split(b"!")[0] in ASSERT:
                index = len(assertions)
                assertions.append(child.text.decode())
                changes.append((child.start_byte,child.start_byte,
                                f"p28_hits[{index}]+=1; *p28_active={index+1}; ".encode()))
                changes.append((child.end_byte,child.end_byte,b" *p28_active=0; "))
    if not assertions or not 1<=len(draws)<=3:
        raise ValueError("need a statement assertion and one to three typed inputs")
    body = root.text
    for start,end,replacement in sorted(changes,reverse=True):
        body = body[:start-root.start_byte]+replacement+body[end-root.start_byte:]
    if b"kani::" in body:
        raise ValueError("unsupported Kani primitive")
    scope = node.parent
    uses = "\n".join(n.text.decode() for n in scope.named_children if n.type=="use_declaration")
    types = [t for _,t in draws]
    array = re.fullmatch(r"\[u8;(\d+)\]",types[0])
    if array:
        if len(types)!=1 or not 1<=int(array[1])<=64:
            raise ValueError("array limit")
        n = int(array[1])
        lengths = sorted(set([n]+list(range(1, min(n+8,64)+1))))
        calls = "\n".join(f"visit!({size});" for size in lengths)
        if b"any::<" not in root.text or re.search(rb":\s*\[\s*u8\s*;",root.text):
            body = re.sub(rb"\[\s*u8\s*;\s*"+array[1].encode()+rb"\s*\]",b"[u8;P28_N]",body,count=1)
        signature = "<const P28_N:usize>"
        args = "p28_arg0:[u8;P28_N]"
        exercise = f"if extended {{ {calls} }} else {{ visit!({n}); }}"
    else:
        signature = ""
        args = ",".join(p+":"+t for p,t in draws)
        exercise = "probe!("+",".join(p for p,_ in draws)+");"
        for p,t in reversed(draws):
            exercise = "for "+p+" in ["+",".join(samples(t))+"] {"+exercise+"}"
    generated = (TEMPLATE.replace("@uses",uses).replace("@sig",signature).replace("@args",args)
                 .replace("@body",body.decode()).replace("@count",str(len(assertions)))
                 .replace("@exercise",exercise))
    return dict(name=name,inputs=types,assertions=assertions,original=digest(node.text),
                generated=digest(generated.encode())), generated


TEMPLATE = r"""
#[cfg(test)]
mod p28_auto {
    #[allow(unused_imports)]
    use super::*;
    @uses
    fn run@sig(@args,p28_hits:&mut [u64],p28_active:&mut usize) @body
    #[test]
    fn p28_challenge() {
        let extended = std::env::var_os("P28_EXTENDED").is_some();
        let mut hits = [0u64;@count];
        let mut count = 0u64;
        macro_rules! probe {
            ($($arg:expr),+) => {{
                let mut active = 0usize;
                count += 1;
                if std::panic::catch_unwind(std::panic::AssertUnwindSafe(
                    || run($($arg,)+ &mut hits,&mut active))).is_err() {
                    println!("P28 witness {:?} active {} count {} hits {:?}",($($arg,)+),active,count,hits);
                    panic!("P28 stopped on panic");
                }
            }}
        }
        #[allow(unused_macros)]
        macro_rules! visit {
            ($n:literal) => {{
                probe!([0u8;$n]);
                probe!([255u8;$n]);
                for i in 0..$n {
                    for a in [1u8,2,255] {
                        let mut x = [0u8;$n];
                        x[i] = a;
                        probe!(x);
                        for j in i+1..$n {
                            for b in [1u8,2] {
                                x[j] = b;
                                probe!(x);
                                for k in j+1..$n {
                                    x[k] = 1;
                                    probe!(x);
                                    x[k] = 0;
                                }
                                x[j] = 0;
                            }
                        }
                    }
                }
            }}
        }
        @exercise
        println!("P28 completed {} hits {:?}",count,hits);
    }
}
"""
