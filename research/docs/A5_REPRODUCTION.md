# A5 — Private independent reproduction packet

Date: 17 December 2026. **Prepared for human review; no independent human reproduction yet.** The candidate is the unchanged [23-line patch](../review/candidate.patch). This packet is AI-assisted private research, not a public contribution description or reviewer solicitation. Follow [governance](REVIEW.md).

## Decision to be made

Is the missing retained-constant observation a useful and appropriately placed public compiler interface, given its exact downstream use and costs? Kani itself documented the missing observation in [#4820](https://github.com/model-checking/kani/pull/4820); a historical provider-selection repair [#4848](https://github.com/model-checking/kani/pull/4848) remains outside the removed dependency, and [#4981](https://github.com/model-checking/kani/pull/4981) expands the client analysis. See [EVOLUTION_EVIDENCE.md](EVOLUTION_EVIDENCE.md). No maintenance savings or upstream interest established. A4 pilot/external feasibility still pending at packet creation; review acceptance stays open.

## Required reading and short source review

1. [Contract](INTERFACE.md), [candidate](../review/candidate.patch), [A3 boundary audit](A3_BOUNDARIES.md).
2. Inspect the two pinned Rust implementation files, selected Item MIR dispatch, optional list and shared conversion. The source blobs and compiler pins are in [REPRODUCIBILITY.md](REPRODUCIBILITY.md).
3. Inspect the actual Kani migration at [fe330df9/integration/migrate.py](https://github.com/fraware/rust-semantic-interfaces/blob/fe330df93cc20e9446a760fe2904aad39385efaa/integration/migrate.py). Verify precisely which extraction is removed and which internal traversal, type flags, substitution and availability remain.
4. Understand the invalid inference rejected by E4, the initial extra 18 conservative skips, the initial A2 parser failure and A3 pin-insensitive prediction failure. See [EXPERIMENTS.md](EXPERIMENTS.md). Review original logs rather than only summarized success.

## Tier 1: offline evidence and source audit

Clone the private reference branch with your normal authenticated Git access. No credential supplied by this packet. Record exact checked-out commit and clean status. From repository root (Python 3.10+ and Git; no compiler build, no network for these commands after clone):

```bash
git rev-parse HEAD
git status --porcelain
python3 evidence/verify.py
python3 evidence/audit_sources.py
python3 evidence/audit_observations.py
python3 evidence/audit_gates.py
```

All commands are read-only with respect to original archive members. Last command checks selected raw A1 named native tests, A2 stock-control logs, A3 item records and E0080 diagnostic controls. It does not recompute compiler values; original passing assertions are evidence for the differential comparison. Require all commands exit 0, retain outputs and exceptions. If a link or digest fails, stop and investigate. The reference source audit covers the original source inventory, not every new file in the repo.

## Tier 2: fresh compiler and downstream reproduction

Use a disposable Linux x86_64 environment or your own private CI runner with sufficient disk/memory/network. Use separate clean worktrees at the exact revisions below; do not silently substitute today's nightly or branch tip. Read workflow commands and script contents before running. Some scripts download dependencies and set up tools; bootstrap script removes preinstalled SDKs and is **only** for disposable hosted runners. Do not execute it on your workstation. The stock and boundary scripts clone upstream source, do not modify upstream repos, and expect their exact workflow environment. Existing sysroot Cargo resolution is not fully hermetic.

| Goal | Exact private revision | Workflow / recipe | Expected evidence |
|---|---|---|---|
| A1 native selected regression | [41d9ad60](https://github.com/fraware/rust-semantic-interfaces/tree/41d9ad60752d510ca2c69bb7ea5027495f3b39b9) | e7e.yml, bootstrap/build.sh | 38 selected passes; both private tests named ok; 53 filtered |
| A2 actual verification stock control | [fe330df9](https://github.com/fraware/rust-semantic-interfaces/tree/fe330df93cc20e9446a760fe2904aad39385efaa) | a2.yml, stock-control/build.sh | exact 23 harnesses/9 skips, 22 successes, one expected overflow in all three arms |
| A3 boundary and diagnostic | [13a69698](https://github.com/fraware/rust-semantic-interfaces/tree/13a69698e744ec6f5a38866c6f6e1bc9d5d15038) | a3.yml, boundary-closure/build.sh | opt 0/3 on both pins; native 178/211 vs December 0/216 intrinsic availability; exact E0080/no panic in all three arms |
| E8 abstraction proof | [formal model](../formal/InterfaceContracts.lean) | e8.yml and formal/check_axioms.py | ten named abstract results; audited axiom closure; no Rust implementation guarantee |

A4 pilot at [2d442b59](https://github.com/fraware/rust-semantic-interfaces/tree/2d442b591b8d7e928470da2f60707d9cf907e796) is separately gated by performance interpretation, external workload feasibility and reviewer-agreed budget. Do not run costly repetitions solely to reproduce a favorable timing.

## Human acceptance record (blank intentionally)

Record reviewer name/role or pseudonymous identifier, date, exact Git revision(s), environment, commands, raw outputs/digests, discrepancies and explanations. For each of the following mark passed/failed/not attempted with evidence, not a generic approval:

- Source mechanism and contract understood independently.
- Offline archive/source/observation checks completed.
- Fresh native regression reproduced.
- Fresh three-arm control and negative diagnostic reproduced.
- Availability/partiality boundaries and session validity understood.
- Downstream demand and API ownership/placement confirmed by appropriate human maintainer; reviewer-defined overhead budget and representative workload scope recorded.
- Current Rust/Kani policy eligibility reviewed personally; any required reviewer agreement obtained before public work.

Unknown uncomputed-list reachability, stale handles, conversion trust, scope of upstream checks, performance/maintenance uncertainty and lack of an original scientific theorem remain explicit. A5 closes only with a real human's independent record; automated replay cannot substitute. No merge or public action implied.

## Original artifact references

A1 17121076439; A2 fresh 17118323907; A3 direct 17119816928 / 17120942014; A3 diagnostic 17120955863 / 17120122246. Full SHA-256, Git paths, run/head identities and all negative evidence appear in [evidence manifest](../evidence/manifest.json) and [run inventory](run-inventory.json). Verify against the original archived bytes, not a rewritten report.

## Automated packet validation (not human acceptance)

[Fresh-checkout run 50066883417](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50066883417) passed at 668005ecb1d6b6b3589cd4c8a8597fcc6e5c0d86: 122 original source blobs/modes, 64 relative links, 31 prior local digests, selected historical E1–E8 observations, later A1–A3 raw recorded outcomes. Result artifact 17121309528 SHA-256 d05d495f07b21903edb15c788447b3e1a1e88dba20b4522935698fff8186c61b. Separate archive refresh 50066883455 verified committed archive bytes. A4 six-block fixture evidence now available in [A4_RESULTS.md](A4_RESULTS.md); external feasibility and budget unresolved. Human acceptance record intentionally blank.

External workload update: actual three-arm smallvec control passed and corrected digest-pinned replay confirmed all identities/reasons/results, one targeted classifier skip. See A4_RESULTS.md. This strengthens selected workload fidelity, does not close performance acceptance or human reproduction. A5 record stays blank.
