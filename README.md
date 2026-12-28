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
git show origin/archive/research:branches.tsv > /tmp/rust-branches.tsv
rev=$(awk '$1 == "review/p30-evolution" {print $2}' /tmp/rust-branches.tsv)
git worktree add --detach ../rust-p30 "$rev"
```

A closed research draft records a historical experiment. Archival preservation does not certify its result or indicate upstream acceptance.
