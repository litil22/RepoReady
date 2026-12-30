import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from repoready import audit, format_report, inspect_repository

CLI = Path(__file__).resolve().parents[1] / "repoready.py"

class RepoReadyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def create(self, path, content="sample"):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def checks(self):
        return {x.id: x for x in audit(self.root)}

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(CLI), str(self.root), *args],
                              capture_output=True, text=True, check=False)

    def test_empty(self):
        result = self.checks()
        self.assertEqual(result["readme"].status, "missing")
        self.assertEqual(result["license"].severity, "error")
        self.assertEqual(result["dependency-config"].status, "not_applicable")

    def test_alternative_names(self):
        for name in ("README.rst", "COPYING", ".github/CONTRIBUTING.md"):
            self.create(name)
        checks = self.checks()
        self.assertEqual(checks["readme"].evidence, "README.rst")
        self.assertEqual(checks["license"].status, "pass")
        self.assertEqual(checks["contributing"].status, "pass")

    def test_nested_tests_ci_and_manifest(self):
        for name in ("pyproject.toml", "tests/test_app.py", ".github/workflows/test.yml"):
            self.create(name)
        checks = self.checks()
        for name in ("dependency-config", "tests", "ci-config"):
            self.assertEqual(checks[name].status, "pass")

    def test_empty_test_directory_is_not_presence(self):
        (self.root / "tests").mkdir()
        self.assertEqual(self.checks()["tests"].status, "missing")

    def test_node_lockfile(self):
        self.create("package.json", "{}")
        self.assertEqual(self.checks()["node-lockfile"].status, "missing")
        self.create("pnpm-lock.yaml")
        self.assertEqual(self.checks()["node-lockfile"].status, "pass")

    def test_go_root_tests(self):
        self.create("go.mod")
        self.create("app_test.go")
        self.assertEqual(self.checks()["tests"].status, "pass")

    def test_json_deterministic(self):
        self.create("README.md")
        a = format_report(audit(self.root), "json")
        b = format_report(audit(self.root), "json")
        self.assertEqual(a, b)
        body = json.loads(a)
        self.assertEqual(body["schema_version"], 1)
        self.assertEqual(sum(body["summary"].values()), len(body["findings"]))
        self.assertNotIn(str(self.root), a)

    def test_cli_default_nonblocking(self):
        self.assertEqual(self.run_cli().returncode, 0)

    def test_fail_on_errors(self):
        self.assertEqual(self.run_cli("--fail-on", "error").returncode, 1)
        self.create("README.md")
        self.create("LICENSE")
        self.assertEqual(self.run_cli("--fail-on", "error").returncode, 0)
        self.assertEqual(self.run_cli("--fail-on", "warning").returncode, 1)

    def test_cli_json_and_markdown(self):
        result = self.run_cli("--format", "json")
        self.assertEqual(result.returncode, 0)
        self.assertIn("findings", json.loads(result.stdout))
        self.assertTrue(self.run_cli("--format", "markdown").stdout.startswith("# RepoReady"))

    def test_symlink_outside_is_not_used(self):
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "README.md"
            external.write_text("external", encoding="utf-8")
            try:
                (self.root / "README.md").symlink_to(external)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            self.assertEqual(self.checks()["readme"].status, "missing")

    def test_invalid_path(self):
        self.assertRaises(ValueError, audit, self.root / "missing")
        proc = subprocess.run([sys.executable, str(CLI), str(self.root / "missing")],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)

    def test_legacy_api(self):
        self.create("README.md")
        self.assertEqual(inspect_repository(self.root)[0][:2], ("README.md", True))

if __name__ == "__main__":
    unittest.main()
