# A4 complete representative Smallvec campaign — 19 December 2026

**Technical measurement status:** Both complete original six-block campaigns and their two independent raw-evidence replays succeeded. Original incomplete campaign remains in [A4_RESULTS.md](A4_RESULTS.md); no block has been substituted or pooled. **Human overhead acceptance, maintenance benefit and upstream suitability remain open.**

## Run provenance and preregistration

The original representative attempt [50108502887](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50108502887) concluded with five complete blocks and one failed block lacking an artifact; its raw evidence and null aggregate remain preserved. A fresh complete campaign changed only infrastructure: fixed experimental blobs, 90-minute job ceiling, 82-minute experiment step cap, unconditional artifact upload and frozen three-arm/six-order protocol; see [private draft PR #37](https://github.com/fraware/rust-semantic-interfaces/pull/37).

Two push runs were registered after a delayed GitHub Actions index. The earlier, run **50465403993**, was designated primary **before performance estimates were inspected**. Run **50465453642** differs by a documentation-only launch commit and is evaluated separately, never pooled or used to repair the primary.

| Campaign | Original run | Exact head | GitHub matrix |
|---|---|---|---|
| Primary (preselected) | [50465403993](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50465403993) | `b5e3f4ca473670f8eb1b20e10707eed3bd315b28` | 6/6 completed success |
| Duplicate, separate | [50465453642](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50465453642) | `50d48eae66f4732d9ef15910494aecabf14d01b2` | 6/6 completed success |
| Frozen read-only replay | [50469240411](https://github.com/fraware/rust-semantic-interfaces/actions/runs/50469240411) | `d3eea04a21acbcdcf3180db1bcb1d3869313aa7b` | 2/2 completed success, 4/4 tests per job |

[Private draft PR #38](https://github.com/fraware/rust-semantic-interfaces/pull/38) contains the replay. Each original ZIP is hash/CRC verified; exact source Git blobs, compiler and Kani/Charon/CBMC pins, Smallvec lock and source hashes, stock-wrapper absence, patched-wrapper evidence, and treatment diffs are checked. The frozen semantic parser is rerun against all raw verification logs and GNU time rows, and regenerated block.json is compared byte-for-byte in meaning against its archived summary. All six matched arm orders must be valid in each complete campaign for aggregate estimates. The replay is not a new Rust/Kani compiler run or an independent semantic oracle.

## What was measured

A = stock/original; B = patched compiler with original Kani; C = patched compiler with migrated Kani. All arms use pinned Rust nightly 2026-11-23, Kani `5cc279ed661517b473331148347c7c8c72523c9e`, Charon `01d8875fd599a2a38f56fb96fed6880b8492fb09`, CBMC 6.11.0, frozen Smallvec 1.15.1 features `const_generics,const_new` and lock SHA-256 `b3af81f1dfb000775e771550e8a0b7b14c3e7bd3e621ad819ef0c7cec0606192`.

Six runner-level matched blocks and six fixed counterbalanced arm orders **per campaign**; three clean tool builds and nine application verification executions per block (one cold, one warmup, one warm per arm). Per campaign: 18 builds, 54 application observations, 36 timed application comparisons and 18 excluded warmups. Across two complete runs: 36 builds, 108 application observations, 72 timed executions. **Do not pool campaigns or count correlated worklist observations as independent draws.** The verification oracle reports 12 selected, 108 skip entries, 11 successes and 1 expected failure for `infallible::<i32>` (unsupported allocation-error-handler call and capacity-overflow check). No library defect conclusion follows.

## Frozen descriptive estimates

For each phase, metric, contrast: `exp(median(log(numerator/denominator)))`, median absolute paired difference, 10,000 seeded (`20261217`) runner-block bootstrap repetitions with reported descriptive 95% percentile limits. **These are not equivalence/noninferiority tests, approved tolerance bounds, confidence of safety, or universally generalizable speedups.** Ratios over 1 mean increased measured cost. Difference units: seconds for wall/CPU, KiB for max RSS.

| Campaign | Phase | Metric | Contrast | Paired ratio | Median difference | Descriptive 95% resampling range |
|---|---|---|---|---:|---:|---|
| Primary | build | wall_s | B/A | 1.048364 | 7.205 | [1.014022, 1.069081] |
| Primary | build | wall_s | C/B | 0.975495 | -3.390 | [0.941953, 0.994521] |
| Primary | build | wall_s | C/A | 1.016246 | 1.985 | [0.980197, 1.042621] |
| Primary | build | cpu_s | B/A | 1.046383 | 11.875 | [1.022292, 1.060635] |
| Primary | build | cpu_s | C/B | 0.978566 | -4.890 | [0.943422, 0.995688] |
| Primary | build | cpu_s | C/A | 1.016476 | 3.955 | [0.984782, 1.041870] |
| Primary | build | max_rss_kib | B/A | 1.001088 | 1450.000 | [0.995861, 1.003619] |
| Primary | build | max_rss_kib | C/B | 1.002769 | 3694.000 | [0.996731, 1.009600] |
| Primary | build | max_rss_kib | C/A | 1.002315 | 3092.000 | [0.995403, 1.011963] |
| Primary | cold | wall_s | B/A | 1.000066 | 0.100 | [0.891857, 1.035994] |
| Primary | cold | wall_s | C/B | 0.993796 | -0.255 | [0.931128, 1.042240] |
| Primary | cold | wall_s | C/A | 0.962743 | -1.720 | [0.891859, 1.037885] |
| Primary | cold | cpu_s | B/A | 1.003683 | 0.300 | [0.950116, 1.037633] |
| Primary | cold | cpu_s | C/B | 0.990634 | -0.520 | [0.942416, 1.027934] |
| Primary | cold | cpu_s | C/A | 0.980818 | -0.700 | [0.948613, 1.020611] |
| Primary | cold | max_rss_kib | B/A | 1.003373 | 1534.000 | [0.993284, 1.008620] |
| Primary | cold | max_rss_kib | C/B | 0.997375 | -1202.000 | [0.992006, 1.007389] |
| Primary | cold | max_rss_kib | C/A | 1.000623 | 286.000 | [0.996584, 1.004730] |
| Primary | warm | wall_s | B/A | 1.032742 | 1.335 | [0.989445, 1.100583] |
| Primary | warm | wall_s | C/B | 0.945836 | -1.735 | [0.894925, 0.997527] |
| Primary | warm | wall_s | C/A | 0.986392 | -0.460 | [0.942985, 1.020890] |
| Primary | warm | cpu_s | B/A | 1.029247 | 1.370 | [0.988513, 1.088872] |
| Primary | warm | cpu_s | C/B | 0.954271 | -1.630 | [0.909498, 0.996321] |
| Primary | warm | cpu_s | C/A | 0.990136 | -0.365 | [0.949058, 1.019443] |
| Primary | warm | max_rss_kib | B/A | 0.998655 | -396.000 | [0.995758, 1.001334] |
| Primary | warm | max_rss_kib | C/B | 0.999742 | -76.000 | [0.997464, 1.003265] |
| Primary | warm | max_rss_kib | C/A | 0.999218 | -230.000 | [0.997549, 0.999436] |
| Duplicate | build | wall_s | B/A | 1.042707 | 5.430 | [1.025929, 1.055455] |
| Duplicate | build | wall_s | C/B | 0.999168 | -0.140 | [0.990291, 1.005181] |
| Duplicate | build | wall_s | C/A | 1.038863 | 5.265 | [1.025076, 1.054510] |
| Duplicate | build | cpu_s | B/A | 1.042283 | 10.980 | [1.030677, 1.055307] |
| Duplicate | build | cpu_s | C/B | 0.998977 | -0.245 | [0.992973, 1.002582] |
| Duplicate | build | cpu_s | C/A | 1.041786 | 10.320 | [1.023522, 1.057364] |
| Duplicate | build | max_rss_kib | B/A | 1.002008 | 2686.000 | [0.997958, 1.003744] |
| Duplicate | build | max_rss_kib | C/B | 1.001736 | 2322.000 | [0.992561, 1.005418] |
| Duplicate | build | max_rss_kib | C/A | 1.002245 | 2992.000 | [0.993965, 1.007207] |
| Duplicate | cold | wall_s | B/A | 1.006058 | 0.260 | [0.967602, 1.046022] |
| Duplicate | cold | wall_s | C/B | 0.999481 | -0.010 | [0.974348, 1.015356] |
| Duplicate | cold | wall_s | C/A | 0.991827 | -0.345 | [0.972600, 1.043752] |
| Duplicate | cold | cpu_s | B/A | 1.004444 | 0.185 | [0.968521, 1.031677] |
| Duplicate | cold | cpu_s | C/B | 0.995740 | -0.165 | [0.985134, 1.014386] |
| Duplicate | cold | cpu_s | C/A | 0.997288 | -0.105 | [0.974859, 1.027213] |
| Duplicate | cold | max_rss_kib | B/A | 0.997442 | -1168.000 | [0.990520, 1.005927] |
| Duplicate | cold | max_rss_kib | C/B | 0.998085 | -874.000 | [0.989242, 1.010503] |
| Duplicate | cold | max_rss_kib | C/A | 0.993231 | -3106.000 | [0.989888, 1.008530] |
| Duplicate | warm | wall_s | B/A | 0.991220 | -0.360 | [0.967424, 1.042049] |
| Duplicate | warm | wall_s | C/B | 0.995262 | -0.165 | [0.965871, 1.019920] |
| Duplicate | warm | wall_s | C/A | 0.996958 | -0.120 | [0.973525, 1.009423] |
| Duplicate | warm | cpu_s | B/A | 0.993725 | -0.305 | [0.975380, 1.037589] |
| Duplicate | warm | cpu_s | C/B | 0.996050 | -0.160 | [0.969065, 1.014308] |
| Duplicate | warm | cpu_s | C/A | 0.998060 | -0.085 | [0.979842, 1.006832] |
| Duplicate | warm | max_rss_kib | B/A | 1.000137 | 40.000 | [0.994765, 1.003678] |
| Duplicate | warm | max_rss_kib | C/B | 1.001090 | 320.000 | [0.998591, 1.001890] |
| Duplicate | warm | max_rss_kib | C/A | 0.999287 | -210.000 | [0.996381, 1.004475] |

**Primary C/A wall ratios:** tool build 1.016246 (median +1.985 s), cold 0.962743 (-1.720 s), warm 0.986392 (-0.460 s). **Duplicate C/A wall:** build 1.038863 (+5.265 s), cold 0.991827 (-0.345 s), warm 0.996958 (-0.120 s). Both complete campaigns reproduce the selected semantic behavior, and neither exhibits a consistent material verification-time regression on this workload. Build time is above stock in both selected run summaries. The descriptive cold/warm C/A resampling ranges contain 1. Do not infer formal equivalence, a proven speedup or acceptable overhead from these results.

## Scope and known limitations

The tool-build metric excludes separate patched `rustc_public` rlib preparation. GNU time process maximum RSS need not represent a full process tree. Warm runs may reuse target artifacts; compiler builds, caches and hosted-runner contention vary. Both campaigns overlapped in real time, so separate reporting does not ensure independent execution environments. The Kani build invokes Cargo through its own routines; frozen lock/source comparisons do not prove fully hermetic dependency resolution. Workload is deliberately selected, has one expected failure and deliberately skipped harnesses; no generality claim for all libraries, compiler revisions or hardware. No reviewer-agreed numerical overhead budget, actual maintenance-effort reduction, independent human re-execution or public contribution eligibility decision.

The original 23-line `DefId::required_consts` candidate Git blob `cf968ad01c8026eab4bdb6d8e7b82b251cb42f99` is unchanged. The *separate* experimental `ConstDef::is_inline_const_block` interface described in [INLINE_CONST_SEMANTICS.md](INLINE_CONST_SEMANTICS.md) was **not benchmarked** by these campaigns. The selected-workload A4 measurement evidence is complete; the broader A4 value and acceptable-cost decision remains open.

## Complete original ZIP and replay digests

| Campaign | Block | Original ZIP ID | SHA-256 | Bytes |
|---|---:|---:|---|---:|
| Primary | 1 | 17300639616 | `7c5de7594917aebfc715a6a841023e9dc7a858e0a741815a6ada0d85a705f38c` | 971867 |
| Primary | 2 | 17301610073 | `75e4d4bcad79fe661f4360723777186752b09e18fbac7c83e2bdab2487a4e57d` | 970558 |
| Primary | 3 | 17300939125 | `072219a89f364e298b4fbcee308900fbb9b17abf997053f2eb38692cbc5834e6` | 972301 |
| Primary | 4 | 17301926143 | `6aaa4a4b67fccf76df1eff270f7f60ea070ad869c8d9e71195244464f29c2a87` | 971292 |
| Primary | 5 | 17301707652 | `0c2aea67a31959821b92007838aeb4fdc627a891ca6ba9fd39eebf9c60cfb915` | 970639 |
| Primary | 6 | 17301891630 | `42102ababe4ac5dc6d6b3209b83aad5b31fd0579997ef111f33f3c479b0e0495` | 972143 |
| Duplicate | 1 | 17301535789 | `c5c58fe2ffaf9e3b8172541a528c60c253a9ecf134306bade964abecfabcd5ba` | 970347 |
| Duplicate | 2 | 17300938939 | `a48e147598704c88f3c59c3d8c38cdf3851d1309d7ada349953a7f8a1d94de67` | 970663 |
| Duplicate | 3 | 17301306455 | `ecd694eb4913c8076c45cc73b3288d117447752cc31f07948896a8dfbd7f9fbd` | 970681 |
| Duplicate | 4 | 17301477785 | `4ae0911bf632ad4de1025545d0349b1c35ae952e5891b4daf59d54667cea7f55` | 969882 |
| Duplicate | 5 | 17301841884 | `af9f523632628d8f2d7822bab70150fb6ef0ec435f956761b14a8b5a95a5aa02` | 971121 |
| Duplicate | 6 | 17301549269 | `104b8432daeb9673c9cab1273c2496ba0934daff24cd1cf58ca3c8564d6bb07d` | 970658 |
| Replay primary | — | 17301997336 | `c633ce59485de3e040e531c5ebe4f7634f8135ff500382a635e917345b64b4f7` | 35456 |
| Replay duplicate | — | 17301284730 | `bc3d4f05be88ddf5164d05e210d071218a3a05530d80f1c2922e178fa43e9e39` | 35237 |

Digests correspond to GitHub original artifact metadata and were revalidated by run 50469240411. Durable Git-backed archival into the canonical reference follows its separately verified archiver; an Actions artifact on its own does not establish a stored Git archive.
