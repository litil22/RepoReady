import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from repoready import CHECKS, inspect_repository, main


class RepoReadyTests(unittest.TestCase):
    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(any(ok for _, ok, _ in inspect_repository(tmp)))

    def test_complete_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, _ in CHECKS:
                if name == "tests":
                    (root / name).mkdir()
                else:
                    (root / name).touch()
            self.assertTrue(all(ok for _, ok, _ in inspect_repository(root)))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([tmp, "--strict"]), 0)

    def test_wrong_types(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").mkdir()
            (root / "tests").touch()
            self.assertFalse(any(ok for _, ok, _ in inspect_repository(root)))

    def test_json_and_strict(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                status = main([tmp, "--json", "--strict"])
            self.assertEqual(status, 1)
            self.assertEqual(json.loads(output.getvalue())["missing"], len(CHECKS))

    def test_invalid_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                main([str(Path(tmp) / "missing")])
            self.assertEqual(exc.exception.code, 2)
