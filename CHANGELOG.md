# Changelog

## 0.1.0

Initial release candidate for Linux and Python 3.11 or later.

- Compare tool decisions across Rust toolchains and against registered expectations.
- Pin compiler commits and declared inputs. Preserve logs, process outcomes, decision differences and a human-readable report.
- Replay recorded evidence offline, including failed checks.
- Exercise trait dispatch on stable Rust and two dated nightlies. The README includes a deliberate failure to test interpretation.

The supported interface covers `check` and `verify`. Experimental commands are outside this compatibility commitment. Replay checks consistency and does not authenticate the producer.
