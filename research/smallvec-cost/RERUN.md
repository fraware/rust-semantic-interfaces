# A4 fresh complete representative campaign

Frozen before execution on 19 December 2026.

## Purpose

The first representative Smallvec campaign at `08a977a05416cab430ca22384edd3d583bb012a6` yielded five complete blocks. Block 2 terminated while its experiment step was still reported in progress; the unconditional artifact step never ran, and later log retrieval returned `404 BlobNotFound`. The cause is unresolved. The 60-minute job ceiling is a plausible infrastructure explanation, not an established diagnosis.

This campaign is a fresh six-block repetition. It does not repair, replace, or pool with the first attempt.

## Frozen amendment

Only campaign infrastructure changes:

- branch trigger: `review/a4-smallvec-cost-complete`;
- job ceiling: 60 to 90 minutes;
- experiment-step ceiling: 82 minutes, reserving job time for unconditional evidence upload;
- preflight records and checks the exact Git blobs of all experimental scripts and the unchanged candidate;
- artifact names identify this campaign.

The application timeout remains 180 seconds. Compiler, Kani, Charon, CBMC, Smallvec source and lock, feature set, stock oracle, three arms, six arm-order permutations, concurrency, build procedure, cold/warmup/warm phases, semantic checker, measurements, estimands, bootstrap seed, and candidate source remain unchanged.

## Decision rule

All six fresh blocks must complete and match the frozen stock outcomes. No old block enters the new estimand. No selective retry, block substitution, silent exclusion, or aggregate estimate follows an incomplete or semantically discordant campaign. Any incomplete campaign yields raw evidence only.

A complete campaign supports descriptive matched estimates for this pinned Smallvec workload. It does not establish equivalence, acceptable overhead, ecosystem-wide performance, maintenance benefit, upstream suitability, or reviewer acceptance. No reviewer-agreed numeric budget exists.

Campaign launch commit: the protocol above is frozen; this line creates the push event that starts the six-block workflow.
