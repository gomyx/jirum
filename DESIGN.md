# jirum design notes

These design notes explain why jirum keeps its key shadow report sorted, small and free of runtime dependencies.

Covers key shadow for TOML files. Out of scope: everything else.

- Reproducible output, ordered findings.
- Offline, no packages beyond the standard library.
- Inline tables cannot span multiple lines in TOML 1.0, so this case is handled explicitly.
