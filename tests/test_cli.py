import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CLITests(unittest.TestCase):
    def test_headless_demo_does_not_create_data(self):
        root = str(Path(__file__).resolve().parents[1])
        with tempfile.TemporaryDirectory() as directory:
            import os
            env = dict(os.environ, PYTHONPATH=root, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
            result = subprocess.run(
                [sys.executable, "-m", "face_capture", "--headless-demo"],
                cwd=directory, env=env, text=True, capture_output=True,
                check=True, encoding="utf-8", errors="replace",
            )
            self.assertIn("compatível=True", result.stdout)
            self.assertIn("compatível=False", result.stdout)
            self.assertEqual(list(Path(directory).iterdir()), [])
