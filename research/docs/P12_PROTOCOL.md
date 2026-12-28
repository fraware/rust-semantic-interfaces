# P12 | Historical Clippy and minimum Rust version conflict

Frozen prior to the first replay on 21 December 2026. Retrospective case
selection. The team knows the historical answer.

## Independent expectations

The [downstream repair](https://github.com/sipemu/anofox-regression/commit/19778ac598607fba7cfcfefa0cea3417e23ca5c0)
reports E0658 on Rust 1.86 and describes a separate dependency problem.
Use the complete median_in_place function from src/solvers/ransac.rs in
[0.5.6](https://github.com/sipemu/anofox-regression/blob/f9d6acbd4f6378c09c8182be24a90790f7ce523a/src/solvers/ransac.rs#L246-L254)
and [0.5.7](https://github.com/sipemu/anofox-regression/blob/19778ac598607fba7cfcfefa0cea3417e23ca5c0/src/solvers/ransac.rs#L246-L256).
Keep each function intact in a minimal library. Check 0.5.6 for E0658 on
1.86 at the parity test and success on 1.87. Expect the repair to compile
on both. Scope excludes the full workspace, other solver and Emscripten.

For the diagnostic transition remove only the scoped allow from the repaired
function. This derived source is identical across compilers. Keep the intact
repair as control. The lint registry in
[1.89](https://github.com/rust-lang/rust/blob/1.89.0/src/tools/clippy/clippy_lints/src/declared_lints.rs)
lacks the entry present in [1.90](https://github.com/rust-lang/rust/blob/1.90.0/src/tools/clippy/clippy_lints/src/declared_lints.rs).
Use these registries and runtime observations over the lint's version annotation.
The [upstream UI test](https://github.com/rust-lang/rust/blob/1.90.0/src/tools/clippy/tests/ui/manual_is_multiple_of.rs)
distinguishes minimum Rust versions 1.86 and 1.87. Expect one finding
at the derived parity check on 1.90, zero on the intact repair. A third
control declares rust-version 1.86 on the derived source and expects zero.
On 1.89 expect no emitted target diagnostics and no registered target lint.
Never interpret that absence as successful enforcement.

## Comparison

Run native Cargo Clippy with warnings denied and the kit on the three inputs
under both pins. Denying all warnings avoids naming an unknown lint on the
old release. Preserve all unrelated diagnostics. Check the actual suggestion
against Rust 1.86. Compare correct identification of file, line, lint, version
boundary and repair. Report any evidence contributed by the experiment script
separately from capability built into the kit. Use fresh target directories
and alternate order over four paired runs. Time native commands versus kit
check, core verify and native replay. Report raw timings and paired differences.
Host timings measure process latency only.

## Human outcome

Primary outcome is time from first viewing a failure to a correct diagnosis
and validated repair. A credible estimate needs maintainers unfamiliar with
the answer, randomized first exposure to native or kit evidence, equal access
to source and tests, and an independent correctness rubric. Include setup,
wrong attempts and timeouts. Avoid showing the same answer to the same person
twice. The authors and the present session have seen the repair. CI timings,
agent work, source line counts and commit timestamps do not measure human work.
No external contact or third-party study is authorized here.
