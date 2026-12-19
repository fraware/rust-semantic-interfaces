# Complete campaign analysis

The primary campaign is run 50465403993, revision `b5e3f4ca473670f8eb1b20e10707eed3bd315b28`; chronological first launch. A second push run 50465453642 at `50d48eae66f4732d9ef15910494aecabf14d01b2` is a duplicate, differing in launch documentation only. This selection is stated before examination of any timing results. Neither prior partial campaign 50108502887 nor duplicate blocks substitute for primary observations.

This replay verifies terminal first-attempt workflow and job identities, exact source Git blobs, successful source preflight, artifact SHA-256 and ZIP integrity, exact campaign identity and pinned compiler/tool/workload provenance, treatment records, all semantic outputs regenerated from raw evidence, cross-block source equality and arm order. It retains the original frozen statistics and the all-six-complete rule. Duplicate data, if complete, are analyzed separately with the same frozen method and are not pooled or used to repair an incomplete primary run. Each job emits its own raw pairs, evidence metadata and descriptive estimates only when its own campaign meets the full gate.

The analysis checks archived bytes and reported executions. It does not rerun Rust/Kani, establish independent reproduction, settle a reviewer budget, or demonstrate maintenance benefit.

Replay dispatch initiated from this analysis branch after both campaign runs reached terminal success; this note changes no parser, statistical estimator, or measurement source.
