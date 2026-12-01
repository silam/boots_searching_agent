import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent.parent


class IngestEnvironmentTest(unittest.TestCase):
    def test_loads_project_env_without_overriding_existing_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text("HF_TOKEN=test-token\n", encoding="utf-8")

            for existing, expected in ((None, "test-token"), ("existing-token", "existing-token")):
                with self.subTest(existing=existing), patch.dict(os.environ):
                    os.environ.pop("HF_TOKEN", None)
                    if existing is not None:
                        os.environ["HF_TOKEN"] = existing

                    def load_test_env(path):
                        self.assertEqual(path, ROOT / ".env")
                        return load_dotenv(env_file)

                    with patch("dotenv.load_dotenv", side_effect=load_test_env) as loader:
                        runpy.run_path(str(ROOT / "scripts" / "ingest.py"))

                    loader.assert_called_once()
                    self.assertEqual(os.environ.get("HF_TOKEN"), expected)
