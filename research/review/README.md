# Private E7a human-review packet — not an upstream submission

North star: enable independently developed tools through the smallest useful semantic interface. This is AI-assisted private research, not a Rust PR. Base is the private repository main, not the experimental stack. The candidate.patch is an actual unified diff against two identical source blobs on both compiler pins. It includes provisional documentation for private understanding only.

## Candidate decision

Test only DefId::required_consts() -> Option<Vec<ConstOperand>>, using the selected internal MIR and preserving the trivial-constant exclusion. The public executable-body policy is unchanged. Eager is provisionally favored for simplicity: the locked native library sample demanded 1380/1430 operands (96.5%), maximum observed list 12. Synthetic early-match advantages of lazy iteration remain valid; no claim that eager is faster on real workloads without a same-run comparison. Do not expose both APIs. The iterator's lifetime and session constraints are eliminated from this candidate, though ordinary public handles remain session-bound. Direct cx.tcx guard is provisional; maintainer may prefer bridge encapsulation.

## Evidence and gate

PRs #1,#3–12 preserve private experiments, including failed E4 expectations and E6f availability mismatch. E6h narrowed revision eb9765a4b2d1fd6338b3cf1ff43195a54933d60d matched 499 native roots and 1015 original visits per projection. This branch builds the standalone patched library on both exact compiler pins, boundary-checks trivial constants, absent body, empty and nonempty lists, and compares actual extracted Kani worklist against eager metadata access. Locked real Cargo corpus, original classifier retains internal traversal, substitution and classification. Compare complete projected operands at all original visits. Native roots and positive counts fixed; December counts measured. Timings descriptive warm equal-root, not whole Kani overhead. No full compiler bootstrap, compiletest suite, general equivalence proof or full Kani integration. Artifacts expire; retain evidence separately.

## Human review questions

Is selected placeholder-body metadata meaningful for the intended consumers? Is DefId placement appropriate? Should the bridge own the guard? Should the operation distinguish missing list, trivial constant and missing MIR rather than Option? Is eager sufficient for expected workloads? What compiler UI tests and full bootstrap are needed? Would Kani prefer this scope or another representation?

## Contribution policy gate

Read https://forge.rust-lang.org/policies/llm-usage.html and https://blog.rust-lang.org/inside-rust/2026/08/05/rust-langrust-is-adopting-an-llm-policy/ (checked December 14 2026). Private use is permitted; public LLM-created comments, issue/PR bodies and nontrivial documentation are prohibited, subject to the policy's stated exceptions. Review-intended generated code is restricted to pre-arranged, non-critical, high-quality, well-tested and well-reviewed changes with disclosure. Do not assume this compiler interface is eligible. No reviewer has agreed to review this work. The research author must personally understand and verify the findings, write their own communication and documentation, and either independently author a contribution or obtain a prospective reviewer's agreement and determine eligibility under the policy. No automated upstream posting or merge. This packet is for the user's private evaluation, not text to copy into upstream discussion.
