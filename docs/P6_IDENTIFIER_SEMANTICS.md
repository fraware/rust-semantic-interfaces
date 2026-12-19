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
