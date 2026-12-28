"""Sensitivity of bounded placement to independently executable public algorithms.

This is conditional on the new graph's operations being available with the
declared semantics, not a proof of global sufficiency or actual API placement.
"""
import json
from pathlib import Path
import sys
import model as m

BASE=dict(m.NODES)


def variants():
    return {
        "original":BASE,
        "public_raw":{**BASE,"raw_const_param":m.Node(("unevaluated",))},
        "public_structural_flags":{
            "retained":m.Node(("owner",),True),
            "unevaluated":m.Node(("retained",)),
            "raw_const_param":m.Node(("unevaluated",)),
            "inline_kind":m.Node(("unevaluated",),True),
            # Computes only the task-relevant flags, not instantiated Rust types.
            "sub_flags":m.Node(("unevaluated","context")),
            "old_reduce":m.Node(("raw_const_param",),policy=True),
            "new_reduce":m.Node(("inline_kind","sub_flags"),policy=True),
        }
    }


def evaluate(name,graph):
    previous=m.NODES
    try:
        m.NODES=graph
        rows=list(m.enumerate_designs())
        strict=m.constrained(rows,privileged_consumer_nodes=0,producer_policy_nodes=0)
        no_ctx=[r for r in strict if "context" not in r["requests"]]
        result={"assignments":2**len(graph),"valid":len(rows),"frontier":len(m.frontier(rows)),
                "strict":strict,"strict_without_context":no_ctx,
                "candidate":m.evaluate({"retained"})}
        print("SENSITIVITY",name,json.dumps(result,sort_keys=True),sep="\t")
        return result
    finally:
        m.NODES=previous


def main(out):
    report={k:evaluate(k,v) for k,v in variants().items()}
    assert len(report["original"]["strict"])==1
    assert not report["original"]["strict_without_context"]
    assert report["public_structural_flags"]["strict_without_context"]
    assert report["public_structural_flags"]["candidate"]["metrics"]["privileged_consumer_nodes"]==1
    out.mkdir(exist_ok=True)
    (out/"sensitivity.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
