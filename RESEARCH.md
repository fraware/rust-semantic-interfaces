# Research archive

This snapshot preserves the work behind the Rust Semantic Compatibility Kit. The installable distribution and its tests live on [main](https://github.com/fraware/rust-semantic-interfaces). The kit's MIT notice applies to the standalone distribution. Review provenance and licenses separately before redistributing other research material.

## Find an experiment

| Question | Starting point |
| --- | --- |
| What did the earlier experiments establish? | [Research chronology](research/README.md) and [evidence index](research/docs/NOW.md) |
| What happened during compiler migration? | [P30 protocol](research/evolution/p30/PROTOCOL.md) |
| Did Kani and native Rust agree on enum layout? | [Probe](research/evolution/p31/layout.rs) and [paired run](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52290954908) |
| Which branch held a specific draft? | [Original branch, commit and PR number](branches.tsv) |

## Reproduce the original checkout

The integrated research tree starts from `fd365208956e0eca13f7cf7e6125bb3ae3555f2a` and restores 147 additional paths. The Smallvec analysis uses the complete campaign analysis branch. The evolution overview follows the 5344 upgrade. Older variants remain in their exact original commits. Historical workflows are stored under the research directory and are inactive there. The combined directory is a reading copy. Use the original commit for a reproduction.

```sh
git fetch origin archive/research
rev=$(git show origin/archive/research:branches.tsv | awk '$1 == "review/p30-evolution" {print $2}')
git worktree add --detach ../rust-p30 "$rev"
```

Each closed research draft records a historical experiment. Archival preservation does not certify its result or indicate upstream acceptance.

## What a passing experiment means

The [enum layout study](https://github.com/fraware/rust-semantic-interfaces/tree/e6192a5238b88d4685adf43fcb9633d1e8fb0c95/evolution/p31) compares three small programs under native execution and Kani. The second program deliberately asserts something false. A verifier that accepts it disagrees with the reference execution.

| Probe | Native Rust on both pins | Earlier Kani | Later Kani |
| --- | --- | --- | --- |
| Read the second array element | Pass | Verification failed | Verified |
| Assert the third element is nonempty | Assertion failed | Verified | Verification failed |
| Round-trip an initialized enum | Pass | Compiler panic | Verified |

[Reproduction logs and artifacts](https://github.com/fraware/rust-semantic-interfaces/actions/runs/52290954908) record the same source digest for each paired probe. Each Kani revision uses its own pinned compiler. The comparison measures the two toolchain combinations. It does not isolate a causal change in Kani or establish general soundness. A green workflow means the observed outcomes matched the historical expectations, including the earlier panic.

