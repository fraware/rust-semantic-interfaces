"""Explicit projections. Keep method bodies intact and score every finite input."""
import json
from pathlib import Path
import re
import sys
import tempfile
import time
from history import OUT, call
from paths import functions, probe, relational, digest
from run import execute

CASES = {
    "width": ("unicode-rs/unicode-width", "6ba498420f69e4ef7cb1689ef889db2ef3571fea"),
    "math": ("rust-lang/libm", "e9782cecbb8b3c8a8fa7c816c8798597b8f69648"),
}


def one(pattern, text):
    found = re.findall(pattern, text)
    if len(found) != 1:
        raise ValueError(pattern)
    return found[0]


def project(root, case):
    if case.startswith("width"):
        src = (root/"src/width_info.rs").read_bytes()
        gen = (root/"src/gen/width_info.rs").read_text()
        mask = one(r"const LIGATURE_TRANSPARENT_MASK: u16 = [^;]+;", src.decode())
        constants = "\n".join(one(r"const "+name+r": Self = [^;]+;", gen)
                              for name in ("VARIATION_SELECTOR_15","VARIATION_SELECTOR_16",
                                           "VARIATION_SELECTOR_1_2_OR_3"))
        item = functions(src)["set_text_presentation"].text.decode()
        prefix = ("#[derive(Clone, Copy, PartialEq, Eq)] struct WidthInfo(u16);\n"+
                  mask+"\nimpl WidthInfo {\n"+constants+"\n"+item+"\n}\n")
        target = "WidthInfo(x).set_text_presentation().0"
        spec = "if x & 0x2000 != 0 { (x & !0x8200) | 0x4000 } else { 0x4000 }"
        domain = {"width":"true", "width_skip":"x & 0x2000 == 0",
                  "width_clean":"x & 0x8200 == 0"}[case]
    else:
        text = (root/"src/math/support/int_traits.rs").read_text()
        ty = "u8" if case == "unsigned" else "i8"
        if "int_impl!(i8, u8);" not in text:
            raise ValueError("type instance")
        ret = "Self" if ty == "u8" else r"\$uty"
        method = one(r"fn abs_diff\(self, other: Self\) -> "+ret+r" \{\n[^\n]*\n            \}", text)
        # Old unsigned implementation has nested braces on one line.
        prefix = ("trait Distance { fn measure(self, other: Self) -> u8; }\nimpl Distance for "+
                  ty+" {\n"+method.replace("$uty","u8").replace("fn abs_diff", "fn measure")+"\n}\n")
        target = f"Distance::measure(x as {ty}, (x >> 8) as {ty}) as u16"
        spec = f"((x as {ty} as i16) - ((x >> 8) as {ty} as i16)).unsigned_abs()"
        domain = "true"
    return (prefix+"""
fn admitted(x:u16)->bool { DOMAIN }
fn value(x:u16)->u16 { TARGET }
fn expected(x:u16)->u16 { SPEC }
#[cfg(kani)]
#[kani::proof]
fn check_domain() {
    let x:u16 = kani::any();
    kani::assume(admitted(x));
    kani::cover!(true, "P295DOMAIN");
    assert!(value(x) == expected(x), "ORACLE");
}
#[cfg(test)]
#[test]
fn exhaustive() {
    let mut total = 0;
    let mut errors = 0;
    for x in 0..=u16::MAX {
        if admitted(x) {
            total += 1;
            if value(x) != expected(x) {
                if errors == 0 { println!("FIRST {} {} {}", x, value(x), expected(x)); }
                errors += 1;
            }
        }
    }
    println!("COUNTS {} {}", total, errors);
    assert_eq!(errors, 0);
}
""".replace("DOMAIN }",domain+" }").replace("TARGET",target).replace("SPEC",spec)).encode()


def native(root, case, versions):
    work = root/case
    work.mkdir()
    (work/"Cargo.toml").write_text('[package]\nname="sample"\nversion="0.1.0"\nedition="2021"\n[lib]\npath="lib.rs"\n')
    results = {}
    for version, data in versions.items():
        tag = case+"-"+version
        (work/"lib.rs").write_bytes(data)
        raw = call(work,tag+"-cargo","cargo","test","--lib","--no-run","--offline",
                   "--message-format=json")
        artifacts = [obj for obj in map(json.loads,raw.splitlines())
                     if obj["reason"] == "compiler-artifact" and obj["executable"]]
        if len(artifacts) != 1:
            raise ValueError("unexpected build")
        info = artifacts[0]
        exe = Path(info["executable"])
        call(work,tag+"-native",str(exe),"--nocapture",required=False)
        results[version] = dict(source=digest(data), executable=digest(exe.read_bytes()),
                                fresh=info["fresh"])
        execute(root,tag,data,"check_domain",60)
    return results


def main(root, task):
    repo, sha = CASES[task]
    call(root,"verifier","kani","--version")
    call(root,"compiler","rustc","-vV")
    call(root,"cargo","cargo","-V")
    src = root/"upstream"
    src.mkdir()
    call(src,"init","git","init","-q")
    call(src,"fetch","git","fetch","--depth=2","--no-tags","https://github.com/"+repo+".git",sha)
    cases = ["width","width_skip","width_clean"] if task=="width" else ["signed","unsigned"]
    versions = {k:{} for k in cases}
    for label, rev in (("old",sha+"^"),("new",sha)):
        call(src,label+"-checkout","git","checkout","--detach",rev)
        call(src,label+"-head","git","rev-parse","HEAD")
        for case in cases:
            versions[case][label] = project(src,case)
    report = {}
    for case, pair in versions.items():
        start = time.monotonic()
        marked, info = probe(pair["old"],pair["new"])
        paired = relational(pair["old"],pair["new"],"eq")
        info.update(seconds=time.monotonic()-start,paired=digest(paired))
        execute(root,case+"-probe",marked,"check_domain",60)
        execute(root,case+"-pair",paired,"check_domain",60)
        info["shadow"] = native(root,case,pair)
        report[case] = info
        (OUT/"facts.json").write_text(json.dumps(report,indent=2))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp),sys.argv[1])
