# Git-backed CI evidence

This directory is populated by the private archival workflow. The initial run inventory is in ../docs/run-inventory.json. A successful archive commit contains archives, manifest.json and a verification report. The initial documentation commit alone is not evidence that archive transfer succeeded.

Run `python3 evidence/verify.py` from the repository root. Artifacts with missing digests, expired artifacts, incomplete runs and empty artifact lists must be accounted for. A successfully verified archive means byte integrity and inventory coverage; it is not fresh experimental execution or proof of authenticity of original logs. Do not execute archived code or share private logs upstream. Re-run the archival workflow explicitly after pending historical runs terminate.

## First successful durable archive

Commit cdb28a50201e4969e5a66a5d21b1e1cfa16ef318, run 49528205799: 90 original ZIPs (1,112,145 bytes), 51 completed runs and one pending run, zero expired/not preserved and zero empty runs. See manifest.json and verification-report.json. The historical local digest list records 31 hashes previously computed from locally downloaded bytes. Run audit_sources.py and audit_observations.py in addition to verify.py to recheck selected results. The expanded verifier is an adaptation of the earlier portable E7f audit, not a byte-identical copy.

Fresh-checkout audit passed: [49529100675](https://github.com/fraware/rust-semantic-interfaces/actions/runs/49529100675). [Durable JSON report](audits/49529100675.json) records the exact output from the successful audit at fd8c7625288e8a90eb1a73f2639cd8bd8068d737. The audit includes 31 prior local digests and selected E1–E8 observations, including failed E4 and first Lean run. This does not re-execute experiments.
