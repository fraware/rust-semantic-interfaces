# Rust semantic interfaces

Which compiler observations does an independent Rust tool need to preserve its decisions across upgrades?

Suppose an analyzer resolves a method call to the same trait on two versions of Rust. The result is stable. Is it correct? To answer that question we need an independent expectation for the call.

This repository studies how to express those expectations, identify changes in tool behavior and preserve enough evidence for another researcher to check the result. The original interface question grew out of [rustc_public #92](https://github.com/rust-lang/rustc_public/issues/92).

## Start with the Compatibility Kit

[Read the quickstart](https://github.com/fraware/rust-semantic-interfaces/blob/review/public-readiness/release/README.md) · [Inspect the release checks](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52291524498) · [Review the research record](https://github.com/fraware/rust-semantic-interfaces/blob/review/public-readiness/docs/NOW.md)

The default branch indexes the project. From a clone, extract the standalone candidate into a fresh directory. This leaves your working tree on its current branch.

```sh
git fetch origin review/public-readiness
work=$(mktemp -d)
git archive FETCH_HEAD release compatkit | tar -x -C "$work"
python3 "$work/release/export.py" "$work/kit.zip"
python3 -m zipfile -e "$work/kit.zip" "$work/kit"
cd "$work/kit"
python3 -m compatkit --help
```

The exported kit carries its own MIT license, citation, examples, tests and CI workflow. Its license covers the standalone distribution. The wider research archive remains private.

## What a passing experiment means

The [enum layout study](https://github.com/fraware/rust-semantic-interfaces/tree/e6192a5238b88d4685adf43fcb9633d1e8fb0c95/evolution/p31) compares three small programs under native execution and Kani. The second program deliberately asserts something false. A verifier that accepts it disagrees with the reference execution.

| Probe | Native Rust on both pins | Earlier Kani | Later Kani |
| --- | --- | --- | --- |
| Read the second array element | Pass | Verification failed | Verified |
| Assert the third element is nonempty | Assertion failed | Verified | Verification failed |
| Round-trip an initialized enum | Pass | Compiler panic | Verified |

[Reproduction logs and artifacts](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52290954908) record the same source digest for each paired probe. Each Kani revision uses its own pinned compiler. The comparison measures the two toolchain combinations. It does not isolate a causal change in Kani or establish general soundness. A green workflow means the observed outcomes matched the historical expectations, including the earlier panic.

## Research contributions

Useful cases isolate one decision, explain the expected answer and include a deliberate negative control. Record the compiler and tool commits, source inputs and first differing observation. Review logs for private data before sharing.

Research changes go through separate review branches. Merges and upstream submissions need human review and compliance with the target project's contribution policy.
