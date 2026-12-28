"""Digest-pinned replay of the completed external workload, no fresh verification."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from check import observe, require, ARMS

D1="cd9f7a565e79aac168aa39df9c3f46ad2ac96408a38c066a4c63fc646a34393d"
D2="64434519a8a4fbd6b267e4df0c9ae3c605972e392858d1678a47d39146f16947"
REV="39aab60a0566e238a749303dee945c86602c05fd"
REASON="the function has a `const {}` block that may constrain its generic parameter(s), and the arguments autoharness substitutes are not guaranteed to satisfy it"


def load(path,digest):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==digest,"digest")
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,"CRC")
        rows={}
        for i in z.infolist():
            if not i.is_dir():
                name=Path(i.filename).name
                require(name not in rows,"duplicate member")
                rows[name]=z.read(i)
        return rows


def main(base,run,out):
    a=load(base,D1); b=load(run,D2)
    require(a["revision.txt"].strip()==b"2d442b591b8d7e928470da2f60707d9cf907e796","baseline revision")
    require(b["revision.txt"].decode().strip()==REV,"run revision")
    require(b"commit-hash: 137d1d49458b73b7b85d2c1599d8730886d65e47" in b["compiler.txt"],"compiler")
    require(b["kani-revision.txt"].strip()==b"5cc279ed661517b473331148347c7c8c72523c9e","Kani")
    require(b["charon.txt"].strip().startswith(b"01d8875fd599a2a38f56fb96fed6880b8492fb09 "),"Charon")
    require(b["cbmc-version.txt"].startswith(b"6.11.0"),"CBMC")
    require(a["smallvec-exit.txt"].strip()==b"1" and a["smallvec-lock-exit.txt"].strip()==b"0","baseline exits")
    for name in ("smallvec-Cargo.lock","smallvec-source-hashes.txt","smallvec-feasibility.log"):
        require(a[name]==b[name],"baseline source mismatch "+name)
    require(hashlib.sha256(a["smallvec-Cargo.lock"]).hexdigest()=="b3af81f1dfb000775e771550e8a0b7b14c3e7bd3e621ad819ef0c7cec0606192","lock")
    require(not b["stock-wrapper.tsv"] and not b["stock-source.patch"] and not b["patched-original-source.patch"] and bool(b["patched-migrated-source.patch"]),"treatment")
    expected=observe(a["smallvec-feasibility.log"].decode())
    observations={}
    for arm in ARMS:
        require(b[f"{arm}-exit.txt"].strip()==b"1","arm exit")
        require(b[f"{arm}-Cargo.lock"]==a["smallvec-Cargo.lock"],"arm lock")
        require(b[f"{arm}-fixture.txt"]==a["smallvec-source-hashes.txt"],"arm source")
        require(b[f"{arm}-stock-after.txt"]==b["stock-before.txt"],"stock mutation")
        require(bool(b[f"{arm}-sysroot.txt"]),"missing sysroot hashes")
        if arm!="stock":
            require(b"kani_compiler\t" in b[f"{arm}-wrapper.tsv"],"missing wrapper")
        observations[arm]=observe(b[f"{arm}-verification.log"].decode())
        require(observations[arm]==expected,"outcome mismatch")
    # JSON serialization converts tuples to lists; compare canonical JSON values.
    require(json.loads(b["comparison.json"])==json.loads(json.dumps(observations)),"summary mismatch")
    skips=expected["tables"]["skipped"]
    require(len(skips)==108,"unexpected skip count")
    targeted=[r for r in skips if r[2]=="Generic Function: "+REASON]
    require(len(targeted)==1,"observed classifier skip record missing or duplicated")
    report={"scope":"offline exact three-arm comparison and root skip-reason evidence; no dynamic call-count or comparative timing inference",
            "source_artifacts":[17123471116,17136749006],"selected":len(expected["tables"]["selected"]),
            "skipped":len(skips),"skip_reason_counts":dict(Counter(r[2] for r in skips)),
            "target_classifier_reason_rows":targeted,"target_classifier_reason_count":len(targeted),
            "results":expected["tables"]["results"],"failed_checks":expected["failed_checks"],
            "cold_raw_gnu_time":{arm:b[f"{arm}-cold-time.tsv"].decode() for arm in ARMS}}
    out.mkdir(exist_ok=True)
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
