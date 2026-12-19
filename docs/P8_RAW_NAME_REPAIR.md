# P8 — bounded Kani raw-identifier correction after a failed baseline

**Registered 19 December 2026 after P7 demonstrated the requested/candidate mismatch. Internal project-owned evidence and acceptance.** This is a **post hoc repair of an observed failure**, not a held-out test or an upstream submission.

## Hypothesis and source evidence

The original pinned Kani resolver compared the queried member name with the final component of the compiler definition path. The earlier, unchanged P6 test showed Kani failing to resolve a stub target spelled r#async. P7 runtime traces directly recorded that the requested spelling was r#async while the declared member path and compiler symbol were Alpha::async / async (and likewise for Beta) on both the Nov23 and proposed Dec18 Kani compiler pins. Source-level negative controls and exact P7 execution are retained.

A Rust raw identifier with spelling r#keyword refers to the same semantic identifier whose compiler symbol is keyword. The proposed consumer-side correction preserves every exact match while allowing the requested raw spelling to match a candidate string containing the unescaped symbol (or the same raw spelling). It introduces **zero rustc_public API changes**.

The correction adds a small shared name-spelling predicate to the Kani resolver file and uses it in the existing internal name matcher. In the public-interface version it also uses the same predicate for the public member-name comparison. Keep this matching policy identical, not two subtly distinct handwritten algorithms.

## Frozen study design

The source is pinned to one of two exact Kani revisions: Kani main 9bf41c80c4f6aa222b437f0bcf80d15c632b2867 on Rust nightly 2026-11-23 137d1d49458b73b7b85d2c1599d8730886d65e47, or proposed unmerged Kani #5344 at e5998cb6b4294dc57ae6c0f9fa95474832b7c632 on Rust nightly 2026-12-18 78147363537551730187a46a130ed2bc2b08a8bd. Both initial resolver source blobs are f596a18456566af93a404c4fd57d439c5d759a06. A source transformation derives both arms from the identical pinned original blob, with exact guards and no modifications outside the single resolver file.

- **Arm A: original Kani + raw-name fix.** The original direct internal trait lookup now recognizes raw identifier spelling.
- **Arm B: P1 public-interface Kani + identical raw-name fix.** Both helper integrations are refactored as in P1, with the same spelling predicate. The legacy wrapper still converts only the final selected item back to an internal DefId.

The original unmodified Kani baseline failure is pre-existing documented evidence from P6 and P7, not silently counted as an arm passing this repaired test. Compilation and all toolchain dependencies are controlled within each arm: Kani's own build-dev, exact Git source, locked direct dependencies, pinned Charon and CBMC 6.11.0.

**All six originally registered P6 tasks and expected outcomes remain unchanged** in fixture trait-lookup/p6_fixture.rs, exact Git blob 1ad792a08d941ed28dc18abe0765eafbc3d5404d:

1. raw_alpha_only (success): stubbing Alpha r#async does not alter Beta r#async.
2. raw_beta_only (success): symmetric selection.
3. unicode_only (success): stubbing a Unicode-named method preserves other methods.
4. untouched_items (success): no-stub paths and associated type/constant retain their values.
5. wrong_target_leak (intentional verification failure): Alpha's stub must not leak into Beta's function.
6. false_original_implementation (intentional verification failure): stubbing Alpha must replace its original return value.

For each fixed task, demand an exact selected harness, an actual individual property status, and a final successful or failed CBMC verdict matching its preregistered expectation. Reject compiler crashes or a nonzero exit without actual FAILED verification, reject missing or skipped cases, and require distinct compiler executable hashes. The unit test suite must reject malformed or duplicate source transform anchors, wrong source variants and changed expectations.

## Interpretation and stop rule

If both corrected arms pass all six proof obligations per pin, this validates a bounded Kani-side correction of the observed raw-identifier failure and behavioral agreement of direct-internal versus public-based selection under the same correction. It does **not** make P6 retroactively pass, establish a previously unseen generalization, prove soundness of Kani's entire resolver, or demonstrate saved maintenance work. An unexpected baseline or corrected-arm failure is separately reported in the original logs and archived. No self-selected subset replaces the frozen six cases.

Internal project acceptance is based on the recorded source, actual compiler and CBMC executions, independent checks of raw observations and adverse controls. Rust and Kani upstream policies remain outside private technical acceptance; no public contribution is automatically authorized.
