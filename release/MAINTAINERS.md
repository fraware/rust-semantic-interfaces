# Compatibility Kit 0.1.0 release candidate

Keep the research repository private. Use only the exported source tree for
a new public repository. The default branch is an initialization snapshot.
P30/P31 work lives separately on review/p30-evolution. Neither the research
archive nor any prior Git history is part of this candidate.

## Candidate notes

Compare registered Rust tool decisions and replay recorded evidence offline.
This candidate rejects mismatched pinned source observations, boolean schema
versions and process exit codes, non-integer case counts and incorrect lists of changed decisions. The source
distribution includes the tests. The wheel includes both example manifests,
the adapter and its fixture. No claims of migration success, proof reuse or
compiler soundness are made. Experimental subcommands remain out of scope.

## Before publishing

1. Confirm ownership and redistribution rights for every exported file. Add
   the approved license text to the export and package metadata. Hold release
   until this is complete.
2. Run `bash release/check.sh` from the research root on Linux with Python
   3.11+, pip, setuptools, wheel and rustup stable. The offline option skips
   the real compiler checks and is insufficient for sign-off.
3. Run `python3 release/export.py candidate.zip`. Inspect the file list and
   record the printed digest. Compare it with the distribution job at the
   exact reviewed commit. The wheel must be built from this extracted zip.
   Determinism covers source bytes, not wheel timestamps or compiler output.
4. Review the extracted README and examples, repeat the quickstart and test
   the minimum Python version. Verify the dated nightly example before
   advertising any cross-version result. Keep the public tree independent
   of private links, workflow logs, raw reports and repository history.
5. Obtain explicit publication approval before creating a public remote,
   pushing a tag or uploading any package. Never publish the research root.
