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
