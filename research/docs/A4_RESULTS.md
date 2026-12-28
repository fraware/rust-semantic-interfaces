# A4 fixture pilot — six matched blocks (17 December 2026)

## Execution and replay

Original [run 50062774771](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50062774771), revision 2d442b591b8d7e928470da2f60707d9cf907e796. Six fixture jobs passed; stock-only external feasibility job 154337617197 still executing at analysis checkpoint, so original workflow not terminal. No fixture block excluded. Each block contains three clean tool builds, three cold, three warmup and three warm application executions. 18 builds, 54 application observations, 36 primary application measurements, 18 warmups excluded from estimates.

[Analysis run 50067040534](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50067040534), revision 5e717285581926ebb01ed947cf52ff597a7fa3dd, passed three statistical-gate tests and replayed all six original fixture ZIPs. Verified advertised SHA-256, CRC, exact revision and compiler/Kani/Charon/CBMC pins, treatment and wrapper records, stock hashes, matched fixture/lock bytes, environment, regenerated block JSON from raw verification logs and GNU time rows, compared all block observations and cross-block source/fixture/lock provenance. All 54 observations match selected/skipped identities and reasons, 22 successes, one expected buggy_add overflow. This reuses the frozen acceptance checker, not an independent semantic oracle. First partial analysis 50065906430 (four completed blocks at snapshot) retained; no premature aggregate estimate.

| Block | Artifact | Advertised SHA-256 |
|---|---:|---|
| 1 | 17121522601 | ac7065aba759695d8cb31aa85a3895c0b10de305dce5247dd16eb1bbbaf0bff1 |
| 2 | 17121907313 | dbe225574f20dc0cc09259a5a4897093675ed3f3fe9bf0b38a9e2aa0876d0ca6 |
| 3 | 17122156806 | b48f8550fe42c322887556114fa887fe599162f12fb0a15589683854aedcaafe |
| 4 | 17122168410 | fdccdd823664f6b55ba72c47c61794a9a7da1242eba0ca4d5c9a65bc99713f4f |
| 5 | 17121263953 | 3e06b93e76085a591b53fb2deb0dad7643b76d013b7fc2a50e8b7e2bd9773b2e |
| 6 | 17122361419 | 56f99a2a207b4de0e98dcacff4b37cd7b8dd14f1999fbecb104d38441e760ebe |

Analysis artifact 17123420621 (15400 bytes, SHA-256 b7a4d73ed394dab45bafa016624cd7a633c654760d75b4ab598170c1c3da9ca7) contains original run/job metadata, artifact list and analysis.json with every paired measurement, full environment, semantic observations, descriptive intervals and ranges. Digest-verified analysis artifact to be archived on reference; original six blocks were downloaded and verified by analysis, full original workflow archive requires terminal status. [Analysis script](https://github.com/fraware/rust-semantic-interfaces/blob/5e717285581926ebb01ed947cf52ff597a7fa3dd/application-cost/analyze.py) preserves raw pairs and fixed-seed block-resampling. No new measurements from replay.

## Results

A=stock/original; B=patched/original; C=patched/migrated. Entries: exp(median paired log ratio), median absolute paired difference (numerator minus denominator, seconds or KiB), descriptive 95% block bootstrap percentile interval. Six matched blocks; no hypothesis test, equivalence/noninferiority margin or power claim. Rounded to six decimals as in log.

| Phase | Metric | Contrast | Ratio | Difference | Interval |
|---|---|---|---:|---:|---|
| build | wall s | B/A | 1.032465 | 4.170 | [0.974917, 1.039678] |
| build | wall s | C/B | 0.999557 | -0.020 | [0.984536, 1.069360] |
| build | wall s | C/A | 1.030580 | 3.420 | [1.018872, 1.048828] |
| build | CPU s | B/A | 1.037650 | 9.695 | [0.973627, 1.052460] |
| build | CPU s | C/B | 0.996577 | -0.980 | [0.980549, 1.070015] |
| build | CPU s | C/A | 1.034471 | 7.935 | [1.021806, 1.051799] |
| build | max RSS KiB | B/A | 1.000827 | 1108 | [0.995716, 1.003619] |
| build | max RSS KiB | C/B | 1.000099 | 132 | [0.999279, 1.003960] |
| build | max RSS KiB | C/A | 1.001963 | 2632 | [0.995666, 1.005875] |
| cold | wall s | B/A | 0.989432 | -0.055 | [0.742275, 1.282182] |
| cold | wall s | C/B | 0.994510 | -0.030 | [0.789142, 1.209695] |
| cold | wall s | C/A | 0.975374 | -0.095 | [0.854590, 1.072537] |
| cold | CPU s | B/A | 1.001465 | 0.005 | [0.875822, 1.027134] |
| cold | CPU s | C/B | 1.004147 | 0.015 | [0.976570, 1.088853] |
| cold | CPU s | C/A | 0.994293 | -0.035 | [0.953042, 1.015131] |
| cold | max RSS KiB | B/A | 1.001203 | 242 | [0.997564, 1.006289] |
| cold | max RSS KiB | C/B | 0.997492 | -504 | [0.994893, 0.998964] |
| cold | max RSS KiB | C/A | 0.998583 | -284 | [0.995596, 1.002199] |
| warm | wall s | B/A | 1.007170 | 0.025 | [0.928111, 1.038944] |
| warm | wall s | C/B | 0.992157 | -0.035 | [0.961071, 1.072336] |
| warm | wall s | C/A | 0.989902 | -0.050 | [0.957713, 1.047451] |
| warm | CPU s | B/A | 0.984754 | -0.040 | [0.893835, 1.033811] |
| warm | CPU s | C/B | 1.000000 | 0.000 | [0.941210, 1.083669] |
| warm | CPU s | C/A | 0.970905 | -0.100 | [0.960948, 0.994793] |
| warm | max RSS KiB | B/A | 1.001962 | 206 | [0.997468, 1.003504] |
| warm | max RSS KiB | C/B | 0.998323 | -176 | [0.993912, 1.002136] |
| warm | max RSS KiB | C/A | 0.998878 | -118 | [0.995417, 1.002994] |

## Interpretation and constraints

Migration contrast C/B has central wall ratios close to one across phases; total intervention C/A has modest build increase (~3.06%, +3.42s paired median), cold and warm application central ratios close to one. The cold application intervals are wide (e.g. C/B 0.789–1.210). Do not claim no overhead, speedup, statistical significance, equivalence or noninferiority. The ratio estimand and paired absolute difference are distinct. Build excludes preparation of patched rlib; warm may reuse application artifacts; GNU time max RSS is not summed concurrent process memory. Runner differences (e.g. raw partial block 4 build ~100s vs 155–169s in blocks 1–3) justify matched comparisons, not cross-run absolute pooling. Six hosted-runner blocks, fixed order counterbalance, limited precision and no external reviewer budget. Scope is the pinned dependency-free generics fixture; no general workload performance conclusion. A4 gate stays open pending external feasibility, representative matched measurements and reviewer judgment, and utility assessment. No historical avoided repair identified in bounded screens; explicit upstream need is documented separately.

Next: classify stock-only external library outcomes, freeze standalone locks and selection/coverage constraints before comparative timing; if infeasible, identify a bounded real downstream workload that actually exercises the classifier (e.g. list/codegen-only as distinct estimand) and document why full verification is impractical. Do not select on favorable timings or equate list-only and verification outcomes. Avoid more repetitive fixture measurements absent a decision-relevant precision/budget target.

## Terminal external feasibility and next gate

Original 50062774771 completed success (all six fixture blocks and stock feasibility job 154337617197). Terminal replay [50097585086](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50097585086), revision 68ea20bffd0c1a0692fa4ff72392470e60cd5460, passed all six frozen fixture block checks and reproduced all 27 estimates exactly as printed in the prior replay. Original feasibility artifact 17123471116, 308895 bytes, SHA-256 cd9f7a565e79aac168aa39df9c3f46ad2ac96408a38c066a4c63fc646a34393d. All three library locks generated, unchanged during run. Arrayvec 0.7.6 and num-traits 0.2.19 timed out (124, no completion summary); smallvec 1.15.1 completed exit 1, 11 successfully verified, 1 failure, 12 total. No panic/ICE pattern observed in captured logs; warnings for unsupported constructs occurred. Failure is a Kani result, not a confirmed library defect. Standalone lock digests: arrayvec 05a7d675a6aa3e240b01b29fbd7dc7a828dbbea7a3a0a669e1dc653d626c49c8; smallvec b3af81f1dfb000775e771550e8a0b7b14c3e7bd3e621ad819ef0c7cec0606192; num-traits 55c298f32537aef42a28cd0ac585d2d77085e34519ad3f0f3ee0ef01fae8bb82. Terminal analysis artifact 17137780365 (15927 bytes, SHA-256 8aac946a36a962b243370066dc5157b002514c0148ba4ab4be48abec791dfeca). No comparative external timing inference.

Select smallvec exclusively by frozen stock completion envelope. [PR #24](https://github.com/fraware/rust-semantic-interfaces/pull/24), revision 39aab60a0566e238a749303dee945c86602c05fd, [run 50098107122](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50098107122), prospective fixed-order three-arm eligibility/outcome control. Read original stock ZIP by exact SHA-256; preserve source hashes, standalone lock and baseline outcome log. Three clean tool builds, exact feature selection, 180s per-arm timeout, prefetch locked dependencies then offline execution, compare full selected/skipped identities and reasons, result categories and failure identity/check text. No edited library or harness selection. One fixed-order block cannot justify comparative cost estimates; dynamic classifier-call coverage remains unmeasured. If this succeeds, freeze separate counterbalanced representative timing and budget; if not, preserve failures and isolate cause. No API change. A4 full gate open.

## External smallvec control — terminal success and raw replay

[50098107122](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50098107122), job 154462106251, head 39aab60a0566e238a749303dee945c86602c05fd, all steps passed. All three clean tool builds and cold verification runs completed within the frozen 180s per-arm envelope. Exact source-hash list and standalone lock from original stock artifact matched each arm; no candidate or workload source changes. Each arm matches frozen stock: 12 selected, 108 skipped with identical identities and reasons, 11 success and 1 failure, exit 1, same failed harness infallible::<i32>, reported checks include unsupported foreign Rust allocation error handler and capacity overflow. This is a solver/tool result, not a confirmed smallvec defect. No panic/ICE pattern. Artifact 17136749006 (433001 bytes, SHA-256 64434519a8a4fbd6b267e4df0c9ae3c605972e392858d1678a47d39146f16947).

[Final offline replay 50100801313](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50100801313), revision c303984a6fd8703193f9ac37b1150d9912db1dd8, passed exact digest and CRC checks of original feasibility and external-control ZIPs, pins and treatment/provenance checks, complete tables and failure checks, regenerated summary equality. Artifact 17138017775 (1356 bytes, SHA-256 78829dc395cda3993741ea6d1f10582f8565f72b7394c1f721b12ffb6e2ceca8). One identical targeted skip row in original and all three arms: SmallVec::<A>::into_inner, Generic Function: the function has a const block that may constrain its generic parameters and chosen substitution is not guaranteed to satisfy it. Exact rendered reason and original result in replay JSON. Pinned Kani source returns this reason when has_generic_const_precondition is true. This establishes that the real downstream workload exercises the targeted classifier outcome; it does not instrument the dynamic number of accessor calls or prove each visit. Same function independently appears as old-false/new-true local witness in C1 task evolution. 108 skips imply severe coverage limitations of this stock autoharness configuration, not 120 independent proof obligations or full library verification.

One fixed-order cold block raw GNU time values (wall/user/system seconds, max RSS KiB): stock 37.96/40.15/1.69/458840; patched-original 35.50/37.75/1.62/455448; patched-migrated 35.38/38.56/1.65/455576. These are raw observations only, no paired estimator, speedup or overhead claim. Build-order and cache effects remain. Next freeze a counterbalanced representative workload timing protocol and reviewer budget before performance acceptance; do not extend API. Other two library timeouts preserved.

### Replay audit corrections (preserved)

Initial offline replay 50100477274 at e7238bfaa458d60e91f2384902dceb310667314f failed provenance checker on leading whitespace of git submodule status, after digest checks; no output artifact was uploaded. Actual job-log excerpt: `require(b["charon.txt"].startswith(b"01d8875fd599a2a38f56fb96fed6880b8492fb09 "),"Charon")`, `ValueError: Charon`. Corrected whitespace normalization at 28a9b60e489ce6a0822d8569784f01b9be943825; replay 50100662263 passed all raw comparison/provenance checks but supplemental targeted skip counter reported 0 because rendered reason had Generic Function prefix. Full skip histogram already recorded the exact one targeted reason. Artifact 17138350545 (1338 bytes, SHA-256 51f0322d8e2ece2794398cbd4463327515a2ae4dbd2cf3f26cffc857c2e39602). Corrected prefix at c303984a6fd8703193f9ac37b1150d9912db1dd8 and final replay 50100801313 confirms exact targeted row. No source, treatment, outcome or acceptance-oracle change. All three replay attempts added to inventory; the first has zero artifacts, known explicit no-artifacts state. No fabricated archive for failed checker. Original successful external execution is independent of replay reporting corrections.

## External six-block pilot frozen (before results)

[PR #26](https://github.com/fraware/rust-semantic-interfaces/pull/26), revision 08a977a05416cab430ca22384edd3d583bb012a6, [run 50108502887](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50108502887). Same source/lock/oracle as successful external control, 180s per application, all six arm order permutations once, max three concurrent runners, three clean builds per block, cold/warmup/warm per arm. Planned 18 builds/54 application observations/36 primary timings. No block excluded or aggregate estimate unless all six pass. Predeclared metrics and contrasts same as fixture protocol; raw pairs, descriptive fixed-seed block bootstrap, no agreed acceptance margin. Fixed-order previous external run excluded. Analysis branch review/a4-smallvec-cost-analysis revision f8cb72e278c2fb42354beba67917495de4934ca2, run 50110409806, reuses frozen estimand and replays completed original ZIPs, stock outcome checks and provenance; snapshot may have incomplete blocks, estimates gated. At checkpoint one fixture job completed success, others active/queued, no aggregate results.

Partial external timing analysis [50110409806](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50110409806), revision f8cb72e278c2fb42354beba67917495de4934ca2, passed all three statistical-gate tests and digest/provenance/raw replay for completed block 3 at its snapshot (nine exact verification checks). Blocks 1/2/4/5/6 pending then, no failed blocks, no aggregate estimates. Original block 3 artifact 17141684719 SHA-256 bfb5f1e22ba4371ad3eb5365c9f05acbc22fab392071c23b647e6889cd7ad26a; analysis artifact 17143071566 (8934 bytes, SHA-256 95940d0627021e2eba0a6f4bf76f84ab244e566422985da20da4703cc36d2cbb). At latest job inspection, blocks 1 and 3 completed successfully, 2/4/5 active, 6 queued. Rerun analysis at terminal original workflow, preserve incomplete/failed blocks and suppress estimates unless all six succeed. No timing inference yet.

## Terminal external cost pilot: incomplete by declared criterion

Original first attempt 50108502887, exact head 08a977a05416cab430ca22384edd3d583bb012a6, completed failure: blocks 1,3,4,5,6 success; block 2 job 154498842940 failed with no artifact. Job status completed/failure but step metadata has step 5 "Run matched external outcome control" in_progress, upload pending, earlier setup/pin/frozen source download success. Connector job-log request returned HTTP 404 BlobNotFound at 2026-12-17T17:52:47Z. Root cause unknown; no evidence for candidate-induced mismatch or infrastructure-only failure. Preserve first attempt, do not selectively retry unresolved missing block or weaken complete-block criterion. Original job metadata preserved in terminal analysis artifact.

[Terminal replay 50119205589](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50119205589) at 103ec60dc50db196b506a760ab0e725bcd60831a requires first terminal attempt, passed tests and original five digest/provenance/raw-oracle checks, 15 clean builds and 45 application observations (30 primary timings). No aggregate estimate (estimates=null). Artifact 17146946367 (27089 bytes, SHA-256 ec2e91efd0b0f75cba7784bb280146e571b6944d79aea26d3a244c15b05ff0ab) contains raw pairs and all metadata. Original artifacts:
- block 1 17142961770 SHA-256 a8a64cdaa6c69ced7b8fbe36fffa2b461a59b744dad06bbddf867c2341d08c30
- block 3 17141684719 SHA-256 bfb5f1e22ba4371ad3eb5365c9f05acbc22fab392071c23b647e6889cd7ad26a
- block 4 17143837085 SHA-256 82b5671e9ed15a9e96bb7bc98017a1e28476f97d9794bfd34eb19e07478b985e
- block 5 17144194453 SHA-256 59f2ef6f081b906da8ea21de6cc3047597f9803b293f342a40c678331aa0de6c
- block 6 17145091711 SHA-256 332ff232029c7d76c266bf26ffbcb8c6356e245562cb44f3dc68d2873f0cfeda

No original missing artifact recreated. A4 representative comparative timing gate fails to close. Reconsider additional full campaign only after reviewer defines decision-relevant overhead budget and resource approval; do not treat five successful blocks as an equivalence or speedup result. Earlier six-block fixture evidence and external fixed-order outcome control remain valid within original scope.

**19 December A4 update:** Two complete representative Smallvec campaigns, [primary 50465403993](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50465403993) and [separate duplicate 50465453642](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50465453642), all 12 six-order blocks passed. [Frozen raw replay 50469240411](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50469240411) passed both campaigns and 4/4 analysis tests each; selected harness outcomes and source/tool provenance preserved. Primary C/A wall ratios build/cold/warm 1.016246/0.962743/0.986392, duplicate 1.038863/0.991827/0.996958; descriptive paired intervals in [A4_COMPLETE_RESULTS.md](A4_COMPLETE_RESULTS.md). The old five-block failure remains archived; no selective repair, no pooling. Selected workload measurement **complete**, human overhead budget/actual maintenance benefit **open**.
