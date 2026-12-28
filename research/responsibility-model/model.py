"""Exact finite placement enumeration for a declared local Kani dependency graph.

Costs are structural counts, not time, money, public method count or proof of
semantic equivalence. The graph omits worklist/availability policy and has no
arbitrary new operations, encodings or multi-round calls.
"""
from dataclasses import dataclass
from itertools import product
import json
from pathlib import Path
import sys

INPUTS=frozenset({"owner","context"})
TASKS=frozenset({"old_reduce","new_reduce"})


@dataclass(frozen=True)
class Node:
    deps: tuple[str,...]
    privileged: bool=False
    policy: bool=False


NODES={
    "retained":Node(("owner",),True),
    "unevaluated":Node(("retained",)),
    "raw_const_param":Node(("unevaluated",),True),
    "instantiate":Node(("unevaluated","context"),True),
    "inline_kind":Node(("unevaluated",),True),
    "sub_flags":Node(("instantiate",),True),
    "old_reduce":Node(("raw_const_param",),policy=True),
    "new_reduce":Node(("inline_kind","sub_flags"),policy=True),
}
METRICS=("producer_nodes","privileged_consumer_nodes","producer_policy_nodes",
         "exported_values","request_values")


def check_graph():
    seen=set(INPUTS)
    for name,node in NODES.items():
        if not set(node.deps)<=seen:
            raise ValueError(f"unresolved or cyclic dependency: {name}")
        seen.add(name)
    if not TASKS<=seen:
        raise ValueError("unresolved task")


def evaluate(provider):
    """One-round placement: provider may depend on input requests or provider nodes."""
    if not provider<=NODES.keys():
        raise ValueError("unknown placement")
    consumer=set(NODES)-provider
    if any(d in consumer for n in provider for d in NODES[n].deps):
        return None
    exports=(set(TASKS)&provider)|{d for n in consumer for d in NODES[n].deps if d in provider}
    requests={d for n in provider for d in NODES[n].deps if d in INPUTS}
    metrics=(len(provider),sum(NODES[n].privileged for n in consumer),
             sum(NODES[n].policy for n in provider),len(exports),len(requests))
    return {"provider":sorted(provider),"consumer":sorted(consumer),"exports":sorted(exports),
            "requests":sorted(requests),"metrics":dict(zip(METRICS,metrics,strict=True))}


def enumerate_designs():
    check_graph()
    for bits in product((False,True),repeat=len(NODES)):
        design=evaluate({n for n,b in zip(NODES,bits,strict=True) if b})
        if design is not None:
            yield design


def dominates(a,b,metrics=METRICS):
    x=[a["metrics"][m] for m in metrics]
    y=[b["metrics"][m] for m in metrics]
    return all(i<=j for i,j in zip(x,y,strict=True)) and any(i<j for i,j in zip(x,y,strict=True))


def frontier(rows):
    return [r for r in rows if not any(dominates(s,r) for s in rows)]


def constrained(rows,**bounds):
    if not set(bounds)<=set(METRICS):
        raise ValueError("unknown budget")
    return [r for r in rows if all(r["metrics"][k]<=v for k,v in bounds.items())]


def main(out):
    rows=list(enumerate_designs())
    named={
        "all_internal_client":evaluate(set()),
        "candidate_extraction_only":evaluate({"retained"}),
        "provider_contextual_decisions":evaluate(set(NODES)),
        "provider_semantic_primitives_consumer_policy":evaluate(set(NODES)-TASKS),
    }
    # This requirement is deliberately stricter than the real candidate:
    # consumer has no privileged local semantic operations, and controls both reductions.
    strict=constrained(rows,privileged_consumer_nodes=0,producer_policy_nodes=0)
    no_context=[r for r in strict if "context" not in r["requests"]]
    report={"scope":"declared eight-node local graph; structural counts only",
            "nodes":{k:{"deps":v.deps,"privileged":v.privileged,"policy":v.policy} for k,v in NODES.items()},
            "valid_placements":len(rows),"frontier":frontier(rows),"named":named,
            "strict_consumer_policy":strict,"strict_without_context_request":no_context,
            "all_placements":rows}
    out.mkdir(exist_ok=True)
    (out/"placement.json").write_text(json.dumps(report,indent=2)+"\n")
    print("PLACEMENTS",len(rows),"FRONTIER",len(report["frontier"]),"STRICT",len(strict),"STRICT_NO_CONTEXT",len(no_context))
    for k,v in named.items():
        print("DESIGN",k,json.dumps(v,sort_keys=True),sep="\t")
    for v in strict:
        print("STRICT",json.dumps(v,sort_keys=True),sep="\t")


if __name__=="__main__":
    main(Path(sys.argv[1]))
