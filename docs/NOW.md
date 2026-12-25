# Rust semantic interfaces — current project state

**25 December 2026 | Private research reference | Current product: Compatibility Kit v0.1**

## North Star

Make it practical to develop, validate and evolve independent Rust analysis
and verification tools while relying on the smallest soundly specified public
compiler observations and the least additional compiler-maintenance burden.

The immediate product is a local, Python 3.11+ task-relative semantic
compatibility kit. A developer supplies compiler channels, exact expected
semantic decisions, optional source and compiler SHA pins and real tool
commands. The kit runs the commands, preserves original outputs and classifies
semantic regressions, missing capabilities and infrastructure failures. A
separate verifier checks the archived report, and native-tool pilots also
independently reparse their original compiler/verifier diagnostics.

## Current developer workflow

[P29.7](P29_7.md) reproduced a December overflow after a checked
subtraction repair. The generator missed both held-out changes. The next
experiment should test enum binding and observation of returned adapters
on new histories. Preserve full proof runs.

[P29.6](P29_6.md) traced an overflow through three hifitime revisions.
The existing TAI proof passed while a separate Gregorian check exposed
the residual panic. Uncut probes provided no reliable execution savings.
Keep full reruns and explicitly check proof scope.

[P29.5](P29_5.md) evaluated two historical production repairs and a
controlled Kani workload. Selective scheduling reduced proof time in one
reviewed single-call case. Native tests found that fault faster. No automatic
proof reuse or compiler change is approved.

[P29.4](P29_4.md) links individual assertions to production changes.
The historical replay supports diagnostic prioritization. Keep full reruns.
All three matching binaries came from an unchanged module.

[P29.3](P29_3.md) compares constrained generation with the previous sampler
and a targeted Rust input strategy on known proofs. A separate Mudcrab case
exercises a conditional helper. No independent labor savings are established.

[P29.2](P29_2.md) adds bounded typed inputs. Downstream gains were
measured on arrays and mixed scalar draws. Named types and explicit
vector bounds were tested on controls. Inspect missing assertion hits
before interpreting any successful test process.

[P29.1](P29.md) recovered six known source bindings from five development
checkouts. The offline audit compares ordinary and coverage-enabled runs and
keeps unsupported harnesses separate. Observed workspace functions are
candidates for further investigation. Per-assertion causality, savings over
native workflows and generalization to unseen projects remain open.

[P28](P28.md) recovered the P27 witness from the old verification assertions.
Two of four frozen external attempts produced runnable tests. Two remained
unresolved. Later improvements need a fresh sample. Run
`python3 integrations/p28/audit.py` to check the archived outcomes.
The emitter is a research utility outside the installed kit.

[P27](P27.md) found an accepted-prefix mismatch outside the repaired
Logical-DB harness. Inspect the [candidate](../integrations/p27/strict-delete.patch)
as a historical experiment. Run `python3 integrations/p27/audit.py` from
the root to recheck the evidence. The compiler interface stays frozen.
A blinded, independently held maintenance study remains open.

[P26](P26.md) identifies three redundant models after Hifitime narrowed a
proof to TAI. Cobalt demonstrates expected partial reach. The two paired
external tasks tied native Kani. Use [the offline reader](../compatkit/README.md#inspect-kani-model-reach)
to inspect one harness. Keep human maintenance savings and compiler changes
open pending independent evidence.

[P25](P25.md) demonstrated loss of model reach in passing Kani harnesses.
Use [a required native cover](../compatkit/README.md#check-a-kani-model-obligation)
and a production property without the stub. The fixtures are controlled.
No downstream stale proof, verifier unsoundness or maintainer-time saving
has been established. Keep compiler-interface expansion on hold.

[P24](P24.md) discovers external call changes without a method allowlist.
DotSlash and hld kept passing their tests while the original fs2 target
stopped receiving calls. Retain native diagnostics and targeted checks.
Treat the observer as an investigation aid. [Independent human
evaluation](P24_SESSIONS.md) has not yet run.

[P23](P23.md) compares local calls on identical source by declaration,
body and instantiation. It catches intermediate provider changes. Both
targeted native checks and the observer resolved 24/24 revised generated
cases. No human sessions have run. Keep the observer experimental and
use [first-exposure scoring](P23_SESSIONS.md) before any adoption claim.

[P22](P22.md) queries rustc directly on pinned nightlies. Keep Cargo
and Clippy as the default. The private observer joins source to static
selection and generated a working file-lock repair. Equal body paths
can miss a change of instantiated trait. No end-to-end labor saving
has been established.

[P21](P21.md) tested automatic binding on historical Cargo libraries.
Keep automatic edits experimental. Prefer native diagnostics, require
an explicit preservation or migration decision, and validate both versions.

[P20](P20.md) found a real change of method target in ironbarrel
despite 18 passing library tests on each release. Keep native diagnostics
and tests as the default. Use [registered resolution checks](../compatkit/README.md#check-a-registered-method-call)
only when preserving a particular trait matters. No labor saving has been measured.

[P13](P13.md) automates diagnosis and candidate validation for a single
new Clippy edit in a standalone package. The historical repair passed
independent patch application and tests on four releases. The command
added 0.372 s median machine time in the first four-pair comparison.

[P14](P14.md) recorded zero patches in four reduced examples. [P15](P15.md)
recovered those four and validated two of four new cases. Treat diagnosis
as an optional second opinion. Keep both minimum-version builds and behavior
tests. [P16](P16.md) recovered both misses and added matched behavior
tests. The frozen command detected all three observed assertion changes
in four selected examples. One produced no edit. [P17](P17.md) tested three full repositories.
Native Cargo completed two decisions. The frozen kit completed none.
Keep native CI as the default. [P18](P18.md) recovered DataProf's two observed changes
using archived evidence alone. Generated checks exposed seven changes
in eleven reductions, including three historical incidents sharing
one mechanism. Static review flagged every control. [P19](P19.md) reduced known control
alerts from four to one. In four new repositories generated tests added
machine time and found no additional failures over matched Rust tests.
A test-only trait qualification restored two historical revisions across
Rust 1.86, 1.87 and 1.93. No human savings were measured.
No product change to rustc or its public surface was needed.

## Start here

Read [Compatibility Kit installation and report format](../compatkit/README.md)
and [real consumer adapters](../integrations/README.md). For the lowest-cost
existing-tool demonstration, install two pinned Rust nightlies with Clippy,
then run from the project root:

    rustup toolchain install nightly-2026-11-23 --profile minimal -c clippy
    rustup toolchain install nightly-2026-12-18 --profile minimal -c clippy
    python3 -m compatkit check integrations/clippy/compatibility.json --out /tmp/compat-clippy-result
    python3 -m compatkit verify /tmp/compat-clippy-result
    python3 integrations/native_audit.py clippy /tmp/compat-clippy-result

The [Clippy adapter](../integrations/clippy/README.md) also accepts an arbitrary
existing Cargo.toml path and a Clippy lint identifier. It runs actual Cargo
Clippy, counts distinct source findings across target compilations and records
the native Cargo JSON evidence. It is not a replacement for Clippy.

The more substantial [Kani adapter](../integrations/kani/README.md) builds
stock Kani from pinned upstream source and runs actual CBMC proof harnesses
through the same kit protocol. It needs Rust compiler-development components
and Kani's own CBMC installer. Use an authorized isolated environment.

## Verified technical evidence

| Gate | Exact result | Source |
|---|---|---|
| Compatibility Kit core | 46 adversarial/unit tests; stable and two-pinned-nightly Rust smoke; installable CLI | [canonical CI 50528098859](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098859) |
| Clippy native adapter | 19 parser and selector controls; 4/4 real lint case/arm decisions | [canonical CI 50528098855](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098855) |
| Clippy native mutation | 2 real semantic_regression classifications; 2 unchanged controls correctly passing | [same Clippy CI](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098855) |
| Stock Kani + CBMC | 12 native parser controls; 14/14 registered proof outcomes, 12 successful and 2 intentionally refuted | [canonical CI 50528098865](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098865) |
| Independent native evidence | 16 source/proof/diagnostic parser controls; native Clippy and Kani logs independently reinterpreted in their respective runs | [canonical CI 50528098862](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098862) |

All selected native outcomes used **two distinct pinned Rust compiler
revisions**. The December Kani source is an already examined **unmerged**
proposal, not the prospectively selected first landed toolchain transition.
All checks and private acceptance are performed inside this project.

The prior P0–P9 research established a task-scoped typed public
associated-item observation, identified a raw-identifier mismatch in stock
Kani, and validated a bounded Kani-side correction. It did **not** prove
all Rust name resolution or a compiler soundness theorem. Historical
decisions, original failed attempts and original CI artifacts stay
versioned in the [research record](STATUS.md).

## Measured limits and costs

- Zero new Rust provider API methods.
- Clippy consumer adapter: 193 physical Python source lines including opt-in registry checks.
- Kani build plus verifier adapters: 269 physical Python source lines.
- Kani has substantial source-build and CBMC installation requirements.
- No external maintainer adoption or independent organization endorsement
  has occurred. No net developer-time or maintenance-cost savings have been
  measured. The task oracles, selected cases and internal acceptance are ours.
- An original artifact SHA-256 and independently parsed tool output establish
  a bounded observation record, not source authenticity under deliberate
  whole-bundle rewriting or global semantic correctness.

## Downstream comparison and next decision

[P11 on rustc-hash](P11_DOWNSTREAM.md) matched four direct Clippy observations
and detected the deliberate source edit on both pins. Native replay now
reports source locations. No compiler-induced change or labor saving was
established. 

[P12](P12_RESULTS.md) reproduced a real downstream Rust 1.86 failure and
a Clippy 1.89 to 1.90 diagnostic change. Use --require-lint for registry
evidence. Retain native warnings-as-errors and minimum-version CI.
[First-exposure evaluation](P12_TRIAL.md) is prepared. No participant
data or end-to-end labor estimate exists. The P12 pilot measures diagnosis
alone. The [P28 decision](P28.md) retains the compiler freeze and prioritizes independently evaluated obligation generation.

**Stop if the kit adds more maintenance burden than useful diagnostic value.**
Only expand shared compiler APIs after demonstrating an otherwise unsolvable
consumer-side semantic distinction. Retain the [first landed transition
protocol](NEXT_TRANSITION.md) for a genuinely observed, sequential upstream
version change; never manufacture a positive maintenance-saving claim from
the known Kani proposal.

## Project rules

No outside reviewer or maintainer is needed to accept our private technical
tests. Upstream Rust/Kani adoption and publishing/distribution permissions
are separate decisions. The private main branch and frozen 23-line compiler
accessor remain untouched. No public submissions or maintainer outreach have
been made by this work.
