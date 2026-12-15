# Review, governance and contribution boundaries

Private AI-assisted research. No merge to main, close historical PRs, public submission, public generated discussion, reviewer request, or license grant absent human authorization and applicable policy.

Rust policy: [official LLM usage policy](https://forge.rust-lang.org/policies/llm-usage.html) and [announcement](https://blog.rust-lang.org/inside-rust/2026/08/05/rust-langrust-is-adopting-an-llm-policy/) (previously checked 14–15 Dec 2026; recheck before external action). Private research permitted. Review-intended LLM-created code constrained by eligibility, advance reviewer agreement, non-criticality, quality/test/review, human understanding and disclosure; nontrivial documentation and public contribution descriptions restricted. No reviewer has agreed; candidate eligibility not established. Research owner must personally verify results and author communications; do not copy this private packet upstream. Verify downstream policy independently. No claim that small line count implies non-criticality.

## Human review questions

Is selected placeholder metadata meaningful for the desired consumer? What is the right placement and bridge ownership? Is Option adequate for distinct reasons, or should unavailable states be separated? Does eager suffice? Which owner/list states are valid? What test scope and performance budget are required? Is downstream removal of one internal extraction enough to warrant maintenance? Which assertions justify a claim and what evidence would falsify it?

## Branch and change discipline

The canonical private reference branch is review/project-reference. The exploratory and review stacks are retained at original heads and source inventory. Main remains intentionally unchanged pending explicit human review. The documentation consolidation PR is a source snapshot, not an instruction to merge experimental branches. Historical workflows retain original branch filters. The archive workflow is limited to this private branch and uses minimal write permission for Git-backed evidence. Do not grant unrelated repository or organization access. No force pushes, history rewrites or deleting archived negative results.

When a gate changes, update STATUS, ROADMAP, EXPERIMENTS and run inventory; link immutable commits and artifacts; clearly distinguish executed vs proposed work. If the canonical branch changes, update central issue #2. Keep the candidate in review/candidate.patch small and separate from experimental machinery. Preserve current evidence and limitations even if a prototype is superseded. Only after human review consider the main-branch documentation landing plan.
