# Reproduction and evidence

## Pins

| Component | Exact revision |
|---|---|
| Native Kani Rust | 137d1d49458b73b7b85d2c1599d8730886d65e47 (nightly-2026-11-23) |
| December Rust | a27f10be2667d9e20097e243fd5e9c25c6b5c7fe (nightly-2026-12-14) |
| E1 stable baseline | 4d91de4e48198da2e33413efdcd9cd2cc0c46688 (1.85.0) |
| Kani | 5cc279ed661517b473331148347c7c8c72523c9e |
| Kani Charon submodule | 01d8875fd599a2a38f56fb96fed6880b8492fb09 |
| Kani classifier blob | 6ba5c807d586e853891ffd2e1df2332e702c8085 |
| Rust crate_def.rs / compiler_interface.rs | 6f641b2a28753397e4f5b61fcf5e4ea6ba2bb09c / d8021447be79d0955876120bcc5481829eac68b4 |
| CBMC | 6.11.0 |
| Lean | 4.34.1, commit 5045d0056413266e57c625dcd7c365b10e377c52 |
| Lean Linux tar.zst SHA256 | 47bf4bbd78f70c2e9670598ab7124d92b6efb7330ff33e5fbb4030f6fd72e4e4 |
| Workload crates | arrayvec 0.7.6, smallvec 1.15.1 (const_generics/const_new), num-traits 0.2.19; lockfile includes autocfg 1.5.2 |
 
## Reproduce an experiment

Use the exact original commit from the run inventory, then read the corresponding workflow and directory README. The historical branch filters are intentionally retained in this source union, so a push to the reference branch does not rerun historical experiments. For a fresh rerun, use the historical branch/workflow or an explicitly reviewed rerun branch with pinned source and environment. Do not silently use today's nightly. Hosted Ubuntu 24.04, Rust compiler components, Cargo/network and enough storage/memory required for builds; full bootstrap much more demanding. The earlier failed bootstrap runner had 28 GB free after setup. Standard library and system dependencies are not fully hermetic; Kani sysroot build does not use --locked internally.

Principal commands (run from repository root with env prepared exactly as workflow):

- E7a: `bash review/build.sh`, see e7.yml for TOOLCHAIN, COMPILER_PIN, COMPILER, SYSROOT, LD_LIBRARY_PATH, RUNNER_TEMP.
- E7b: `bash integration/build.sh`, MODE=rustc-tests or kani, exact workflow env.
- E7c/d: `bash verification/build.sh`, MODE=suite or pipeline, native pinned toolchain.
- E7e: `bash bootstrap/build.sh` **only on disposable hosted runner**: script removes unused preinstalled SDKs and runs native stage-2 bootstrap. Do not execute on a workstation as-is.
- E8: `lean -DwarningAsError=true formal/InterfaceContracts.lean` followed by `python3 formal/check_axioms.py <proof-log>` on verified Lean distribution. Redirect proof log before audit as workflow does.

## Durable archive

The archive workflow retrieves artifact ZIPs for the explicit historical run IDs in run-inventory.json through GitHub's authenticated artifact API, verifies advertised SHA-256 and ZIP integrity, checks for obvious credential patterns, and stores the original bytes under evidence/archives. It never executes archive contents. The manifest records run ID, head, conclusion, artifact ID, advertised digest, local digest, Git path and exceptions. The workflow writes only the private reference branch, with non-force push and scoped token. Review repository permission or expiry failures; no omission silently counted as success.

Check offline from repository root:

```bash
python3 evidence/verify.py
python3 evidence/audit_sources.py
python3 evidence/audit_observations.py
```

The first command audits every committed archive; the second checks original source blobs/modes and new relative documentation links; the third replays selected recorded observations from E1–E8 and cross-checks 31 previously downloaded local archive digests (29 E7f plus two E8). It extends the prior E7f audit; it is not the byte-identical old portable verifier. The earlier packet's hashes are preserved in review/evidence-checkpoint.json.

At commit cdb28a50201e4969e5a66a5d21b1e1cfa16ef318, the archival workflow passed and committed 90 ZIPs from all 51 completed historical runs; the 52nd run (corrected bootstrap) was pending. No listed artifact was missing or expired. This validates Git-backed bytes, ZIP integrity and inventory coverage, not fresh experiment execution or independent authenticity. Raw archive review includes failed/negative runs. It is not necessarily a complete archive of job logs that were never uploaded as artifacts. The corrected bootstrap was pending at archival time. Refresh the archive after it terminates; for future experiments explicitly append run records to run-inventory.json after verifying their provenance. The archive workflow itself is deliberately outside historical snapshot to avoid self-archiving. Existing prior 29-archive audit described in review/evidence-ledger.md; current archive is a separate expanded inventory.

Claims must cite exact run, head, artifact, raw record and comparison unit. Never overwrite historical observations with rerun results. If an artifact is expired or unavailable, list it and identify alternate local preservation; do not fabricate bytes or hashes. Private only; no external redistribution of logs or source absent rights/policy review.

## Fresh-checkout audit

The read-only workflow 49529100675 succeeded at revision fd8c7625288e8a90eb1a73f2639cd8bd8068d737. All three audit commands passed. Exact reports from its logs are committed in [evidence/audits/49529100675.json](../evidence/audits/49529100675.json). This is an offline consistency check on a new checkout, not independent human reproduction. Audit workflow artifacts are not recursively included in the historical archive inventory; report JSON and immutable run/artifact identifiers preserve their results.

## 17 December refresh

[50053699385](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50053699385) passed: 91 archived ZIPs, 52 completed historical runs, zero pending/expired/empty. The corrected bootstrap artifact 16873181126 is preserved in Git at archive commit `89c91c99e9c3d8a319173762b300e5a0044923ab`. The fresh-checkout audit above predates this refresh. A1 rerun 50053602782 and A2 stock-control run 50054521933 are prospective; append terminal records and refresh archive when outcomes are available. See PR #20 for A2 source and exact execution recipe. No hermetic sysroot claim.

## A2 replay checkpoint

Initial A2 50054521933 failed its table parser after all three arms; original ZIP 17118271077 archived by 50057220886. Replay 50057126370 passed at `fe330df93cc20e9446a760fe2904aad39385efaa` using the exact artifact digest. Reproduce in a checkout of that revision: `python3 -m unittest discover -s stock-control -p 'test_*.py' -v`, then `python3 stock-control/replay.py /path/to/original.zip /path/to/output`. The replay reads fixed archive members, verifies provenance and checks the raw outcome tables. Fresh A2 rerun 50057126175 still pending at checkpoint. No execution of archived contents. Replay output artifact is in the refreshed inventory; confirm archive workflow terminal success separately.

A2 fresh rerun 50057126175 passed; artifact 17118323907 added to inventory for next refresh. Previous archive 50058316893 passed: 93 ZIPs, 54 terminal runs, zero pending/expired/empty within inventory. A3 reproduction: checkout 340220a2cfd07569eba36f4d2902c2d0527c400c, use .github/workflows/a3.yml and boundary-closure/build.sh with MODE=boundaries or const-error. A3 outcomes pending. No candidate change.

Archive refresh 50060523832 passed, fresh A2 artifact preserved. A3 initial run 50059899333 still executing const-error job; native boundary pass and December coverage failure documented. Corrected A3 revision 13a69698e744ec6f5a38866c6f6e1bc9d5d15038 uses the same commands and source-grounded per-pin intrinsic availability predictions; run 50060987131 queued. Archive after terminal outcomes.

A1 rerun 50053602782 passed at 41d9ad60752d510ca2c69bb7ea5027495f3b39b9; named tests and selected suite passed. Artifact 17121076439 added to archive inventory, refresh pending. Reproduce from exact head with bootstrap/build.sh only on disposable hosted runner. Preserve the earlier history and terse-output failures.

Archive 50061429124 passed (95 ZIPs/56 terminal runs). A3 initial and corrected runs and completed evolution run appended to inventory; refresh pending. Reproduce reconciliation from d9a120761abf33226bf0c8f88540d4dfffab0e23 via python3 evolution/reconcile.py, using original archived ZIPs. A4 pilot and classification reproduce only from pinned heads and explicit frozen inventory digest, see EVOLUTION_EVIDENCE.md and A4_PROTOCOL.md. Do not equate replay with fresh execution or API metadata with successful upgrades.

Archive 50064163428 passed, 103 ZIPs/59 historical runs, A3 and evolution initial evidence preserved. Classification and redundant refresh terminal artifacts added to inventory for next archive. Classify original digest-pinned inventory via python3 evolution/classify.py <original ZIP> at b76ed821; requires GH CLI public metadata access. All log retrievals failed on this execution; preserve missingness and do not expect later requests to reproduce historical availability.

Archive refresh 50064736071 passed: 106 ZIPs, 61 historical runs. See A5_REPRODUCTION.md for exact immutable recipes and human acceptance record. New offline audit_gates.py verifies selected A1–A3 records after full archive/source audits; this is not fresh execution. A4 partial analysis 50065906430 appended to inventory; pending final six-block analysis.

Archive 50066883455 passed. A5 offline audit 50066883417 passed separately; result artifact 17121309528. Six-block A4 analysis 50067040534 replayed all original fixture blocks, artifact 17123420621. Both terminal records appended for archive refresh; original A4 workflow awaits external feasibility completion. Source/record replay not fresh execution or human review.

Archive 50067681920 passed, 109 ZIPs/64 terminal runs. Original A4 and terminal replay appended to inventory; refresh pending. Smallvec control exact head 39aab60a0566e238a749303dee945c86602c05fd uses original feasibility ZIP 17123471116 with digest check, external-smallvec/build.sh and smallvec.yml. Task evolution exact head d2b0b16cd138b7dfdb25e4454cb653cdffb7ea62 uses task-evolution/build.sh and task-evolution.yml. Both prospective at checkpoint. No human acceptance.

C1 task-evolution 50098854596 terminal success. Exact two artifacts and expected per-crate counts recorded in TASK_EVOLUTION.md; archive requested. Reproduce at d2b0b16cd138b7dfdb25e4454cb653cdffb7ea62 with task-evolution.yml. Historical local predicate transplant, no historical Kani binary reconstruction.

Archive 50100069700 passed, 119 ZIPs/67 terminal runs. External smallvec 50098107122 and replay attempts 50100477274/50100662263/50100801313 terminal, appended for refresh. Final replay exact head c303984a6fd8703193f9ac37b1150d9912db1dd8, script external-smallvec/replay.py takes original stock feasibility ZIP, original three-arm ZIP and output directory. Initial failed replay had no uploaded artifact; inventory records explicit empty state and A4_RESULTS.md preserves error excerpt. No archived member execution or human acceptance.

Archive 50101172420 passed, 122 ZIPs/71 terminal runs, one known empty. Projection and joint replay terminal and initial ABI bootstrap failure inventoried. Exact original artifacts/pins and scripts in PROJECTION_FRONTIER.md and INDEPENDENT_CASES.md. External six-block run 50108502887 and gated analysis 50110409806 pending; stock ABI corrected run 50110534255 queued. No fresh human review.

Corrected stock ABI run and partial smallvec analysis terminal; appended inventory, original campaign pending. ABI exact pins/observations and artifact hashes in INDEPENDENT_CASES.md, partial external raw replay in A4_RESULTS.md. No GPU or human reproduction. Archive refresh requested.


17 December checkpoint: [RESPONSIBILITY_MODEL.md](RESPONSIBILITY_MODEL.md) records #29 exact historical traversal transplant, 52 additional positive roots per compiler pin (37 under combined newer algorithm only within tested hybrids); #30 five exact same-session mixed-answer owner groups per pin and direct symbolic/concrete control; bounded responsibility graph, 23 feasible/12 nondominated assignments, four tests passed. No isolated causal effect, global sufficiency, optimal API, measured maintenance benefit or novel theorem. A4 external campaign pending last block at checkpoint; no aggregate estimate. Human review, reviewer budget and novelty gates open.

17 December terminal A4 checkpoint: original external campaign 50108502887 failed with five successful blocks and one unknown-cause failed block 2 (no ZIP, job-log 404 BlobNotFound). Replay 50119205589 passed all five available blocks, 45 semantic observations; no aggregate estimate. No selective retry; reviewer budget and fresh complete campaign decision open. Archive prior 50117206436 passed 137 ZIPs/80 terminal runs, one known empty. Both terminal runs inventoried. See A4_RESULTS.md for original evidence identities and failure limitations.

17 December checkpoint: [RESTRICTED_CONSUMERS.md](RESTRICTED_CONSUMERS.md) records #31 run 50119709243, 2022 exact historical local and 1010 root comparisons, public typed visitor; #32 run 50120318285, 2686 exact structural flag comparisons, 1574 definite local matches and 448 unknown without privileged inline-kind facts, all 2022 exact with facts; placement sensitivity 50120750412 passed, revised graph candidate has one privileged local node rather than four, strictly feasible owner-only request placement conditional on graph. No complete public traversal or general substitution claim, no actual provider-side inline-kind API. Prospective event selection frozen at Kani head 6eb6985c5ffe44593367a9c84bc0f02882b90b31; no new qualifying task change found, no prospective outcome. External cost first attempt incomplete, five available blocks replayed, no aggregate estimates. Prior archive 143 ZIPs/82 runs, one known empty. Three terminal research runs inventoried. Main and candidate unchanged; human budget, review, eligibility and novelty gates open.

19 December checkpoint: [inline-constant experiment](INLINE_CONST_SEMANTICS.md). A full original-Kani-worklist comparison on both compiler pins found 103 additional conservative positive root classifications out of 499 real roots when inline-kind facts were withheld; privileged-kind arm exactly matched all 505 roots per pin. Separately, a **private typed ConstDef::is_inline_const_block prototype** reproduced 1,010 root classifications and 2,022 current local decisions across both pins, using the restricted typed consumer (driver/worklist still privileged). All original successful ZIPs were digest-verified and replayed in CI 50464011554; three pre-experiment infrastructure failures preserved. The original 23-line candidate source blob is unchanged. This is not an upstream proposal, independent review, whole Kani proof or accepted overhead result. See PRs #33/#34.

Fresh-checkout run 50464411010 audited 159 ZIPs/91 historical runs at commit 8bfd6ff855a41c1ee972698962232d686690befe; verified 122 original files, 98 relative links, archived new experimental failures/successes, candidate hash and older gates. Artifact 17299813671 SHA-256 eefd74144d0bd5559445b63a1e701f9d8fa92bb4f54fced94f28c3cb5144a45d; archived on next refresh. See INLINE_CONST_SEMANTICS.md.

**19 December A4 update:** Two complete representative Smallvec campaigns, [primary 50465403993](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50465403993) and [separate duplicate 50465453642](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50465453642), all 12 six-order blocks passed. [Frozen raw replay 50469240411](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50469240411) passed both campaigns and 4/4 analysis tests each; selected harness outcomes and source/tool provenance preserved. Primary C/A wall ratios build/cold/warm 1.016246/0.962743/0.986392, duplicate 1.038863/0.991827/0.996958; descriptive paired intervals in [A4_COMPLETE_RESULTS.md](A4_COMPLETE_RESULTS.md). The old five-block failure remains archived; no selective repair, no pooling. Selected workload measurement **complete**, human overhead budget/actual maintenance benefit **open**.

## Strategic reset — 19 December 2026

**[Program strategy v2](ROADMAP_2027.md)** is the active prioritization and stop-rule document; historical experiments and former plan remain archived. The primary next gate is a human-confirmed, independently useful consumer task and a provider-side contract owner. This must precede further public API expansion. A source-only proposed compiler-upgrade audit [Kani #5344](UPGRADE_CASE_5344.md) passed [CI 50473843186](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50473843186): 25 commits, 32 modified paths, unchanged `body_has_generic_const_block` implementation, zero changed direct `required_consts` extraction lines. This is negative evidence for **direct extraction repair avoidance in that proposal**, not measured maintenance savings, a merged upstream change, or a full migration. The first audit run 50473806766 failed due to a GitHub token expression error before source validation; its provenance is preserved.

The exact original 23-line candidate stays frozen. A4 Smallvec selected-workload performance is measured and archived; human-defined overhead acceptance is open. The 37 historical private draft PRs are experiment records, not output goals. No public comment, reviewer request, or `main` change has been authorized. Responsible Rust/Kani adoption and scientific novelty are separate open gates.


## P0/P1 independent client and in-tree Kani follow-up — 19 December 2026

P0 source c79b70ae37b397ae21389a40221fda4d537d1e3e passed both pinned stock public compiler interfaces in [run 50479145505](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50479145505), 70/70 name/absence identity comparisons per pin, with two typed-name-only raw identifier mismatches per pin. P1 source 42460201d19d0c36fa21f4e9e4458ab0309a428b compiled original and two-site refactored Kani and matched 18/18 selected unit test outcomes in [run 50480049093](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50480049093). The P1 compiler source before and after the edit has distinct pinned Git blob IDs in [P1 report](P1_KANI_INTEGRATION.md). Failed CI attempts are inventoried, including baseline linker errors. Original artifacts are archived by the inventory workflow once its run succeeds; inspect the committed evidence manifest and verification-report.json for byte integrity, and do not infer archive success from the inventory alone. Neither result establishes full compiler correctness or maintenance savings.


## P2–P4 pinned real verification and proposal evolution — 19 December 2026

P2's original failed CI run 50494577696, successful corrected 50494919158, P3 50494820318 and P4 50495136671 are independently inventoried, including their source SHAs and both negative and successful observations. Original Kani main is 9bf41c80c4f6aa222b437f0bcf80d15c632b2867, proposal head e5998cb6b4294dc57ae6c0f9fa95474832b7c632; toolchain compiler SHAs are 137d1d49458b73b7b85d2c1599d8730886d65e47 and 78147363537551730187a46a130ed2bc2b08a8bd. CBMC is 6.11.0, installed using the pinned upstream script; build-dev follows Kani's own build tooling and internal sysroot flags. Locking applies to the explicit tool build; an absolutely hermetic binary claim is not made. See [P2](P2_KANI_E2E.md), [P3](P3_KANI_PROPOSED_UPGRADE.md) and [P4](P4_KANI_E2E_PROPOSAL.md).

Do not pool the 18 compiler unit tests and ten Kani+CBMC proof harnesses: they exercise different endpoints. A deliberately falsified assertion is separately tracked as one expected failure per source/compiler arm, and neither a missing harness nor an unexamined nonzero status counts as that control. Use the exact source commit and script for reproducible execution, then audit original ZIP bytes and each archived digest via evidence/verify.py. In the first P2 attempt, the non-exact harness filter matched two names, and that result was rejected rather than retconned. The two-step source refactor is the same at the old Kani main and proposed upgrade head; compare Git object identity before interpreting results.


## P5 original runtime tracing and causal controls — 19 December 2026

At private head bc9aa83e0847ce97f7db1afb96699e2a46b23d4a, the exact source changes in trait-lookup/p5_patch.py produce one trace-only and two independent helper-fault Kani builds, all from pinned Kani source 9bf41c8. CI 50500916508 passed; the six selected positive Kani/CBMC proof harnesses in the trace build logged 37 legacy and 37 stable lookup entries. Both injected-fault builds triggered source-targeted failures in each of two selected bar-name harnesses. Original artifact id 17315087146 and advertised digest b6fc8ccbce1d2545c50a0f0e44c4fb156049a0685529dab0a5200abe64a0348a. Reproduce from exact commit and .github/workflows/p5-resolver-causal.yml, then independently verify archived original bytes and reparse logs before declaring the raw-record gate complete. See [P5](P5_CAUSAL_EXPOSURE.md).


P5 original artifact archive refresh [50501356529](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501356529) included original artifact 17315087146; all 195 ZIPs across 111 terminal runs passed integrity. [Independent evidence verifier 50501522075](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50501522075) ran evidence/p5_raw_audit.py directly on preserved original P5 ZIP bytes, with six mutation tests. Its scope is archived logs and original records; the code did not rerun Kani or CBMC. The specific causal claim is runtime execution of both changed source helpers in six selected harnesses plus separately induced compiler errors for two selected bar targets in each injected fault arm.


**P7 record:** Reproduce at private CI head d6d3958bb659e84ae026806fc3c1a8feeb4ae79b using .github/workflows/p7-identifier-diagnosis.yml, original Kani commit 9bf41c8 or proposed e5998cb, fixed Rust pins, original source blob f596a184..., original P6 fixture blob 1ad792a.... Diagnostic-only Kani source after two insertions has Git blob 4dd7f833bf0ab0ff191d66594c301308f50d18e1 in both compiler profiles. [CI 50502803132](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50502803132), artifacts 17315592742 and 17315284432. Both compiler executions reproduced the original nonzero missing-item result while recording request, candidate def_path and item_name. Preserved artifact checksums are listed in [P7 documentation](P7_IDENTIFIER_DIAGNOSIS.md). Do not count diagnostic success as proof task success.


**P8 frozen repair:** Original Kani main 9bf41c80c4f6aa222b437f0bcf80d15c632b2867 or proposed e5998cb6b4294dc57ae6c0f9fa95474832b7c632; matching exact Nov23/Dec18 Rust compiler pins and Kani CBMC 6.11.0. Private tested revision a0f049a6d0d08e445de1094994b0e9d28de14139, [CI 50503318826](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50503318826), workflow .github/workflows/p8-raw-name-repair.yml, script trait-lookup/p8_build.sh. The two corrected Kani source blobs were identical across compiler revisions, and the original P6 fixture Git blob was unchanged. Each of four arms executed six exact proof cases, four SUCCESSFUL and two intentionally FAILED; no unexpected compiler errors. Original artifact IDs 17316335573 and 17316390432, advertised ZIP SHA256 in [P8 documentation](P8_RAW_NAME_REPAIR.md). The original ZIPs should be independently archived and reparsed before making an artifact-level authenticity statement.


**Independent P8 original-byte replay:** [CI 50504283187](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50504283187), source evidence/p8_raw_replay.py and test_p8_raw_replay.py, rehashed both stored P8 original ZIPs, their compiler and source identities, all 24 real Kani+CBMC case/arm outcomes and seven parser mutation tests. An in-project independent implementation verification, not a second compilation.

**P9 typed semantic-name comparison:** Reproduce at private Git revision 05dac3ce41b74d86a89552f8b1f49c5ad66f3e42, using .github/workflows/p9-typed-item-names.yml and trait-lookup/p9_build.sh, locked Kani original/proposed revisions and exact Rust compiler pins. Arm A is *path-public* source blob 764d99b132998c06f736558ddece910cf0ccb02f; Arm B is *typed-public* source blob 10f7c48cf77227015621b5b46f715c6128310910; both contain the same previous Kani raw identifier correction. The P2 and P6 historical runner labels original/public here denote Arm A/Arm B, not stock Kani. All 17 real proof outcomes per arm were successfully checked on each compiler, including three intentionally failed controls. Original ZIP artifacts and advertised hashes in [P9](P9_TYPED_ITEM_NAMES.md). Rehash and reparse raw original ZIPs independently before accepting archived record fidelity; do not infer permanent public API stability from pinned equality.


**P9 final independent reproduction (19 December):** The private auditor is [evidence/p9_typed_replay.py](../evidence/p9_typed_replay.py), its independent controls [test_p9_typed_replay.py](../evidence/test_p9_typed_replay.py), and read-only workflow [.github/workflows/p9-independent-replay.yml](../.github/workflows/p9-independent-replay.yml). It checks original archived ZIP bytes, both source transformations, raw proof logs, source/fixture SHA, compiler executable hashes, exact selected harnesses and every deliberate negative. First direct source artifact check [50505922712](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50505922712) passed; on committed Git archive [50506073877](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50506073877) independently passed ten controls and 68 original Kani+CBMC outcomes. The earlier failed direct replay was corrected from relying on incompatible aggregate summary field names to direct individual raw-log checking. The archive workflow 50504625433 recorded ZIP-integrity passed with 205 ZIPs/116 terminal runs. This is in-project methodological independence of evidence verification, not new Kani execution, compiler soundness or unobserved repair benefit.


**P10 native consumer integration (19 December 2026).** Private scripts integrations/clippy/probe.py and integrations/kani/{build,probe}.py are consumer-side adapters, not changes to Rust, Clippy or Kani source. Both use the unchanged Compatibility Kit v1 JSON manifest, exact pinned compiler identities, original process output and separate compatkit verify replay. Clippy [CI 50526592571](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50526592571) passed 19 parser/selector mutation controls, four actual native lint decision outcomes, and two deliberate source-change regressions with two matching unchanged controls; native warnings are counted once per source site and Cargo package across duplicated target compilations. Stock Kani [CI 50525964334](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50525964334) built Kani original 9bf41c8 and proposed e5998cb under matching nightly rustc commits, exact Charon and CBMC 6.11.0, then checked seven real proof verdicts per pin; native negative checks reported FAILED and were independently replayed. Original raw CI ZIP artifacts are Clippy 17325541591 SHA256 d56d5c21f9dd33987020bce2528aa1ac8910407be03dc640c3c6ea71d240d16e and Kani 17324603502 SHA256 a6c856fa4b7fc635d23e0dee2a96e90907247dfd28dc39c52d55039a897448ea, as advertised at CI completion. Durable Git-backed archival verification is separately triggered from the reference run inventory. This evidence does not measure human integration or repair time, authenticate arbitrary replacement evidence bundles, or establish independent maintainer adoption.


**P10 independent native-output gate:** New integrations/native_audit.py performs a second separately authored semantic parse of original stderr logs containing native Cargo compiler-message JSON or native Kani/CBMC proof text. It independently checks registered harness/source identity, exact property statuses and final verdicts for Kani, and registered lint code, package and unique primary source location for Clippy. It compares its result against the adapter's observed decision JSON, rather than assuming adapter correctness. Independent mutation tests integrations/tests/test_native_audit.py [CI 50527522054](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527522054) passed sixteen cases. The native source+report audits passed in [Clippy CI 50527487051](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527487051) and [Kani CI 50527492746](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50527492746). Original GitHub artifact ZIP SHA-256 values were Clippy 76da7680964b831d2ce58a9e889f144fc7bd285ea2dc4266f7cb5c3dbc3fbb04 and Kani a8724318fcf58b705b198e6376b0d534e931848b4e53b2c58a08947cb1584681. Byte-transfer verification by the private archival workflow is a separate step.


### Final canonical acceptance — 19 December 2026

The five automatically triggered checks on the canonical private research reference **all passed**, after source promotion:
[kit 50528098859](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098859) (46 unit controls plus compiler and installation jobs);
[Clippy 50528098855](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098855) (19 adapter controls, four native cases, correct detection of two introduced regressions with two unaffected controls, both original-output auditors passed);
[Kani 50528098865](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098865) (12 parser controls and 14 native Kani/CBMC proof results with two deliberately FAILED obligations, both auditors passed);
[native audit 50528098862](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098862) (16 independent mutation controls);
and [archive 50528098949](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50528098949), completed with all then-listed original artifacts SHA-256 verified.

Canonical Kani source artifact 17326440174 has the provider-advertised ZIP SHA-256 b93ec9067f2417b5322619b7e48a37527d6645de7bd31f7b8c6f85e8c39fbbb4, and canonical Clippy artifact 17325911443 has SHA-256 674deea1fa9655cd08b34daeac736e23aa8ae433ca67952d2658066638696bb8. The kit's original pinned-nightly and stable smoke artifacts are 17325966991 and 17325059401, with previously recorded identities. The final archival transfer and integrity report including these new canonical runs is a separate subsequent gate.

This is working **native-tool interoperability**, not a third-party adoption study or economic impact evaluation. The independent Kani/Clippy native parser verifies the recorded native result, not a proof of Rust compiler or verifier soundness. A one-page current project entry point is [NOW](NOW.md).
