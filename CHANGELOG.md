# Changelog

## Unreleased
- Fix false-positive test readiness from Python helper/setup modules and Go non-test source files. Recognize conventional Python test filenames at the repository root as well as in top-level test directories.

## 0.2.0
- Build on the repaired CLI with a richer, backward-compatible readiness report.
- Add a structured readiness audit, common manifest and CI detection, and optional Node lockfile guidance.
- Add text, JSON and Markdown output, severity thresholds and deterministic findings.
- Add local automated tests and document the scope and limitations.
