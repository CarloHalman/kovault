"""The plugin folder is distributed on its own, so it carries its own copy of LICENSE and NOTICE.
The copies must match the files at the repository root."""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class LicenseCopies(unittest.TestCase):
    def test_plugin_copies_match_root(self):
        for name in ("LICENSE", "NOTICE"):
            with self.subTest(file=name):
                copy = ROOT / "plugin" / name
                self.assertTrue(copy.is_file(), f"plugin/{name} is missing")
                self.assertEqual(copy.read_bytes(), (ROOT / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
