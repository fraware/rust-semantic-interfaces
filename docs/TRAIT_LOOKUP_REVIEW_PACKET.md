# Private decision packet: minimal trait-name semantics for Kani

**19 December 2026 · Research evidence, not an upstream contribution or outreach draft.**

## Decision being tested

[Existing Kani issue #4252](https://github.com/model-checking/kani/issues/4252) identifies mixed public/internal path resolution and a duplicate trait-member lookup. The private intervention replaces only the two trait-associated-item selection functions using **existing** rustc_public APIs. The compiler provider receives zero additional public operations. This is a more direct test of the project's north star than creating another compiler accessor before confirming demand.

A source-grounded need is distinct from an explicitly confirmed owner requirement. The Kani issue remains open and contains no maintainer response to this project. The authors of this private experiment do not have a pre-arranged review or an approved proposal. Preserve that boundary.

## The exact observation contract

Fix a valid compiler session σ, a public trait declaration t in that session and a path-segment spelling s supplied by a caller. Let Aσ(t) be the sequence of associated items exposed by TraitDef::associated_items().

Only public items with an explicitly declared member name (a function, named constant or ordinary associated type) are eligible. Let Nσ(a) be the *last component* of the public, fully qualified DefId::name() for an eligible item a. Define Mσ(t,s) = { a in Aσ(t) | Nσ(a) = s }. The restricted consumer returns:

- Missing if M is empty.
- Found(a) if exactly one candidate matches.
- Ambiguous(M) if more than one candidate matches; no list-order tie-breaking.

The P1 source integration performs the first-match operation needed to reproduce pinned Kani source behavior, converting back to a compiler-internal DefId only after choosing an item. The P0 prototype's explicit ambiguity contract is stronger than the old first-match predicate and is not proven interchangeable for all possible trait definitions.

**Critical negative finding:** AssocKind's typed name field normalizes the source identifier spelled as r#async to async in the pinned P0 experiment. Kani's existing internal def-path matcher preserves r#async and distinguishes those two query spellings. Therefore typed associated-item names alone change this task's historical behavior. Public DefId::name() retains the spelling in those selected cases, at the cost of depending on formatting that has not been accepted as a long-term stable contract.

**Ownership and identity:** An external Iterator trait was publicly reported under the displayed path std::iter::Iterator even though the public owning crate was core. An item's printed path is not a reliable ownership API. Internal and public DefIds are session-relative; identity equality is checked only inside each compilation. No cross-version stable identifier is assumed.

## Evidence ladder

| Level | Result and precise scope |
|---|---|
| P0: independent component | Separate rlib linked only to stock rustc_public; 70/70 name/absence outcomes per compiler pin across five selected traits, one external; two typed-name-only disagreements per pin. |
| P1: actual Kani caller integration | Exact two-site patch at Kani 9bf41c8; both original and revised compiler builds passed 18 existing named resolver unit tests; zero new Rust provider API. |
| P2: actual Kani verifier | November 23 pinned Rust + Kani/CBMC; ten pre-existing positive harnesses passed per arm; a disclosed deliberately incorrect assertion was refuted per arm. Eleven verified harness outcomes match across the two source arms; different compiler executable hashes. First attempt's substring-filter ambiguity preserved. |
| P3: compiler proposal evolution | Four archived/new arms over November 23 and proposed December 18 toolchains; all 18 selected named resolver unit-test outcomes matched in each arm, 72 correlated results. The upgrade remains an unmerged PR. |
| P4: proposed compiler, real verifier | [CI 50495136671](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50495136671) passed ten upstream positive Kani/CBMC proof harnesses and one expected failed control on both original and revised proposed-December compiler arms (22 outcomes; 13 mutation controls). These form the December half of 44 task/arm outcomes across two pins. |

Raw source hashes, CI revisions, Git-backed archive identities and limitations are documented in the corresponding P0–P4 experiment records. Compilation and repeated selected tests support engineering compatibility, not a proof of language semantics, complete Kani behavior or compiler soundness.

## Responsibility and unmeasured cost

The restricted client receives an already identified public trait handle; obtaining that handle, parsing Rust paths, choosing trait implementations, monomorphization, error diagnostics and invoking the Kani compiler remain outside the boundary. The integrated P1 Kani module continues using its compiler-internal context and bridge. We removed a per-candidate internal identifier conversion and replaced the legacy direct trait-member enumeration with a public lookup; the total privileged dependency count across Kani has not fallen to zero.

The new provider-facing API count is **zero**. This is the principal minimality result. Neither provider maintenance cost nor consumer maintenance cost, elapsed repair hours, test overhead or interface-performance budget has been measured. The proposed #5344 change contains no direct repair to the old targeted extraction; successful transfer of our patch is not evidence that it saved labor.

## Questions that require independent owners

**Kani domain owner:**
1. Does exact lexical spelling of raw identifiers define the intended contract, or should parsed Rust identifiers be compared semantically after normalization? Which namespace, hygiene, synthetic-item and ambiguity cases must be included?
2. Do the two actual source helpers have independent demand to move to public APIs, given the retained internal conversions and other legacy operations? What is the preferred implementation owner?
3. Which upstream verification regression and error outcome should serve as the acceptance criterion? What remains out of scope, and how should a wrong stub target be detected independent of generic proof success?
4. Which actual compiler upgrades created resolver maintenance repairs and how much reviewer/author effort did they consume? What overhead and precision loss would be acceptable?

**rustc_public owner:**
1. What exactly is the contractual meaning and versioning policy of DefId::name() compared with AssocKind's typed names? Is source-level raw-ident formatting a supported client dependence?
2. Is an existing public alternative adequate for trait-item lookup? If this task needs better semantics, which smallest producer-owned fact or operation would justify a new maintenance obligation?
3. Which session lifetime, external-crate ownership, synthetic associated-type and error cases are supported by the authoritative public provider? Which compatibility tests would be considered representative?

These are *private human review prompts*, not approved public text. Do not copy AI-created material into public Rust comments, documentation or contribution descriptions.

## Independent stop, proceed or redirect rules

**Stop** the specific upstream change if the consumer owner reports insufficient use, the formatting dependency is unsupported, the result breaks an accepted semantic case, or the provider would bear an unjustified contract obligation. Preserve the negative result.

**Proceed to human-authored integration and review** only after a Kani owner confirms a useful task, its exact semantics and acceptance tests, with the human author personally reproducing the source and proofs. Follow project-specific contribution and LLM disclosure policies before any public message, PR or review request. A private passing workflow is not review consent.

**Redirect** to a different extension bottleneck if existing Rust APIs already answer the important downstream tasks and the remaining maintenance burden resides in driver control, trait resolution, contextual query authority or change coordination. The strategic success metric is useful independent evolution per additional shared-system obligation, not the number of new public methods.

## Open scientific and institutional gates

Independent demand and owner sign-off (S1), complete independently controlled task evolution (beyond this known-trait lookup; S2), measured net maintenance savings on a *landed* change (S3), external reproduction/adoption (S4) and an original generalizable result with prior-art controls (S5) remain separate. The previously frozen future transition selector is untouched. The accepted 2026–27 rustc_public project goal is ecosystem context, not acceptance of this implementation. The Rust Forge LLM policy permits private analysis while constraining LLM-created public contributions and requires prior reviewer arrangements for qualifying experimental LLM-created code.


## Compiler-source naming bridge checked at two exact pins (19 December 2026)

In original Rust 137d1d49458b73b7b85d2c1599d8730886d65e47, [rustc_public_bridge context implementation](https://github.com/rust-lang/rust/blob/137d1d49458b73b7b85d2c1599d8730886d65e47/compiler/rustc_public_bridge/src/context/impls.rs) implements def_name(def_id, false) using with_resolve_crate_name!(with_no_trimmed_paths!(tcx.def_path_str(def_id))), and the public DefId::name() forwards to that query. The same function body is byte-for-byte identical in December Rust 78147363537551730187a46a130ed2bc2b08a8bd although the containing file blobs differ (November blob 1290273f2c408e4ef298b166499a6d7d603c9572; December blob f9b73391a6ee211ab9d1959385d76e2379c4264b). This provides source-level explanation for matching last path components under the two tested compilers; the macro wrappers and formatting remain trusted compiler implementation details. It is not a permanent published name-format compatibility guarantee.


**P8 raw-identifier correction, 19 December 2026:** [CI 50503318826](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50503318826) demonstrated that a small name-spelling adaptation **inside Kani** repairs the frozen P6 raw method stubbing challenge in both the original and P1 public-interface versions on the two pinned compiler revisions (four positive, two intentionally failed Kani+CBMC proofs per variant). The original P6 failure remains an archived negative. This result narrows the primary semantic mismatch to consumer-side raw syntax versus canonical compiler item names. The public-based implementation still uses formatted definition paths, a dependence worth removing via a separate typed-name alternative; additional compiler provider API methods are unsupported by the current evidence. [P8 detailed record](P8_RAW_NAME_REPAIR.md).


**P9 preferred contract (19 December):** The selected trait-associated-item name lookup now has a stronger experimentally validated boundary. A [typed-public](P9_TYPED_ITEM_NAMES.md) implementation canonicalizes the requested r# raw spelling and matches existing public AssocKind member names, excluding unnamed synthetic items, instead of parsing public DefId::name() formatted paths. Four source/compiler arms produced 68 correctly classified Kani/CBMC proof outcomes, including 12 deliberately failed controls. This further limits reliance on provider presentation details and adds no Rust API method. It does not remove other Kani internal dependencies or prove all name resolution. The team owns internal acceptance; public upstream participation is a separate policy decision.


**P9 independent evidence decision:** The project-owned separate auditor passed direct ZIP [50505922712](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50505922712) and Git-backed archive [50506073877](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50506073877) replay of every underlying Kani/CBMC proof record. The selected typed-public boundary is internally accepted, with zero new rustc_public APIs and a narrower dependence on semantic item names. This is not an external maintainer endorsement; the first real landed toolchain transition and actual maintenance-cost benefit are still open.
