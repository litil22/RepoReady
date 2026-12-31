#!/usr/bin/env python3
"""Read-only, dependency-free repository readiness checks."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "0.2.0"
# Preserve the original 0.1 public API and strict-mode checklist.
CHECKS = [
    ("README.md", "Add a project overview and usage instructions."),
    ("LICENSE", "Add a license explaining how others may use your code."),
    ("CONTRIBUTING.md", "Explain how people can contribute."),
    ("CODE_OF_CONDUCT.md", "Define expectations for community behavior."),
    ("tests", "Add automated tests for important functionality."),
]

@dataclass(frozen=True)
class Finding:
    id: str
    status: str
    severity: str
    evidence: str
    recommendation: str


def _safe_file(root: Path, name: str) -> Path | None:
    """Do not follow paths that escape the inspected repository."""
    candidate = root / name
    try:
        if candidate.is_file() and candidate.resolve().is_relative_to(root):
            return candidate
    except (OSError, RuntimeError):
        pass
    return None


def _first(root: Path, names: tuple[str, ...]) -> str:
    return next((name for name in names if _safe_file(root, name)), "")


def _directory_files(root: Path, name: str, suffixes: tuple[str, ...]) -> list[str]:
    directory = root / name
    try:
        if not directory.is_dir() or directory.is_symlink() or not directory.resolve().is_relative_to(root):
            return []
        return sorted(str(p.relative_to(root).as_posix()) for p in directory.iterdir()
                      if p.suffix in suffixes and not p.is_symlink() and p.is_file())
    except (OSError, RuntimeError):
        return []


def _matches_test_filename(name: str) -> bool:
    """Filter conventional Python and Go test files, not setup/helper modules."""
    path = Path(name)
    if path.suffix == ".py":
        # unittest defaults to test*.py; pytest also recognizes *_test.py.
        return path.stem.startswith("test") or path.stem.endswith("_test")
    if path.suffix == ".go":
        return path.stem.endswith("_test")
    # Preserve existing JavaScript/TypeScript and Rust directory conventions.
    return True


def audit(root: Path) -> list[Finding]:
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Not a directory: {root}")
    out: list[Finding] = []

    def add(check: str, present: str, severity: str, recommendation: str) -> None:
        out.append(Finding(check, "pass" if present else "missing", severity, present, recommendation if not present else ""))

    add("readme", _first(root, ("README.md", "README.rst", "README.txt", "README")),
        "error", "Add a README with purpose, setup, and a working example.")
    add("license", _first(root, ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")),
        "error", "Choose a license appropriate to the project and include its full text.")
    add("contributing", _first(root, ("CONTRIBUTING.md", ".github/CONTRIBUTING.md", "docs/CONTRIBUTING.md")),
        "warning", "Document how to report bugs, run tests, and submit patches.")
    add("conduct", _first(root, ("CODE_OF_CONDUCT.md", ".github/CODE_OF_CONDUCT.md", "docs/CODE_OF_CONDUCT.md")),
        "info", "Document community expectations and a reporting route.")
    add("changelog", _first(root, ("CHANGELOG.md", "CHANGELOG", "HISTORY.md")),
        "info", "Record user-visible changes in a changelog or release notes.")
    add("security", _first(root, ("SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md")),
        "info", "Explain how to report vulnerabilities responsibly.")

    python_manifest = _first(root, ("pyproject.toml", "setup.py", "setup.cfg", "requirements.txt"))
    node_manifest = _first(root, ("package.json",))
    go_manifest = _first(root, ("go.mod",))
    rust_manifest = _first(root, ("Cargo.toml",))
    manifests = ", ".join(filter(None, (python_manifest, node_manifest, go_manifest, rust_manifest)))
    out.append(Finding("dependency-config", "pass" if manifests else "not_applicable",
                       "warning", manifests, "" if manifests else "No recognized manifest; for code projects, document runtime and dependencies."))
    if node_manifest:
        lockfile = _first(root, ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb"))
        add("node-lockfile", lockfile, "warning", "Consider committing a lockfile for reproducible application installs.")

    tests = _directory_files(root, "tests", (".py", ".js", ".ts", ".go", ".rs"))
    tests += _directory_files(root, "test", (".py", ".js", ".ts", ".go", ".rs"))
    tests += _directory_files(root, "__tests__", (".js", ".ts"))
    # Python commonly keeps tests beside implementation files, too.
    tests += _directory_files(root, ".", (".py",))
    tests = [name for name in tests if _matches_test_filename(name)]
    # Go commonly keeps tests beside implementation files.
    if go_manifest:
        try:
            tests += sorted(p.name for p in root.glob("*_test.go") if not p.is_symlink() and p.is_file())
        except OSError:
            pass
    add("tests", ", ".join(sorted(set(tests))[:5]), "warning",
        "Add automated test files; the checker looks for common top-level test layouts.")
    ci = _directory_files(root, ".github/workflows", (".yml", ".yaml"))
    other_ci = _first(root, (".gitlab-ci.yml", "Jenkinsfile", ".circleci/config.yml", "azure-pipelines.yml"))
    add("ci-config", ", ".join(ci[:5]) or other_ci, "warning",
        "Add a CI configuration to run the project's tests on changes.")
    return out


def inspect_repository(root: Path | str) -> list[tuple[str, bool, str]]:
    """Original 0.1 API: exact-name file/directory presence checks."""
    root = Path(root).expanduser().resolve()
    return [(name, (root / name).is_dir() if name == "tests" else bool(_safe_file(root, name)), suggestion)
            for name, suggestion in CHECKS]


def _summary(items: list[Finding]) -> dict[str, int]:
    return {status: sum(item.status == status for item in items)
            for status in ("pass", "missing", "not_applicable")}


def format_report(items: list[Finding], fmt: str) -> str:
    if fmt == "json":
        return json.dumps({"schema_version": 1, "tool_version": __version__,
                           "summary": _summary(items), "findings": [asdict(x) for x in items]},
                          ensure_ascii=False, indent=2)
    lines = ["# RepoReady report" if fmt == "markdown" else "RepoReady report"]
    for item in items:
        label = f"[{item.status.upper()}] {item.id}"
        detail = item.evidence or item.recommendation
        lines.append(f"{'- ' if fmt == 'markdown' else ''}{label}: {detail}")
    counts = _summary(items)
    lines.append(f"Summary: {counts['pass']} present, {counts['missing']} missing, "
                 f"{counts['not_applicable']} not applicable.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default=".", help="Local repository directory")
    parser.add_argument("--format", choices=("text", "json", "markdown"), default="text")
    parser.add_argument("--fail-on", choices=("none", "error", "warning", "info"), default="none",
                        help="Return exit code 1 for missing checks at or above this severity")
    parser.add_argument("--json", action="store_true", help="Legacy JSON report (includes absolute repository path)")
    parser.add_argument("--strict", action="store_true", help="Legacy five-check strict mode")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        items = audit(Path(args.path))
    except (ValueError, OSError, RuntimeError) as exc:
        parser.error(str(exc))
    if args.json or args.strict:
        root = Path(args.path).expanduser().resolve()
        legacy = inspect_repository(root)
        present = sum(ok for _, ok, _ in legacy)
        missing = len(legacy) - present
        if args.json:
            print(json.dumps({"path": str(root), "present": present, "missing": missing,
                              "checks": [{"name": n, "present": ok, "suggestion": msg}
                                         for n, ok, msg in legacy]}, ensure_ascii=False))
        elif args.strict:
            for name, ok, msg in legacy:
                print(f"[OK] {name}" if ok else f"[MISSING] {name} - {msg}")
            print(f"Summary: {present} present, {missing} missing.")
        return int(args.strict and missing > 0)
    print(format_report(items, args.format))
    rank = {"info": 1, "warning": 2, "error": 3}
    if args.fail_on != "none":
        threshold = rank[args.fail_on]
        if any(x.status == "missing" and rank[x.severity] >= threshold for x in items):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
