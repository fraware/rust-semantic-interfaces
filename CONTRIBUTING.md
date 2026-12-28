# Contributing to the Rust Semantic Compatibility Kit

Start with one decision that another person can check independently. For a toolchain regression, include a minimal Rust input, both compiler commit hashes from `rustc -vV`, the tool version, the expected answer and the first observed difference. Explain how you established the expectation.

## Before opening a pull request

- Run the examples in the README from a clean checkout. Use a new directory for each report.
- For a runner or replay change, add a regression test that fails on the previous implementation. Include a passing example and an intentionally wrong answer. Verify both reports.
- Run `python3 -m unittest discover -s compatkit/tests` and repeat with `python3 -O`. The unit tests use simulated compilers. The integration workflow exercises real Rust.
- Keep examples small enough to inspect. Share only inputs you have permission to redistribute. Check command lines, local paths and raw logs for private data.
- Explain any change in interpretation or compatibility with existing manifests and reports. Keep historical experiment snapshots under `research/` separate from the maintained package.

CI checks the installed wheel outside the checkout. The release builder also checks the source distribution and limits the wheel to the declared runtime files. A new module or example needs a corresponding update to the release inventory.
