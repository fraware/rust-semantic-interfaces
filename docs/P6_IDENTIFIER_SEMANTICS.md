# P6 — adversarial raw identifier and namespace challenge

Private experiment registered 19 December 2026 before running either Kani/CBMC arm. This is a new researcher-designed corpus, not an upstream regression or statistically representative sample. It directly tests a previously observed weakness: typed associated-item names normalize raw-identifier spelling, whereas the old Kani lookup and the current public-definition-name implementation retain r# spelling. It is an independent semantic *test design* within our project, not third-party endorsement.

## Provider and clients

Each of two pinned Kani source revisions is evaluated with its corresponding compiler: Kani main 9bf41c80c4f6aa222b437f0bcf80d15c632b2867 and Rust nightly-2026-11-23 137d1d49458b73b7b85d2c1599d8730886d65e47; proposed unmerged Kani #5344 at e5998cb6b4294dc57ae6c0f9fa95474832b7c632 and Rust nightly-2026-12-18 78147363537551730187a46a130ed2bc2b08a8bd. Each revision has one original Kani resolver arm and one identical two-function P1 public-interface refactor. The Rust compiler and its public API receive no modifications. Proposed December is an observational stress test, not the pre-registered future landed event.

The exact adversarial fixture is trait-lookup/p6_fixture.rs, Git blob 1ad792a08d941ed28dc18abe0765eafbc3d5404d. Preserve its bytes and case selection across all four arms.

## Registered positive and negative outcomes per arm

- raw_alpha_only: SUCCESSFUL. Stub one raw-identifier trait method of Alpha; verify the identically named method from Beta retains its original result.
- raw_beta_only: SUCCESSFUL. Symmetric stub for Beta, leaving Alpha unchanged.
- unicode_only: SUCCESSFUL. Stub a Unicode-named trait member and preserve a separate raw method result.
- untouched_items: SUCCESSFUL. Confirm original trait member bodies and named associated type/constant in the absence of a stub.
- wrong_target_leak: FAILED. Deliberately assert that stubbing Alpha's raw method also replaced Beta's same-named method. A leaked stub could turn this false claim into an incorrect success.
- false_original_implementation: FAILED. Deliberately assert Alpha's old raw-method result after Alpha was stubbed. A missing stub could incorrectly pass.

Every negative control is a deliberately false proof obligation, not a compiler crash or expected compilation failure. Require an actual property FAILURE and final FAILED verdict; the positive proofs require exact selected harness, an individual property check with SUCCESS, and a final SUCCESSFUL verdict. Use Kani's exact harness selection to prevent the earlier substring ambiguity. Preserve every selected output.

## Matched evaluation, limitations and stop condition

Both original and refactored Kani compiler variants are built by the pinned Kani build-dev system with the same locked direct Cargo dependency graph, Charon revision and CBMC 6.11.0. Compiler executable SHA-256 values must differ across source arms. Within each pin all six harness outcomes must match their registered predictions and each other. No after-the-fact fixture simplification or selection of only successful names. A baseline unsupported raw-identifier or Unicode case is a baseline limitation, not an effect of the public-interface change. Preserve raw logs and any failure.

If the four-arm experiment succeeds, it supports selected task-relative semantic behavior for two traits with equal raw method spelling, Unicode names and negative wrong-target controls, across the original and proposed compilers. It does not prove complete Rust identifier resolution, stable name formatting guarantees, independent Kani ownership, net maintenance savings or scientific novelty. The project owns internal acceptance and raw replay. External adoption and upstream policy are separate decisions.


## Initial execution and diagnostic retry — 19 December 2026

Initial [run 50501829136](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501829136), source faafdfe2905d57bd3fbaeb32af4bec95f068cca3, failed on **both untouched Kani baseline arms** before reaching either public-interface refactor. The first challenge raw_alpha_only had no selected proof-verdict record in the original harness parser. The P6 runner rejected this absence and preserved raw logs. Original action artifact identities were 17314683844 (November, advertised SHA-256 780934c590e2a52b69d47d972ce6a8641a32dc0c5d6ab6f48184765a8db564e2) and 17315491437 (December proposal, advertised SHA-256 91fc692d271b151f93c1951449271ee2d1c0a9a96dae1d7117d9a45431fc6a5e).

No result about semantic equivalence, Unicode support, Kani name resolution or the refactor follows from this baseline failure. The [diagnostic retry 50502101625](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50502101625), source 934602e6cbdf15f6c00d05345466ac4a6cb44f75, changes only the diagnostic path of the proof-result checker to print the original failed Kani log tail on rejection. The exact fixture Git blob, selection logic, expected proof statuses, compiler pins and Kani source edits are unchanged. Interpret the recorded Kani error before deciding whether an environment-only correction is justified; never discard the failure or silently select a different corpus.


## Confirmed baseline outcome — 19 December 2026

**Both untouched Kani baseline compilers reject qualified raw-identifier method stubs.** The detailed [diagnostic retry 50502101625](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50502101625) failed under both November Kani main and proposed December Kani #5344, after successfully building the stock development binaries. The first challenge raw_alpha_only had no verifier result because Kani emitted four compile-time attribute errors for the frozen fixture. Each error says that it cannot find r#async in the indicated trait for the qualified stub target. The errors occur for Alpha and Beta declarations in the unmodified original source before executing any modified-public-interface arm. The compiler exited with a nonzero error (Kani compiler status 101). The non-ASCII café method was not independently isolated or verified; make no claim about its support based on a compilation aborted due to other attributes.

The same diagnostic class appears in both compiler pins. This is source-grounded evidence of a current Kani name-resolution limitation on the investigator-designed raw-identifier case, not evidence that the P1 public-interface refactor broke a working feature. P0's earlier public and internal name observations for a separate Rust fixture are still task-scoped observations, and their relationship to this Kani failure requires a distinct causal diagnostic.

The retry preserved original artifacts 17315676328 for November (advertised SHA-256 2f3f7f4b9f1f701d9ac57108d2297c3450a813f658fdb7e9ce852d0e24a38da2) and 17315367428 for the proposed December pin (advertised SHA-256 f8182cc98c0e0d1dbc66884ce82255f5d21352c98b36e259b2d64558aa0e8c93). Together with the original first-run artifact identities documented above, all four baseline failure records should be added to the durable evidence inventory. No successful P6 verification outcome has been established. The six pre-registered proof expectations were not changed or selectively filtered.

**Next investigation:** a separately registered source-pinned diagnostic of the actual requested path spelling and the compiler's declared associated-item paths inside Kani's original resolver, followed by a minimal normalization candidate only if the observed mechanism supports it. Keep Kani's existing source unmodified in baseline controls; never present a new exploratory fix as accepted upstream code.
