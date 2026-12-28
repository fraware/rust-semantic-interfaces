# E1: source-level trait witnesses

Private AI-assisted research; not an upstream-ready contribution. See [rustc_public #92](https://github.com/rust-lang/rustc_public/issues/92) and [Kani #4706](https://github.com/model-checking/kani/pull/4706).

21 predetermined probe/control pairs: 15 ground trait cases, two associated-type cases, four environment/region boundary cases. Probe/control differ only at the obligation line. These are hypotheses, not measured outcomes until a compiler run produces evidence. The source compiler is a reference observation, not independent semantic ground truth. No rustc_public query is tested here.

Run from this directory:

    python -m unittest -v
    python run.py --emit-only fixtures
    python run.py --expect-commit a27f10be2667d9e20097e243fd5e9c25c6b5c7fe --out results.json

Requires Python 3.9+ and rustc with std on a target supporting pointer-width atomics. Omit --expect-commit only for separately labelled exploratory runs. A report preserves the compiler version, case manifest hash, fixture hashes, raw diagnostics, exit status, and classification. A failed control blocks its corresponding probe. Diagnostic mismatches are investigation targets, not automatically compiler defects.

## Gates

1. Reproduce the source witnesses on a fixed released compiler and separately on the exact target compiler. Do not substitute one for the other. The target commit's existence is confirmed; its rustup distribution availability is not.
2. Preserve raw results before modifying the fixtures. Diagnose unexpected outcomes, including diagnostic spans and compiler infrastructure failures.
3. Audit all public trait reasoning operations at the target revision; establish which actual downstream call site needs the proposed query.
4. Only then specify and prototype a conservative positive-evidence API. Do not claim proof of compiler soundness based on tests.
5. Review the [Rust LLM contribution policy](https://forge.rust-lang.org/policies/llm-usage.html) before any upstream contact. No automatic publication, submission or merge. Human review is required.

The imported Python harness passed 13 local unit tests; Rust was unavailable locally. CI is the first actual compilation experiment. These tests are not a formal verification.
