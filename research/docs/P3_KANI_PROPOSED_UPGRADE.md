# P3 — controlled proposed Kani toolchain transition, four-arm source experiment

**Registered 19 December 2026 after the P1 result. Private observational experiment.**

This experiment tests a known, **unmerged** Kani PR [#5344](https://github.com/model-checking/kani/pull/5344), head e5998cb6b4294dc57ae6c0f9fa95474832b7c632, against the historical original Kani main 9bf41c80c4f6aa222b437f0bcf80d15c632b2867. The proposal moves Kani's root toolchain from Rust nightly 2026-11-23 (rustc 137d1d49458b73b7b85d2c1599d8730886d65e47) to 2026-12-18 (rustc 78147363537551730187a46a130ed2bc2b08a8bd). The proposed Kani resolver file stays byte-identical across the two commits at Git blob f596a18456566af93a404c4fd57d439c5d759a06.

This is **retrospective and already exposed to the proposed changes**, not the prospective first landed transition whose future selection was frozen in NEXT_TRANSITION.md. The new selector remains independent and has selected no landed main change at registration. This experiment must not count as a statistically independent, unseen upgrade validation.

## Four arms

- Base/original: pinned Kani main and its stock November 23 toolchain, no trait lookup refactor.
- Base/public: exactly the same base toolchain and the two-site lookup refactor from P1, with no Rust API addition.
- Proposal/original: pinned proposed Kani head and December 18 toolchain, no trait lookup refactor.
- Proposal/public: identical proposed head and December toolchain, exact same two-site refactor output blob 0595450771393c20568f541505342c825f58dd98.

The base two arms have already been executed and archived as P1 artifact 17306711245 with original ZIP digest sha256:6d9254e8ba9d31fce31a39601814a3e54ca019ce6f29201bcfcc0cda65bd43ef. This ZIP was committed to the private reference evidence archive, and is verified again byte-for-byte before use. The proposal's two arms run fresh, using locked Cargo dependencies, exact Kani submodule and all nightly components defined by the proposed rust-toolchain.toml.

Primary endpoint: exact parity of all **18 named Kani resolver unit-test identities and outcomes across four arms**, reject any missing, renamed, ignored or failing test, and reject any mismatch in the previously archived baseline. Twelve source/output mutation controls, six additional archive mutation controls, or exact counts as actually executed must be reported separately.

No test is chosen based on its result. No expanded Kani oracle, CBMC semantic comparison or labor estimate is claimed. Kani PR #5344 changes multiple internal APIs outside the resolver; a successful migration cannot establish net maintenance savings. The earlier #5344 analysis recorded zero direct extraction repairs in the proposed source diff. The two-source-refactor remains same before and after the upgrade, so any observed outcome is limited to tested compatibility of the *existing* public trait lookup.

## Failure criteria and future work

If the stock proposed Kani compiler fails to build, the build environment and actual upstream PR checks must be distinguished from a refactor failure. If its existing resolver tests change, report the baseline delta before attempting attribution. If the modified proposed arm fails but stock succeeds, isolate the dependency, record exact diagnostics and do not rewrite the frozen task post hoc. Missing archived baseline or mismatched digest invalidates the four-arm endpoint.

Kani maintainers have not accepted this interface or experimental patch. No submission, external outreach or main-branch change is authorized by this private AI-assisted workflow. The live future first landed channel event must be selected by the pre-registered selector on complete upstream main history, not cherry-picked from this proposal.


## Execution result — 19 December 2026

**Passed.** Private [run 50494820318](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50494820318), controlled source [6816aebc29696d5429fb3b28b29c13334082e18f](https://github.com/fraware/rust-semantic-interfaces/commit/6816aebc29696d5429fb3b28b29c13334082e18f), job 155805165200. Seven exact-source transform controls, five named-outcome controls and six archived-cross-pin comparison controls passed. The pinned Kani proposal's resolver blob was f596a18456566af93a404c4fd57d439c5d759a06, and the same two-site refactor generated 0595450771393c20568f541505342c825f58dd98. Original and migrated proposal arms compiled and each passed 18 named resolver unit tests. The archived November original/migrated arms were independently SHA-256 verified and parsed; exact name/status parity held across **all four arms, 72 named test outcomes in total**. These outcomes are correlated repeated tests of the same suite.

One new evidence ZIP was uploaded: artifact 17312940269, GitHub-advertised SHA-256 db96587992e0b1a66634071b5891e0c3f40ecf2f4836d1942cf7c384ee176986, 7,387 bytes. At documentation time, its bytes had not yet been incorporated into the durable Git archive. The baseline archived ZIP digest was independently verified from its exact bytes by the cross-pin script.

**Interpretation:** observed compatibility of the narrowly modified Kani resolver on both historical and proposed toolchains; original Kani CI and public client code paths remain largely privileged. The proposal is unmerged. Direct extraction repairs avoided in the proposed upstream diff: zero as previously observed. No independently measured developer time or provider maintenance obligation is saved by this evidence alone. The prospective main-branch transition selector stays untriggered.
