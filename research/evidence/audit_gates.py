"""Offline audit of later A1–A3 gate evidence, not fresh execution.

Original archives are independently digest-checked by verify.py. Here replay
recorded assertions and outcomes, with strict expected identities and counts.
No archive member is executed; standard library only.
"""
from collections import Counter
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parent
ARMS = ("stock", "patched-original", "patched-migrated")
MANIFEST = json.loads((ROOT / "manifest.json").read_text())
INDEX = {a["id"]: (r, a) for r in MANIFEST["runs"] for a in r["artifacts"] if a["state"] == "archived"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(aid, name):
    run, artifact = INDEX[aid]
    require(run["status"]=="completed", "nonterminal run")
    with zipfile.ZipFile(ROOT / artifact["path"]) as z:
        names = [x for x in z.namelist() if x == name or x.endswith("/"+name)]
        require(len(names)==1, f"{aid}: missing or duplicate {name}")
        return z.read(names[0]).decode()


def plain(t):
    return re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", t)


def no_panic(t):
    require(not re.search(r"panicked at|internal compiler error|Kani unexpectedly panicked", t, re.I), "panic/ICE")


def pin(aid, revision, compiler=None):
    require(read(aid, "revision.txt").strip()==revision, "wrong recorded revision")
    if compiler:
        require("commit-hash: "+compiler in read(aid,"compiler.txt"), "wrong compiler pin")


def native():
    aid=17121076439
    require(INDEX[aid][0]["conclusion"]=="success", "native run unsuccessful")
    pin(aid,"41d9ad60752d510ca2c69bb7ea5027495f3b39b9")
    t=plain(read(aid,"compiletest.log"))
    require(re.search(r"test result: ok\. 38 passed; 0 failed; 0 ignored; 0 measured; 53 filtered out",t), "wrong native summary")
    for test in ("private_required_consts.rs","private_required_consts_boundary.rs"):
        require(len(re.findall(r"^.*test .*?rustc_public/"+re.escape(test)+r".*?\.\.\. ok\s*$",t,re.M))==1, "named test missing")
    no_panic(t)
    return {"artifact":aid,"passes":38,"filtered":53,"named_regressions":2}


def tables(t):
    # Independently identify rows by the crate column and expected field widths.
    # Restrict to actual result/selection/skip table data, not separators.
    rows = []
    for line in plain(t).splitlines():
        if line.strip().startswith("|"):
            cells=tuple(" ".join(x.split()) for x in line.strip().strip("|").split("|"))
            if cells[0]=="cargo_autoharness_generics":
                rows.append(cells)
    return {n:Counter(x for x in rows if len(x)==n) for n in (2,3,4)}


def stock():
    aid=17118323907
    pin(aid,"fe330df93cc20e9446a760fe2904aad39385efaa","137d1d49458b73b7b85d2c1599d8730886d65e47")
    expected=tables(read(aid,"expected.txt"))
    require(sum(expected[3].values())==9 and sum(expected[4].values())==23, "bad fixture expectation")
    expected[2]=Counter({x[:2]:n for x,n in expected[4].items()})
    require(sum(expected[2].values())==23, "bad selection identities")
    for arm in ARMS:
        t=plain(read(aid,arm+"-verification.log"))
        no_panic(t)
        require(read(aid,arm+"-exit.txt").strip()=="1", "wrong exit")
        require(tables(t)==expected, "raw table mismatch")
        require(t.count("Complete - 22 successfully verified functions, 1 failures, 23 total.")==1, "wrong summary")
        parts=re.split(r"^Autoharness: Checking function (.*?) against all possible inputs\.\.\.$",t,flags=re.M)
        names=[x.removesuffix("'s contract") for x in parts[1::2]]
        require(Counter(names)==Counter({x[1]:n for x,n in expected[2].items()}),"wrong execution identities")
        failure=[(name,checks) for name,body in zip(names,parts[2::2])
                 if (checks:=re.findall(r"^Failed Checks:[ \t]*(.+)$",body,re.M))]
        require(failure==[("buggy_add::<i32>",["attempt to add with overflow"])],"wrong failing check")
    return {"artifact":aid,"arms":3,"selected_per_arm":23,"skipped_per_arm":9,"success_per_arm":22}


def boundaries():
    report={}
    for aid,compiler,total,available,counts in (
        (17119816928,"137d1d49458b73b7b85d2c1599d8730886d65e47",211,178,
         [(36,3,0,189,15),(36,3,0,187,17)]),
        (17120942014,"a27f10be2667d9e20097e243fd5e9c25c6b5c7fe",216,0,
         [(219,3,0,11,15),(219,3,0,9,17)])):
        pin(aid,"13a69698e744ec6f5a38866c6f6e1bc9d5d15038",compiler)
        catalog={}
        for opt,expect in zip((0,3),counts):
            t=read(aid,f"boundary-{opt}.tsv")
            no_panic(t)
            items=[x.split("\t") for x in t.splitlines() if x.startswith("ITEM\t")]
            require(len(items)==32+total and all(len(x)==8 for x in items),"item count/shape")
            states=Counter(x[6] for x in items)
            require(tuple(states[x] for x in ("no-mir","trivial","uncomputed","empty","nonempty"))==expect,"state counts")
            require(all((x[6]=="no-mir")==(x[4]=="false") for x in items),"availability mismatch")
            require(all((x[6]=="trivial")==(x[5]=="true") for x in items),"trivial mismatch")
            require(all((int(x[7])>0)==(x[6]=="nonempty") for x in items),"operand count mismatch")
            intr={x[3]:(x[4],x[6],x[7]) for x in items if x[1]=="intrinsic"}
            require(len(intr)==total and sum(x[0]=="true" for x in intr.values())==available,"catalog count")
            require(all(x[1] in ("empty","no-mir") for x in intr.values()),"unexpected intrinsic list")
            require(f"INTRINSICS\t{total}\t{available}\t0" in t and f"COMPLETE\t25\t2\t3\t{total}" in t,"missing completion")
            require(not catalog or catalog==intr,"catalog changed across optimization")
            catalog=intr
        report[aid]={"rows":2*(32+total),"catalog":catalog,"available":available}
    a,b=(report[x]["catalog"] for x in (17119816928,17120942014))
    shared=a.keys() & b.keys()
    require(len(shared)==207 and sum(a[x][0]=="true" and b[x][0]=="false" for x in shared)==178,"cross-pin path comparison")
    return {"rows":sum(x["rows"] for x in report.values()),"intrinsics":[211,216],"available":[178,0],"shared_paths":207,"shared_available_to_unavailable":178}


def diagnostic():
    result=[]
    for aid,rev in ((17120955863,"340220a2cfd07569eba36f4d2902c2d0527c400c"),
                    (17120122246,"13a69698e744ec6f5a38866c6f6e1bc9d5d15038")):
        pin(aid,rev,"137d1d49458b73b7b85d2c1599d8730886d65e47")
        expected=read(aid,"expected.txt").splitlines()
        require(expected==["error[E0080]: values of the type `[u8; usize::MAX]` are too big for the target architecture","Found 1 compilation errors."],"wrong expected diagnostics")
        for arm in ARMS:
            t=plain(read(aid,arm+"-verification.log"))
            no_panic(t)
            require(read(aid,arm+"-exit.txt").strip()=="1","wrong negative-control exit")
            require(all(t.count(x)==1 for x in expected),"diagnostic mismatch")
            require(re.findall(r"^error\[(E\d+)\]:",t,re.M)==["E0080"],"wrong error codes")
        result.append(aid)
    return {"artifacts":result,"arms_checked":6}


def main():
    report={"scope":"offline evidence replay, not fresh compiler execution or human review",
            "A1":native(),"A2":stock(),"A3_boundaries":boundaries(),"A3_diagnostic":diagnostic()}
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
