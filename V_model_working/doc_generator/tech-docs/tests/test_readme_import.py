"""README inventory parsing is intentionally strict about missing and duplicate entries."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from techdocs.config import ConfigError
from techdocs.readme_import import inventory


class ReadmeImportTest(unittest.TestCase):
    def parse(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            path.write_text(content, encoding="utf-8")
            return inventory(path)

    def test_acceptance_skip_and_plain_entries(self):
        self.assertEqual(
            self.parse("Specification:\n- SW_User_Requirement\nTest:\n"
                       "SW_Acceptance_Test: tạm thời skip\nSW_Intergration_Test\n"),
            [("SW_User_Requirement", False), ("SW_Acceptance_Test", True),
             ("SW_Intergration_Test", False)],
        )

    def test_duplicate_is_rejected(self):
        with self.assertRaisesRegex(ConfigError, "duplicate document"):
            self.parse("SW_Unit_Test\nSW_Unit_Test\n")

    def test_empty_inventory_is_rejected(self):
        with self.assertRaisesRegex(ConfigError, "no SW_\\* document"):
            self.parse("# Design\nNo document entries yet.\n")


if __name__ == "__main__":
    unittest.main()
