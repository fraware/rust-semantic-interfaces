#!/usr/bin/env python3
"""Replay selected headline observations from durable archives; not fresh runs.

Extends the prior E7f local offline audit to the Git-backed inventory, includes
historical local digest cross-checks, synthetic timing records and E8 proof log.
"""
from pathlib import Path
import hashlib
import json
import math
import re
import statistics
import zipfile
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read(aid, filename):
    with zipfile.ZipFile(ROOT / "archives" / f"github-actions-artifact-{aid}.zip") as z:
        names = [n for n in z.namelist() if n == filename or n.endswith("/" + filename)]
        require(len(names) == 1, f"{aid}: ambiguous or missing {filename}")
        return z.read(names[0]).decode("utf-8")

def records(aid, filename, tag):
    return [l.split("\t") for l in read(aid, filename).splitlines() if l.startswith(tag + "\t")]

def data(aid, filename="results.json"):
    return json.loads(read(aid, filename))

def profile(aid):
    result = Counter()
    old, new = [], []
    for name in ("arrayvec", "smallvec", "num_traits"):
        p = records(aid, name + ".tsv", "PROFILE")
        c = records(aid, name + ".tsv", "COMPARE")
        t = records(aid, name + ".tsv", "TIME")
        require(len(p) == len(c) > 0 and len({r[1] for r in p}) == len(p)
                and len({r[1] for r in c}) == len(c), "profile row count")
        by_name = {r[1]: r for r in c}
        require({r[1] for r in p} == set(by_name), "profile root identity")
        require(all(r[2] == by_name[r[1]][2] for r in p), "original outcome mismatch")
        timings = defaultdict(list)
        for r in t:
            timings[r[1]].append(r)
        require(set(timings) == set(by_name), "timing root identity")
        for group in timings.values():
            require(len(group) == 5 and {int(r[2]) for r in group} == set(range(5))
                    and all(int(r[3]) == 20 and int(r[4]) > 0 and int(r[5]) > 0 for r in group), "timing completeness")
            old.append(statistics.median(int(r[4])/20 for r in group))
            new.append(statistics.median(int(r[5])/20 for r in group))
        result.update(roots=len(p), original_positive=sum(r[2]=="true" for r in c),
                      migrated_positive=sum(r[3]=="true" for r in c),
                      disagreements=sum(r[2]!=r[3] for r in c), timing_pairs=len(t))
        for k, i in [("visits",3),("empty",4),("operands",5),("demanded",6),
                     ("excluded_intrinsic",8),("excluded_trivial",9),("early",10)]:
            result[k] += sum(int(r[i]) for r in p)
    result["equal_root_ratio"] = sum(new)/sum(old)
    return dict(result)

def timing_audit():
    eager_ratios, local_ratios, root_ratios, early_local, early_root = [], [], [], [], []
    external = cross = unavailable = pairs = three_arm = iterations = iterator = 0
    for aid in (16719092586, 16719017150):
        summary = data(aid, "summary.json")
        for opt in (0, 3):
            f = f"mir-{opt}.tsv"
            ex, cr = records(aid, f, "EXTERNAL"), records(aid, f, "CROSS")
            require(len(ex)==6 and all(r[4]==r[5] for r in ex), "external agreement")
            require(len(cr)==3 and all(r[2:]==["true","true"] for r in cr), "cross-root agreement")
            require(records(aid, f, "UNAVAILABLE")==[["UNAVAILABLE","method","ADT"]], "unavailable records")
            external += len(ex); cross += len(cr); unavailable += 2
            groups = defaultdict(list)
            for row in records(aid, f, "BENCH"):
                groups[row[1]].append(row)
            require(len(groups)==10, "E6c group count")
            for item in summary[str(opt)]["benchmarks"]:
                group = groups[item["name"]]
                require(len(group)==7 and {int(r[4]) for r in group}==set(range(7))
                        and all(int(r[5])==500 for r in group), "E6c timing count")
                ratio = statistics.median(int(r[7])/int(r[6]) for r in group)
                require(math.isclose(ratio, item["median_paired_ratio"], rel_tol=1e-12), "E6c ratio")
                eager_ratios.append(ratio); pairs += len(group)
    for aid in (16719029993, 16718888236):
        summary = data(aid, "summary.json")
        for opt in (0, 3):
            f = f"mir-{opt}.tsv"
            it = records(aid, f, "ITER")
            require(len(it)==21 and records(aid, f, "UNAVAILABLE")==[["UNAVAILABLE","ADT"]], "iterator records")
            iterator += len(it)
            for tag, start, count, niter in (("LOCAL",6,10,500),("ROOT",4,13,200)):
                groups = defaultdict(list)
                for row in records(aid, f, tag):
                    groups[row[1]].append(row)
                require(len(groups)==count, "E6e group count")
                for item in summary[str(opt)][tag]:
                    group = groups[item["name"]]
                    require(len(group)==9 and {int(r[start-1]) for r in group}==set(range(9))
                            and all(int(r[start])==niter for r in group), "E6e timing count")
                    triples = [[int(r[i]) for i in range(start+1,start+4)] for r in group]
                    require(all(min(t)>0 for t in triples), "nonpositive timing")
                    ratio = statistics.median(c/a for a,b,c in triples)
                    speed = statistics.median(b/c for a,b,c in triples)
                    require(math.isclose(ratio,item["lazy_over_original"],rel_tol=1e-12)
                            and math.isclose(speed,item["eager_over_lazy"],rel_tol=1e-12), "E6e ratio")
                    (local_ratios if tag=="LOCAL" else root_ratios).append(ratio)
                    if item["name"]=="bench_128_first":
                        if tag=="LOCAL":
                            require(all(r[2:4]==["129","1"] for r in group),"early match demand")
                            early_local.append(speed)
                        else:
                            early_root.append(speed)
                    three_arm += len(group); iterations += len(group)*niter*3
    require((external,cross,unavailable,pairs,iterator,three_arm,iterations)==(24,12,8,280,84,828,820800),
            "timing/coverage totals")
    return {"E6c_pairs":pairs,"E6c_external":external,"E6c_cross":cross,"E6c_unavailable":unavailable,
            "E6c_ratio_range":[min(eager_ratios),max(eager_ratios)],"E6e_iterator_checks":iterator,
            "E6e_rounds":three_arm,"E6e_timed_invocations":iterations,
            "E6e_lazy_original_local_range":[min(local_ratios),max(local_ratios)],
            "E6e_lazy_original_root_range":[min(root_ratios),max(root_ratios)],
            "E6e_early_eager_lazy_local_range":[min(early_local),max(early_local)],
            "E6e_early_eager_lazy_root_range":[min(early_root),max(early_root)]}

def main():
    report = {}
    manifest = json.loads((ROOT/"manifest.json").read_text())
    indexed = {a["id"]: (r, a) for r in manifest["runs"] for a in r["artifacts"] if a["state"]=="archived"}
    pins = dict((int(a),sha) for a,sha in (l.split() for l in (ROOT/"prior-local-sha256.tsv").read_text().splitlines()))
    require(len(pins)==31,"historical local digest count")
    for aid, sha in pins.items():
        r, a = indexed[aid]
        require(a["sha256"]==sha and digest((ROOT/a["path"]).read_bytes())==sha, f"prior local digest {aid}")
        require(read(aid,"revision.txt").strip()==r["head_sha"], f"recorded experiment revision {aid}")
    report["prior_local_archives_matched"] = len(pins)
    for aid, filename in ((16714839382,"target-results.json"),(16715860680,"released-results.json")):
        cases = data(aid,filename)["cases"]
        require(len(cases)==21 and all(c["status"]=="pass" and c["control"]["returncode"]==0 and
                (c["probe"]["returncode"]==0)==(c["expected"]=="accept") for c in cases),"E1 outcomes")
    report["E1_control_probe_pairs"]=42
    e2=data(16716141423)["cases"]; require(len(e2)==6 and all(c["pass"] and c["source_matches"] for c in e2),"E2")
    e3=data(16716605865)["cases"]; require(len(e3)==10 and all(c["pass"] for c in e3),"E3")
    report.update(E2_cases=6,E3_cases=10)
    e4=data(16716831298); require(e4["status"]=="fail" and len(e4["cases"])==9 and sum(c["pass"] for c in e4["cases"])==5,"E4 failure")
    obs=data(16716977269)["observations"]
    require(len(obs)==162 and sum(o["expected_positive"] and o["status"]=="accepted" for o in obs)==90
            and sum(not o["expected_positive"] and o["status"]=="accepted" for o in obs)==12
            and sum(o["status"]=="expected_E0080" for o in obs)==60,"E4b")
    report.update(E4_predictions_matched=5,E4b_observations=162)
    e5=records(16717233525,"oracle.tsv","E5_ORACLE"); require(len(e5)==6 and all(r[2]=="match" for r in e5),"E5")
    e6=[r for opt in (0,3) for r in records(16717959167,f"mir-{opt}.tsv","E6")]
    require(len(e6)==36 and all(r[4]==f"Some({r[3]})" for r in e6),"E6")
    report.update(E5_oracle_matches=6,E6_helper_comparisons=36)
    roots=[]; owners=[]
    for aid in (16718559957,16719016503):
        for opt in (0,3):
            roots+=records(aid,f"mir-{opt}.tsv","ROOT"); owners+=records(aid,f"mir-{opt}.tsv","OWNER")
    require(len(roots)==40 and all(r[2]==r[3]==r[4] for r in roots) and len(owners)==16 and
            all(r[4]==f"Some({r[3]})" for r in owners),"E6b")
    report.update(E6b_root_comparisons=40,E6b_owner_comparisons=16)
    report.update(timing_audit())
    orig=profile(16720126132)
    require(orig["roots"]==499 and orig["visits"]==1015 and orig["disagreements"]==18 and orig["empty"]==599
            and orig["operands"]==1430 and orig["demanded"]==1380 and orig["excluded_intrinsic"]==20,"E6f")
    report["E6f"]=orig
    for aid in (16719971850,16720767275,16725544439,16726756915):
        result=profile(aid); report[str(aid)]=result
        require(result["roots"]==499,"locked corpus")
        if aid==16719971850:
            hybrid=[r for n in ("arrayvec","smallvec","num_traits") for r in records(aid,n+".tsv","HYBRID")]
            require(len(hybrid)==499 and all(r[2]==r[4] for r in hybrid),"hybrid")
        else:
            require(result["disagreements"]==0,"revised agreement")
    require(report["16725544439"]["visits"]==1015 and report["16726756915"]["visits"]==995,"E7a visits")
    patch=read(16725544439,"candidate.patch")
    require(patch==read(16726756915,"candidate.patch")==read(16860787071,"candidate.patch"),"candidate identity")
    require(sum(l.startswith("+") and not l.startswith("+++") for l in patch.splitlines())==23,"candidate additions")
    report["E7a_root_comparisons"]=998
    for aid in (16725844533,16726527750):
        native=[r.split("\t") for r in read(aid,"native.tsv").splitlines()]
        require(len(native)==6 and all(r[2]=="pass" for r in native),"native direct test executions")
        reg=records(aid,"regression.tsv","REGRESSION")
        require({r[1]:r[2] for r in reg}=={"clean":"0","direct":"1","hidden":"1","absent":"None"},"new regression")
    report["E7b_direct_native_executions"]=12
    for opt in (0,3):
        a=records(16726079520,f"kani-original-{opt}.tsv","IN_TREE")
        b=records(16726079520,f"kani-migrated-{opt}.tsv","IN_TREE")
        require(a==b and len(a)==11,"in-tree Kani outcomes")
    report["E7b_in_tree_comparisons"]=22
    suites=[]
    for arm in ("original","migrated"):
        log=read(16860049965,f"{arm}-suite.log")
        rows=re.findall(r"^test (\S+) \.\.\. (ok|FAILED|ignored)(?:,.*)?$",log,re.M)
        require(len(rows)==len(set(n for n,s in rows))==50 and all(s=="ok" for _,s in rows),"E7c")
        suites.append(sorted(rows))
    require(suites[0]==suites[1],"E7c test set identity")
    report["E7c_unit_test_executions"]=100
    aid=16860787071
    require(read(aid,"cbmc-version.txt").startswith("6.11.0 "),"CBMC pin")
    require(read(aid,"original-Cargo.lock")==read(aid,"migrated-Cargo.lock") and not read(aid,"workspace-lock.diff.txt").strip(),"locks")
    def cells(l):
        return tuple(" ".join(c.split()) for c in l.strip().strip("|").split("|"))
    expected=[cells(l) for l in read(aid,"expected.txt").splitlines() if l.startswith("|")]
    require(len(expected)==32,"expected rows")
    for arm in ("original","migrated"):
        log=read(aid,f"{arm}-verification.log")
        actual=[cells(l) for l in log.splitlines() if l.strip().startswith("|")]
        require(all(actual.count(r)==1 for r in expected),"E7d expected rows")
        require(Counter(re.findall(r"^VERIFICATION:- (SUCCESSFUL|FAILED)\s*$",log,re.M))=={"SUCCESSFUL":22,"FAILED":1},"E7d raw outcomes")
        require("Complete - 22 successfully verified functions, 1 failures, 23 total." in log
                and read(aid,f"{arm}-exit.txt").strip()=="1" and "Failed Checks: attempt to add with overflow" in log,"E7d failure control")
        require(not re.search(r"internal compiler error|panicked at|Kani unexpectedly panicked",log,re.I),"E7d unexpected panic")
    report.update(E7d_verification_executions=46,E7d_expected_table_entries=64)
    require(read(16859724945,"bootstrap-exit.txt").strip()=="1" and
            "ambiguous argument 'HEAD^1'" in read(16859724945,"compiletest.log"),"E7e initial failure")
    report["E7e_initial"]="infrastructure failure before compiler build; no compiletest result"
    log=read(16870278787,"proofs.log")
    require("sorryAx" not in log and "error:" not in log,"Lean successful proof log")
    rows=re.findall(r"'SemanticInterfaces\.(\w+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)",log)
    require(len(rows)==len({n for n,_ in rows})==10,"Lean theorem count")
    counts=Counter(tuple(sorted(x.strip() for x in ax.split(",") if x.strip())) for _,ax in rows)
    require(counts=={():5,("propext",):3,("Quot.sound","propext"):1,
                     ("Classical.choice","Quot.sound","propext"):1},"Lean axiom audit")
    require(digest((ROOT.parent/"formal/InterfaceContracts.lean").read_bytes())==
            read(16870278787,"source-digest.txt").split()[0],"Lean source digest")
    require("sorryAx" in read(16869159214,"proofs.log"),"initial failed proof record")
    report.update(E8_theorems=10,E8_nonstandard_axioms=0)
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
