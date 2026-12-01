"""#176: .env.example does not claim that its defaults match someone's running vault."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "docker/.env.example").read_text()


class EnvExample(unittest.TestCase):
    def test_no_claim_about_a_running_vault(self):
        self.assertNotIn("running vault", TEXT)

    def test_the_defaults_are_still_there(self):
        self.assertIn("KOVAULT_EMBED_DIMS=1024", TEXT)


if __name__ == "__main__":
    unittest.main()
