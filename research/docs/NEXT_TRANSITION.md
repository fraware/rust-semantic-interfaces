# First landed toolchain transition after the December 19 cutoff

Private registration · 19 December 2026 · [Program v2, Workstream 1](ROADMAP_2027.md)

**Question.** Does the frozen migration remove a real repair obligation when Kani next changes its compiler pin? Freeze the first landed transition regardless of its burden. The study covers the root Rust toolchain channel on Kani main. Compiler changes never consumed by Kani and component-only changes fall outside this endpoint.

## Two clocks

The earlier [consumer protocol](RESTRICTED_CONSUMERS.md#prospective-evolution-protocol--frozen-before-any-new-event-is-selected) keeps its original cutoff and first three qualifying changes. On December 19, GitHub comparisons showed three successive one-commit advances from [6eb6985](https://github.com/model-checking/kani/commit/6eb6985c5ffe44593367a9c84bc0f02882b90b31). The classifier blob was `6ba5c807d586e853891ffd2e1df2332e702c8085` and toolchain blob `864a9691aa2c3f1a51f652bc52c388cdad51edb6` at all four revisions. Each comparison was checked separately to detect changes hidden by later reversions.

| Kani main commit | Changed paths | Reason excluded from the classifier screen |
|---|---:|---|
| [d133cd9](https://github.com/model-checking/kani/commit/d133cd9753ad4e7b55dfe190e714ea21f24bcb46) | 4 | Uninitialized-memory tests only |
| [c824249](https://github.com/model-checking/kani/commit/c824249cc9842ae876ac41e913e79d7994027409) | 3 | Points-to analysis for coroutine calls and two test paths, separate from the generic-precondition visitor |
| [9bf41c8](https://github.com/model-checking/kani/commit/9bf41c80c4f6aa222b437f0bcf80d15c632b2867) | 3 | Virtual dispatch code generation and two test paths |

The **new provider screen** begins exclusively after `9bf41c80c4f6aa222b437f0bcf80d15c632b2867`, channel `nightly-2026-11-23`. Observed main equaled the anchor at registration. Zero later commits available. No future case selected.

1. Record the observed Kani main tip, observation time and full SHA. Walk its first-parent history from the anchor in integration order. Use the complete history, including empty commits, merges and reversions. Inspect the root `rust-toolchain.toml` at each step. Log all candidates through selection, with parent, child, toolchain blob, channel and reason. Missing or malformed pins, non-ancestry and incomplete history interrupt the study. Resolve the gap before proceeding. No skipping failures.
2. Select the **first** adjacent pair with a different channel string. Keep rollbacks, zero-edit bumps, failures, mixed client changes and later reversions. Inspect the effective compiler identities next. A channel alias resolving to the same compiler is an uninformative selected event. No substitution. An unpinned compiler with unrecoverable identity blocks the matched comparison.
3. [#5344](UPGRADE_CASE_5344.md) is already known, including its announced beta plan. If it lands, keep it in sequence and mark prior exposure. Separate the previously inspected changes from any later delta by exact source comparisons. Label an inseparable mixture contaminated. No claim of an unseen replication for a known transition. Selection is prospective, the selected material might already be known.
4. Save the ledger, both parent/child trees or content-addressed references, upstream PR and issue links, compiler revisions, dependency pins, build environment and all attempts before interpreting outcomes. Record source and harness changes separately. Do not select by the presence of a classifier edit.

Run from the private repository using Python 3.11+ and a complete local Kani clone. Capture the fetched upstream main identity and preserve stdout, errors and exit status. The [selector](../evolution/first_transition.py) checks the history supplied to it. Verification of upstream origin and freshness belongs to the operator.

```bash
tip=$(git -C "$KANI" rev-parse refs/remotes/origin/main)
python3 evolution/first_transition.py "$KANI" "$tip"
```

## Predeclared outcome and controls

Freeze [the candidate](../review/candidate.patch) and [the actual migration](../integration/migrate.py) as in the [input manifest](../evolution/transfer_5344_inputs.json). Before the first build, lock exact revisions and commands in a case record. First attempt the same pre-transition Kani source against both compilers. Then evaluate landed client repairs separately. On each side compare stock/original, patched/original and patched/migrated using the [stock protocol](A5_REPRODUCTION.md), same selected autoharness regression and held-separate new upstream regressions. Compare identities, skips, errors, expected failures, unavailable cases and workload coverage within each pin. Explain legitimate version deltas. Preserve a blocked build or missing upstream regression as a limitation. An unmatched baseline cannot establish a saving.

Primary endpoint is whether a reproduced failure attributable to the removed extraction in the old client disappears in its migrated counterpart under matched conditions. Require a targeted repair or reversion control, preserved task outcomes and working patched/original control. Record separately any failures introduced by the provider conversion, the contract tests, the client migration, retained traversal or experimental pin guards. Distinguish a transferred repair from an avoided one. A source change alone establishes neither causation nor elapsed work. Report the cost vector for producer, consumer and testing separately. Human time stays unknown absent independent measurements. No net-benefit claim from a single clean patch application. No replacement case if the result is null or blocked.

The local suite exercises Git fixtures, including a reverted transition, first-parent merges, missing and malformed pins, wrong baseline, reversed and shallow histories, conflicting patches and altered edits. [Commands and scope](TRANSFER_5344.md#reproduction). No monitoring service is scheduled.
