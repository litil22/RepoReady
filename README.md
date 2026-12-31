# RepoReady

A small, offline Python CLI that gives new open-source maintainers a practical checklist of missing repository essentials. It checks local paths only, never runs project code, never installs dependencies and never sends repository data anywhere.

## Quick start
Python 3.11+; no external libraries.

```sh
git clone https://github.com/litil22/RepoReady.git
cd RepoReady
python repoready.py .
python repoready.py /path/to/project --format json
python repoready.py . --format markdown --fail-on error
```

Optional local installation: `python -m pip install .` then run `repoready .`.

Use `--format text|json|markdown` for terminals, automation or documentation. Use `--fail-on none|error|warning|info` to select a CI threshold. Exit code 0 means the command succeeded, 1 means a missing check met the selected threshold, and 2 means invalid input.

### Checks

| Check | Severity when absent | What it examines |
|---|---|---|
| README, license | Error | Common filenames |
| Contribution guide, tests, CI | Warning | Common locations; at least one recognized test/config file |
| Code of conduct, changelog, security policy | Info | Common documentation locations |
| Dependency configuration | Advisory | Recognized Python, Node, Go and Rust manifests |
| Node lockfile | Warning | Only when a package.json exists |

Legacy `--json` and `--strict` remain available for the original five-file checklist. Legacy JSON includes the absolute repository path; prefer `--format json` when sharing a report.

JSON output has schema version 1, tool version, counts and machine-readable findings. Paths reported are relative, not absolute. An omitted manifest is not treated as failure because a repository can contain documentation or a dependency-free script.

### Scope and limitations
RepoReady checks presence, not the quality or correctness of a file. It does not execute CI, prove tests pass, inspect vulnerabilities, or certify compliance.

Test and workflow discovery is intentionally shallow. Python files must match `test*.py` (unittest) or `*_test.py` (pytest), and Go files must match `*_test.go`; these rules avoid treating setup or helper modules alone as test evidence. Python test filenames are checked at the repository root and directly inside `test/` and `tests/`; Go tests are checked in those directories and next to a root `go.mod`. JavaScript/TypeScript and Rust retain their existing directory-based heuristics. Custom names, nested suites, and test contents are not inspected. The legacy five-check checklist still tests for the presence of a `tests/` directory, not individual test filenames.

An existing file or CI config is not a guarantee of software quality.

## Development
```sh
python -m unittest discover -s tests -v
python repoready.py . --fail-on error
```
See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
MIT licensed; see [LICENSE](LICENSE).
