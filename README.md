# RepoReady

A dependency-free Python CLI that checks whether a local repository contains common open-source project files.

## Quick start

Use Python 3.11 or newer (CI matrix: 3.11 and 3.13). Clone this repository and run:

```sh
python repoready.py .
python repoready.py /path/to/project --json --strict
```

Checks README.md, LICENSE, CONTRIBUTING.md, CODE_OF_CONDUCT.md and a tests directory. The check verifies presence and type, not quality or legal compliance. No network requests, accounts, credentials or API tokens are needed.

## Exit codes

- 0: report completed (or all checks passed with --strict)
- 1: missing checks when --strict is enabled
- 2: invalid command line or directory

## Development

```sh
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidance.

## License

MIT. See [LICENSE](LICENSE).
