# Git-backed CI evidence

This directory is populated by the private archival workflow. The initial run inventory is in ../docs/run-inventory.json. A successful archive commit contains archives, manifest.json and a verification report. The initial documentation commit alone is not evidence that archive transfer succeeded.

Run `python3 evidence/verify.py` from the repository root. Artifacts with missing digests, expired artifacts, incomplete runs and empty artifact lists must be accounted for. A successfully verified archive means byte integrity and inventory coverage; it is not fresh experimental execution or proof of authenticity of original logs. Do not execute archived code or share private logs upstream. Re-run the archival workflow explicitly after pending historical runs terminate.
