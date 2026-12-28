# Private human review and external-demand gate

**Current rule (19 December 2026):** The project itself performs and accepts its private technical research. Entries below concerning Kani and rustc_public owners are *optional external submission/adoption questions*, not prerequisites for concluding internally reproduced experiments. Do not label our methodological cross-checks independent human review. See [internal acceptance](INTERNAL_ACCEPTANCE.md) and [causal P5 gate](https://github.com/fraware/rust-semantic-interfaces/blob/review/p5-resolver-causal-coverage/docs/P5_CAUSAL_EXPOSURE.md). All upstream submissions still depend on upstream policy and authorization.

**Status 19 December 2026:** intentionally incomplete. This is a private review checklist, **not** an AI-authored public outreach message, reviewer request, PR description or evidence that anyone has agreed.

## Two independently necessary perspectives

**Consumer (active Kani developer or another actual tool builder):** What exact analysis or verification behavior is currently blocked by a missing semantic operation? Give one reproducible call site, input class, error or unsafe workaround. Identify the desired behavior and negative cases, whether the existing public visitor/driver covers it, required context, support for an unresolved/unknown response, and the compatibility performance budget. Which version-change repairs have actually consumed developer effort? Distinguish extraction from traversal, generic instantiation and execution authority.

**Provider (relevant rustc_public interface owner):** Is the information a stable user-facing *semantic fact* or an implementation-specific MIR artifact? Is it consistent with the accepted crates.io and driver roadmap? Who can maintain availability and session lifetime contracts? Is a narrower predicate or existing visitor the appropriate interface? What regressions and versioned compatibility tests would justify inclusion? Who accepts ongoing maintenance responsibility, and under which project contribution policy?

## Review record (human-supplied; do not auto-populate)

| Requirement | Human evidence |
|---|---|
| Consumer name or role, date and independent use case | _Pending_ |
| Reproducing task and baseline internal dependency | _Pending_ |
| Existing-public-API-only alternative attempted | _Pending_ |
| Provider-side owner and scope decision | _Pending_ |
| Exact additional typed contract, if justified | _Pending_ |
| Session, availability, version and error semantics | _Pending_ |
| Acceptable overhead and precision/coverage budget | _Pending_ |
| Independent clean-source/core-test reproduction | _Pending_ |
| Rust/Kani contribution policy and prior reviewer agreement | _Pending_ |
| Human decision: proceed, narrow, redirect, or stop | _Pending_ |

## Evidence packet for reviewers to inspect personally

Start with [the private trait-name semantic decision packet](TRAIT_LOOKUP_REVIEW_PACKET.md), [P2 Kani/CBMC verification](P2_KANI_E2E.md), [P4 proposed-compiler Kani/CBMC verification](P4_KANI_E2E_PROPOSAL.md), [P3 four-arm compiler unit-test comparison](P3_KANI_PROPOSED_UPGRADE.md), [the executed P1 Kani integration](P1_KANI_INTEGRATION.md), [the executed P0 lookup](P0_TRAIT_LOOKUP.md), [charter](CHARTER.md), [active strategy](ROADMAP_2027.md), [candidate](../review/candidate.patch), [contract](INTERFACE.md), [boundary evidence](A3_BOUNDARIES.md), [complete cost pilot](A4_COMPLETE_RESULTS.md), [restricted public algorithms](RESTRICTED_CONSUMERS.md), [inline-kind alternative](INLINE_CONST_SEMANTICS.md), [Kani upgrade negative result](UPGRADE_CASE_5344.md), [reproduction packet](A5_REPRODUCTION.md), [governance](REVIEW.md). The verification toolchain is not self-validating; reviewers must inspect the original source and claims themselves.

### Decision discipline

The human owner should independently review the applicable Rust LLM policy and current Kani rules. Private AI-generated text must **not** be pasted into public Rust discussion or treated as a reviewer submission. Do not send the current private code upstream merely because CI passed. If the owner/reviewer says that existing APIs suffice or that the interface introduces unjustified semantic obligations, stop that interface proposal and preserve the negative finding.

Until this record has independent human entries, S1 adoption demand and S4 human acceptance in [strategy v2](ROADMAP_2027.md) remain open.
