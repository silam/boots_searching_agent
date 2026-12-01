import unittest
from pathlib import Path

from app.core.config import Settings


class SettingsPathsTest(unittest.TestCase):
    def test_raw_dir_is_project_data_directory_with_synchronous_file_checks(self):
        raw_dir = Settings().raw_dir

        self.assertEqual(raw_dir, Path(__file__).resolve().parent.parent / "data" / "raw")
        self.assertIs((raw_dir / "nonexistent-file").is_file(), False)


if __name__ == "__main__":
    unittest.main()
