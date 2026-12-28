# Project charter

## Origin and intent

The starting point was Jynn Nelson's December 2026 series: [open source as gifts and transactions](https://jyn.dev/open-source-projects-are-both-gifts-and-transactions/), [funding incentives](https://jyn.dev/funding-incentives-for-oss-are-changing/), [interface design](https://jyn.dev/open-source-is-about-interface-design/), and [Rust needs to decentralize](https://jyn.dev/rust-needs-to-decentralize/). The working interpretation is that lowering implementation cost shifts the bottleneck toward semantic design, validation, coordination and governance. It motivates toolchain extensibility rather than language fragmentation. The interpretation is a research hypothesis, not a demonstrated causal effect.

**North star:** shared, trustworthy semantic infrastructure enabling independent experimentation and reasoning at lower coupling and maintenance cost. An implementation boundary is not necessarily an extensibility boundary: external composition must preserve the relevant invariants.

Initial ecosystem anchor: [rustc_public #92](https://github.com/rust-lang/rustc_public/issues/92) describes downstream demand for trait-bound reasoning in Kani's automatic harness generation. [Publishing rustc_public](https://goals.rust-lang.org/2026/rustc-public.html) and [first-class analysis roadmap](https://goals.rust-lang.org/2026/roadmap-first-class-code-analysis.html) provide the institutional context. The first implemented accessor addresses a distinct observed internal required-constant dependency in Kani; #92 is not a request for this exact API.

## Research questions

RQ1: Which observations are insufficient for a specified downstream semantic decision? RQ2: What is the smallest useful additional interface subject to availability, composition and cost constraints? RQ3: Does it remove an actual coupling point while preserving tested application outcomes? RQ4: Which principles generalize across reasoning systems and versions? RQ5: Does adoption measurably reduce dependence on internal implementation details or review bottlenecks?

## Scope and outcomes

Primary engineering deliverable: a small reviewable interface and independent downstream reproduction. Primary scientific deliverable: a task-relative semantic contract theory and falsifiable cross-system evaluation. Strategic deliverable: evidence of real independent adoption, not PR volume. Formal specifications as shared constitutional infrastructure, comparison with LLVM/GCC, Lean and verified compilers, and permission-light experiments are motivating directions, not validated findings.

Non-goals: fork the language, replace Rust's solver, guarantee all compilation outcomes from local metadata, remove all Kani internals in one change, claim soundness from tests, or expand the API before downstream/maintainer demand. No claim of scientific novelty until prior art and substantive results have been evaluated.

Success is measured separately: (1) smallest justified contribution; (2) unchanged relevant outcomes against stock control and candidate, with negative controls and coverage; (3) defined performance and compatibility budgets; (4) independent reproduction and maintainer acceptance; (5) actual adoption and reduced internal-dependency/maintenance cost; (6) original scientific result with explicit assumptions and external validity. Do not equate any single level with the others.
