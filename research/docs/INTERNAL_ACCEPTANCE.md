# Internal verification ownership and acceptance protocol

**19 December 2026 — Active operating rule.** All independent technical checks and project-level acceptance decisions are conducted by us, the project research team. There is **no obligatory external reviewer gate to finish a private research experiment**. The project still distinguishes actual engineering reproducibility from independent organizational validation, external Rust/Kani adoption and upstream policy eligibility. Never use our own approval as evidence of third-party agreement.

The research objective is the smallest semantically trustworthy public interface that supports independent tool innovation under compiler evolution, for the lowest additional common-system burden.

## Acceptance types and evidence hierarchy

A. **Source/provenance acceptance:** all upstream revisions, Git blobs, compiler toolchain identities, fixture source hashes, original CI artifacts and archive byte digests independently checked. The verifier must fail if expected inputs are missing or changed.

B. **Behavioral acceptance:** a separately implemented, pinned oracle checks actual task behavior, including target identity and both positive and deliberately failing controls. No untested reachability inferred from a passing downstream verification result.

C. **Causal acceptance:** where the claim is that changing a particular helper affects a proof task, the task must execute that helper (runtime evidence) and an explicitly targeted mutation must alter the behavior in the anticipated way. A source diff, rebuild, or successful proof does not by itself establish this.

D. **Evolution acceptance:** matched stock and modified consumers across an actual version transition, with loss of coverage, new provider maintenance, required repair edits and testing costs recorded. Observed compatibility on a proposed upgrade does not equal savings on a landed upgrade.

E. **Formal/research acceptance:** stated quantifiers, assumptions, TCB, counterexamples and exactly what Lean checked. Existing abstract theorems do not prove Rust implementation soundness or novelty.

The same investigator or AI model producing a system and its tests is **not independent human review**. We use distinct implementations, deliberately separate parser/runner code, pinned original evidence, mutation testing, round-trip replay and reproducibility on a fresh machine to achieve *methodological independence*. The project owner determines whether those checks meet our internal standards. An independent third party has not endorsed the results.

## Recorded acceptance statuses

- P0: independent rlib with only public Rust API, narrow source-oracle matching; initial typed-name raw-identifier counterexample recorded.
- P1: exact two-site in-tree Kani source refactor; 18 existing resolver unit tests per original/modified arm passed.
- P2/P4: ten actual positive Kani/CBMC harnesses and one deliberately failing control per source arm under November and proposed December compilers. Verification outcomes reproduced, but **execution of both modified helper functions is an additional P5 causal gate**.
- P3: four-arm 18-unit-test comparison across historic and proposed compiler pins, not proof of avoided developer maintenance work.
- P5: dynamic per-helper call logs and distinct injected faults passed the predeclared CI execution on pinned Kani, including 37 calls per helper and two separate fault arms across two fixed bar-method tests. The original ZIP was independently rechecked in CI 50501522075, including six parser mutation controls; that artifact-level evidence gate is accepted internally for its pinned scope. External peer review is not claimed.
- An independent raw-ZIP verifier, separate from the original P2/P4 checker, is maintained under evidence/trait_e2e_audit.py, with mutation controls.

**Private internal acceptance is a project decision and not an upstream Rust/Kani acceptance.** Rust contribution rules and reviewer agreements apply when deciding to make a public contribution; no generated public messages or patches will be submitted automatically. Our internal validation can finish while upstream submission is deliberately deferred.

Stop/revise criteria: wrong selected item, failed expected negative control, absent causal traces, incorrect version provenance, unreproducible archive, hidden privileged operation, materially changed source, actual provider burden exceeding demonstrated benefit, or scientific claims that outrun their evidence. Failed or negative experiments must be inventoried and retained, not rewritten as passes.


**Internal decision status:** P0–P4 retain their narrowly scoped technical acceptance as recorded. P5's runtime-exposure and fault-sensitivity gate now passes both its own experiment [50500916508](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50500916508) and separate original-byte replay [50501522075](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501522075). This is an objective research check, not a claim that the project owner performed an additional manual source audit. The next unproven concerns are unseen identifier-semantic cases, net cost under landed evolution, and full independent consumer authority. The team owns all such acceptance work; external organizations are not a prerequisite for internal decisions.


**P6 gate:** Not accepted as a verifier-parity result. The preregistered challenge failed in stock Kani before any modified arm, on both pinned toolchains. Accept the negative baseline *observation*, with the original diagnostics and source identity, as evidence motivating a separate root-cause study; do not claim a positive P6 compiler equivalence result. Internal acceptance is a test-specific decision, not a requirement for positive outcomes or outside sign-off.


**P7 internal diagnosis:** Accepted as narrowly explanatory of P6 on two pinned compiler revisions: direct original Kani source trace shows requested raw spelling r#async and actual associated-item path/symbol async, followed by the expected missing-item error. The source probe is diagnostic only; its CI pass does not imply a functioning raw-identifier stub. **P8 is a new, nonblind repair evaluation and must pass its own real proof and negative controls.** All source and outcome judgments remain project-owned and explicitly distinguish unknown semantic coverage and public upstream contribution policy.


**P8 project acceptance status:** The executable repair passed its predeclared six-case Kani/CBMC matrix across corrected original and corrected public source variants, under both pinned compilers, with required false assertions refuted. The original P6 stock baseline failures are unchanged. This establishes a bounded known-case correction and checked cross-variant task behavior. Independent original ZIP reparse and a separate typed-identifier alternative remain open. No external acceptance is necessary for our internal technical decision or claimed.


**P8 archive-level acceptance:** [Independent CI 50504283187](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504283187) successfully reverified original P8 ZIP bytes and each of the 24 real verifier outcomes, including eight deliberately false assertions, with seven negative parser mutation tests. The project internally accepts P8's narrow known-case raw-name correction evidence.

**P9 candidate acceptance:** [CI 50504149062](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504149062) passed complete four-arm selected Kani+CBMC execution: 68 correlated outcomes from the P6/P2 registered cases, 56 successful and 12 deliberate false controls. Its typed-member-name source eliminates the selected lookup's formatted DefId name dependence without new public Rust API surface. Internally designate typed-public as preferred **after two successful independent original-ZIP checks (direct download 50505922712 and durable Git-backed replay 50506073877)**. Full Kani independence, all language semantics, external adoption, actual net repair savings and scientific novelty are not established.


**P9 accepted internally:** The separate read-only verifier rehashed both original ZIPs by immutable IDs and reparsed all 68 selected Kani+CBMC case/arm outcomes including 12 deliberately false checks. Ten mutation controls passed in each of two successful audit modes: direct original source artifact download [50505922712](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50505922712) and committed Git-backed artifact [50506073877](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50506073877). The initial audit script's aggregate-summary parser failure remains recorded as a check implementation error. The technical conclusion approved internally is **typed public member-name lookup equivalence for these fixed tasks**, not general Rust resolver correctness, full independent Kani implementation, maintainer policy, publication or avoided human repair labor. Next gate is a real landed evolution transition or a genuinely new independent downstream task; stop repeated known-case microvariants.


**P10 — explicit native tool fidelity gate:** Project-owned native adapter execution alone is not sufficient to conclude that the reported decision matches the real tool. The kit's evidence verifier checks process files and JSON output; the separate integrations/native_audit.py re-derives decisions from original native Clippy Cargo JSON and Kani CBMC output. Both completed the [Clippy 50527487051](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527487051) and [Kani 50527492746](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527492746) gates; 16 independent parser controls passed [50527522054](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527522054). The two CI experiments are on previously selected compiler revisions and are internally accepted for exact semantic behavior only. External adoption and actual savings have not been established.


**Final P10 internal acceptance:** The canonical source and its permanent CI configuration passed all five checks documented in [NOW](NOW.md). Clippy native results and Kani proof outcomes were independently interpreted from original logs by an additional project-owned auditor, in addition to the kit's separate report verifier. The Kani corpus includes two deliberately FAILED proofs that were correctly classified as expected semantic observations. This is acceptance only for the 19 December 2026 pinned source and case scope, not maintainer endorsement, net maintenance saving or broad semantic correctness.
