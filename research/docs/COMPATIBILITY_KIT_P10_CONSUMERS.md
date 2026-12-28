# P10 — Native Kani and Clippy consumer integrations

**Private research execution, 19 December 2026.**

The project goal is to make independently maintained Rust analysis and
verification tools less expensive to validate and evolve. P0–P9 established a
narrow typed semantic lookup and pinned source outcome checks. Compatibility
Kit v0.1 established a strict task-relative CLI, evidence report, and
independent artifact replay. This P10 tranche tests the **same unchanged
compatkit core** against two existing, independently developed Rust tools.

## Selected users and actual tools

### Clippy — compiler diagnostics, low adoption friction

- Native entry point: `cargo clippy --message-format=json --all-targets`.
- Registered source: two tiny local Cargo crates; one has a known len_zero
  warning and one deliberately does not.
- Corpus: 2 tasks across November 23 and December 18 Rust compiler pins,
  four real Clippy executions per CI campaign.
- Expected semantic fact: whether a clippy::len_zero lint appears, counting
  each distinct source site once, plus its source-site count.
- An intentionally modified variant changes the code pattern and keeps the
  original positive semantic oracle unchanged; the kit **must report
  semantic_regression** on each of the two Rust compilers.
- Toolchain and original native Clippy JSON output are recorded. The adapter
  excludes a malformed or incomplete Cargo JSON build and unexpected errors.
- First registered [CI 50525489097](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525489097)
  failed: the positive lint appeared twice in native logs because --all-targets
  checked both library and test targets. This was a real consumer adapter
  counting error, not a compiler change. The original failure and source are
  preserved.
- After source-location deduplication, [CI 50525915134](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525915134)
  passed the native Clippy test and independent archive replay.
- [CI 50526097550](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50526097550)
  passed the native Clippy run and **fault-injection control**: two genuine
  source mutations were correctly diagnosed as semantic regressions and two
  unchanged controls stayed passing; both the successful and deliberately
  failed compatibility reports were independently replayed.
- Source: [Clippy adapter](../integrations/clippy/README.md).

### Kani — actual formal verification verdicts, nontrivial installation

- Native entry point: pinned stock Kani `scripts/kani` + CBMC 6.11.0,
  Kani's own build-dev and exact pinned Charon submodule.
- Two compiler/source pairs: historical Kani main 9bf41c8 with November 23
  Rust commit 137d1d49; **unmerged**, previously inspected Kani proposal
  e5998cb with December 18 Rust commit 78147363.
- Exact original Kani source fixture Git blobs registered before execution.
  Six selected real upstream proof harnesses are expected SUCCESSFUL and one
  locally mutated false assertion is expected FAILED.
- Native Kani output is parsed independently of the kit's task-relative
  oracle. A failing proof with a genuine failed property remains a meaningful
  semantic observation; a compiler crash, missing harness, vacuous output
  or tool execution failure invalidates the run.
- Source: [Kani adapter](../integrations/kani/README.md).
- Its CI verdict and archived evidence must be separately recorded after
  completion. Prior P2/P4 successes are contextual precedent, **not** a
  substitute for the compatibility-kit end-to-end run.

## User value and cost accountability

Clippy demonstrates that the kit supports **native static-analysis diagnostics**,
including correcting a real ambiguity caused by duplicate target compilation.
Kani tests whether it also supports **native proof outcomes**, keeping
verified/refuted obligations distinct from infrastructure errors.

These two projects are existing Rust tools. The adapters and specific cases
were created by us; this is **not independent third-party maintainer adoption**.
Both previously tested Rust compiler versions were known before this pilot.
In particular, Kani's December proposal is not the first prospective landed
toolchain transition.

The next decision must quantify integration friction: number of adapter source
lines, Rust toolchain components, external backend installs, per-version
build cost, no-op/changed semantic run durations and number of actual user
problems diagnosed that existing tools do not already solve. CI wall time is
observable; human maintenance labor is unknown absent direct measurement.
We should not claim a positive net economic benefit from task repetition.

Acceptance conditions:
1. Genuine native tool invocations with exact compiler identities.
2. Meaningful positive and deliberately negative semantic outcomes.
3. No semantic result inferred from compiler success alone.
4. Original process stdout/stderr and source fingerprints preserved.
5. The kit's independent replay verifies success and intentional failures.
6. All failure/fix iterations retained and scope-limited.

No upstream submissions, outside maintainer contact, changes to main, or
Rust compiler provider API changes are authorized by this private study.


## Executed P10 results — 19 December 2026

**Clippy final passed.** [CI 50526592571](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50526592571) had 19 pass/fail parser and selector tests, installed matching Clippy components for both exact Rust compiler revisions, and executed two native lint tasks on each compiler. The positive example emitted a unique source-level clippy::len_zero warning, and the clean negative emitted none. The unchanged two-version test passed all four case/arm decisions, with native Cargo compiler-message JSON and actual process logs archived. A controlled replacement of input.len() > 0 by !input.is_empty() in the local fixture generated two expected semantic_regression observations and two unchanged passing controls. The kit's read-only audit independently verified both the correct and deliberately failed compatibility reports. The initial false positive count (two target compilations reporting the same source warning) was resolved through package/source-location deduplication. The adapter now supports a caller-supplied Cargo manifest and lint code, including distinct packages with overlapping relative source paths. Original artifact 17325541591, advertised SHA256 d56d5c21f9dd33987020bce2528aa1ac8910407be03dc640c3c6ea71d240d16e.

**Kani final passed.** [CI 50525964334](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525964334) passed 12 adversarial native verifier parser tests and executed 14 real proof cases from original upstream Kani source blobs across the pinned November and previously inspected December proposal compilers. Six selected positive proof harnesses produced SUCCESSFUL verification results per compiler. The seventh registered case was a deliberately false assertion and produced a native FAILED proof with a failed property and nonzero Kani exit in each compiler; the adapter converted that to the truthful semantic observation FAILED and the kit matched its declared oracle. All 14 outcomes were independently replayed using the kit's original-output verifier. The stock Kani builds used Kani's own build-dev, exact compiler and source Git pins, Charon and CBMC 6.11.0. Earlier [CI 50525770580](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525770580) independently succeeded under the first source revision. Original final artifact 17324603502, advertised SHA256 a6c856fa4b7fc635d23e0dee2a96e90907247dfd28dc39c52d55039a897448ea.

**Integration effort proxies.** The Clippy adapter is 168 physical Python lines; the Kani tool-specific builder and verifier wrapper together are 269 physical Python lines, not counting their integration tests and manifests. Actual compiler toolchain installation, building Kani from source and installing its CBMC backend introduce material operating cost. No human implementation time was measured. These pilots do not establish that the Compatibility Kit improves on existing Clippy/Kani CI configurations for an outside maintainer; they establish reproducible native-tool interoperability and a controlled detection mechanism.

**Failure history retained:** 50525489097 and 50525709881 failed the original Clippy expectation because Cargo --all-targets emits the same lint in both library/test compilations. Run 50525899750 failed the parser fixture tests after source-site deduplication required primary spans. Run 50526456173 failed unit fixtures that lacked Cargo package provenance. Run 50526545102 failed after an invalid test string was introduced. These were checker/test implementation failures, subsequently corrected; none is evidence that Rust or Clippy changed its semantic behavior on the two compiler pins. All original run IDs and outcomes are included in the terminal CI run inventory.

**Next value gate:** Test the reusable Clippy adapter on a genuine existing crate selected for a real maintenance question; benchmark the manual analysis versus the kit's trace and compare false alarms and total setup time. For Kani, measure the cost of the custom adapter, Kani builds and CBMC installation against real future landed upgrade repair work. Stop building more self-selected fixture matrices until a real user problem justifies them.
## P10 closure — native-output verification and permanent CI (19 December 2026)

**Two different existing Rust tools share one compatibility contract.** Clippy's reusable adapter now runs any selected Clippy lint on a caller-supplied Cargo manifest, with per-package source-location de-duplication, actual two-version compiler identity verification and a deliberate native-source regression. Kani builds stock, pinned upstream verifier sources and runs seven actual proof harnesses per compiler, including one deliberately refuted proof.

There are now two separate project-owned audit gates:
- The compatibility-kit core verify command independently checks report consistency, source declaration, compiler identity and original consumer logs.
- The [independent native replay module](../integrations/native_audit.py) separately reparses the original Cargo Clippy JSON or Kani+CBMC proof messages **instead of trusting either consumer adapter's JSON output**.

[Clippy final native audit CI 50527487051](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527487051) passed four real semantic decisions, plus a controlled source mutation causing two correctly classified semantic regressions and two unchanged controls; both result bundles passed both auditors. [Kani final native audit CI 50527492746](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527492746) passed all 14 native Kani/CBMC decisions (12 genuine successful proofs, 2 intentionally refuted false assertions), with both auditors passing. [Independent native parser controls 50527522054](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527522054) passed 16 adversarial unit tests. Original artifacts: Clippy 17325552246 (ZIP SHA-256 76da7680964b831d2ce58a9e889f144fc7bd285ea2dc4266f7cb5c3dbc3fbb04) and Kani 17325563704 (SHA-256 a8724318fcf58b705b198e6376b0d534e931848b4e53b2c58a08947cb1584681). Git-backed archive transfer and integrity verification are separate gates.

**Usability and research claim boundary:** This is the first evidence that the same kit supports native diagnostics and formal proof results across two Rust tooling projects. The work remains project-owned and source-case selected; neither upstream maintainer has adopted the kit. The adapters are 168 Clippy and 269 Kani physical lines, reflecting a meaningful integration cost. Actual human savings, false alarms on previously unseen source changes, reduced real-world maintenance coordination and general software correctness remain unproven.

**New acceptance criterion for future work:** Do not call an adapter integration complete on report-JSON replay alone; where the native tool supplies its own result, register and independently check the original native result. [P10 complete evidence](COMPATIBILITY_KIT_P10_CONSUMERS.md). No public submission or main branch modification is authorized.


**Audit architecture caveat:** The native stderr replayer cross-checks adapter statements against original recorded output and its report SHA-256, while the core verifier checks input manifests and CLI outcomes. Neither procedure cryptographically signs artifacts against deliberate wholesale rewriting or creates a new independently executed Rust/Clippy/Kani run. A second native parser is stronger evidence of observed verdict fidelity, not formal soundness.


### Final canonical acceptance — 19 December 2026

The five automatically triggered checks on the canonical private research reference **all passed**, after source promotion:
[kit 50528098859](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098859) (46 unit controls plus compiler and installation jobs);
[Clippy 50528098855](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098855) (19 adapter controls, four native cases, correct detection of two introduced regressions with two unaffected controls, both original-output auditors passed);
[Kani 50528098865](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098865) (12 parser controls and 14 native Kani/CBMC proof results with two deliberately FAILED obligations, both auditors passed);
[native audit 50528098862](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098862) (16 independent mutation controls);
and [archive 50528098949](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098949), completed with all then-listed original artifacts SHA-256 verified.

Canonical Kani source artifact 17326440174 has the provider-advertised ZIP SHA-256 b93ec9067f2417b5322619b7e48a37527d6645de7bd31f7b8c6f85e8c39fbbb4, and canonical Clippy artifact 17325911443 has SHA-256 674deea1fa9655cd08b34daeac736e23aa8ae433ca67952d2658066638696bb8. The kit's original pinned-nightly and stable smoke artifacts are 17325966991 and 17325059401, with previously recorded identities. The final archival transfer and integrity report including these new canonical runs is a separate subsequent gate.

This is working **native-tool interoperability**, not a third-party adoption study or economic impact evaluation. The independent Kani/Clippy native parser verifies the recorded native result, not a proof of Rust compiler or verifier soundness. A one-page current project entry point is [NOW](NOW.md).
