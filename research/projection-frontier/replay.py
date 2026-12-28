"""Digest-pinned projection replay with joint-task and exact-key transfer diagnostics."""
from collections import Counter, defaultdict
import hashlib
import itertools
import json
from pathlib import Path
import sys
import tempfile
import zipfile

from analyze import read, audit, FAMILIES, CRATES, require

ARTIFACTS = {
    "native": ("c257d2f1e8aabb6a61caca5ef24de350dede82de6c0d987c939caaf7394d45f5",
               "137d1d49458b73b7b85d2c1599d8730886d65e47"),
    "december": ("b76424fb150b7d7655a4d335372ca9850dcb1475d867092297bbb73e3a50080f",
                 "a27f10be2667d9e20097e243fd5e9c25c6b5c7fe"),
}
REV="317ba3512c173ee785a67bc23163196aa1464b6b"
# Secondary, retrospective combinations; not part of the original nine-family design.
JOINT_FAMILIES = {
    **FAMILIES,
    "raw_and_contextual": lambda r: (r["raw"], r["context"]),
    "old_bit_and_substituted": lambda r: (r["old"], r["sub"]),
    "old_bit_and_contextual": lambda r: (r["old"], r["context"]),
}


def load(path,pin):
    digest,compiler=ARTIFACTS[pin]
    require(hashlib.sha256(path.read_bytes()).hexdigest()==digest,"artifact digest")
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as td:
        require(z.testzip() is None,"CRC")
        d=Path(td)
        def get(name):
            names=[n for n in z.namelist() if Path(n).name==name]
            require(len(names)==1,"missing/duplicate member "+name)
            return z.read(names[0])
        require(get("revision.txt").decode().strip()==REV,"revision")
        require(("commit-hash: "+compiler).encode() in get("compiler.txt"),"pin")
        data={}
        for crate in CRATES:
            p=d/f"{crate}.tsv"
            p.write_bytes(get(p.name))
            data[crate]=read(p,crate)
        original=json.loads(get("projection-report.json"))
        groups={**data,"real_pooled":sum((data[c] for c in CRATES[1:]),[])}
        replay={n:{k:{t:audit(rows,f,t) for t in ("old","new")} for k,f in FAMILIES.items()} for n,rows in groups.items()}
        require(json.loads(json.dumps(replay))==original,"original report replay differs")
        return data


def joint(rows,key):
    groups=defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    bad=[]
    for k,g in groups.items():
        counts=Counter((r["old"],r["new"]) for r in g)
        if len(counts)>1:
            a,b=next((x,y) for x,y in itertools.combinations(g,2)
                     if (x["old"],x["new"])!=(y["old"],y["new"]))
            bad.append({"key":k,"count":len(g),"minimum_errors":len(g)-max(counts.values()),
                        "witnesses":[a,b]})
    return {"visits":len(rows),"fibers":len(groups),"mixed_fibers":len(bad),
            "minimum_joint_sample_errors":sum(x["minimum_errors"] for x in bad),
            "witnesses":sorted(bad,key=lambda x:repr(x["key"]))[:5]}


def transfer(train,test,key):
    groups=defaultdict(set)
    for r in train:
        groups[key(r)].add((r["old"],r["new"]))
    counts=Counter()
    for r in test:
        answers=groups.get(key(r))
        if not answers:
            counts["unseen_key"]+=1
        elif len(answers)>1:
            counts["ambiguous_train_key"]+=1
        elif (r["old"],r["new"]) in answers:
            counts["correct_unique_key"]+=1
        else:
            counts["wrong_unique_key"]+=1
    require(sum(counts.values())==len(test),"transfer partition")
    return {k:counts[k] for k in ("correct_unique_key","wrong_unique_key","ambiguous_train_key","unseen_key")}


def main(native,dec,out):
    d={"native":load(native,"native"),"december":load(dec,"december")}
    report={}
    for pin,data in d.items():
        real=sum((data[c] for c in CRATES[1:]),[])
        allrows=real+data["fixture"]
        report[pin]={}
        for name,key in JOINT_FAMILIES.items():
            entry={"real":joint(real,key),"with_fixture":joint(allrows,key),
                   "leave_one_library_out":{c:transfer(sum((data[x] for x in CRATES[1:] if x!=c),[]),data[c],key) for c in CRATES[1:]},
                   "fixture_held_out":transfer(real,data["fixture"],key)}
            report[pin][name]=entry
            print("JOINT",pin,name,entry["real"]["minimum_joint_sample_errors"],
                  entry["with_fixture"]["minimum_joint_sample_errors"],
                  json.dumps(entry["fixture_held_out"],sort_keys=True),sep="\t")
    report["cross_pin"]={}
    for name,key in JOINT_FAMILIES.items():
        a,b=(sum((d[p][c] for c in CRATES[1:]),[]) for p in ("native","december"))
        report["cross_pin"][name]={"pooled":joint(a+b,key),
              "native_to_december":transfer(a,b,key),"december_to_native":transfer(b,a,key)}
    out.mkdir(exist_ok=True)
    (out/"joint-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Replayed both original projection reports exactly; joint and transfer diagnostics complete")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
