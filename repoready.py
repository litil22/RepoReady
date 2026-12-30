#!/usr/bin/env python3
"""Check a local repository for essential open-source project files."""
import argparse
import json
from pathlib import Path

CHECKS = [
    ("README.md", "Add a project overview and usage instructions."),
    ("LICENSE", "Add a license explaining how others may use your code."),
    ("CONTRIBUTING.md", "Explain how people can contribute."),
    ("CODE_OF_CONDUCT.md", "Define expectations for community behavior."),
    ("tests", "Add automated tests for important functionality."),
]


def inspect_repository(root):
    """Return (name, present, suggestion) tuples for a local directory."""
    root = Path(root)
    return [
        (name, (root / name).is_dir() if name == "tests" else
         (root / name).is_file(), suggestion)
        for name, suggestion in CHECKS
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable results.")
    parser.add_argument("--strict", action="store_true", help="Exit 1 when checks fail.")
    args = parser.parse_args(argv)
    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        parser.error(f"Not a directory: {root}")
    results = inspect_repository(root)
    present = sum(ok for _, ok, _ in results)
    missing = len(results) - present
    if args.json:
        print(json.dumps({"path": str(root), "present": present, "missing": missing,
                          "checks": [{"name": n, "present": ok, "suggestion": s}
                                     for n, ok, s in results]}, ensure_ascii=False))
    else:
        print(f"RepoReady report: {root}")
        for name, ok, suggestion in results:
            print(f"[OK] {name}" if ok else f"[MISSING] {name} - {suggestion}")
        print(f"Summary: {present} present, {missing} missing.")
    return int(args.strict and missing > 0)


if __name__ == "__main__":
    raise SystemExit(main())
