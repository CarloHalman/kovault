"""#173: the embedding compose file pins the ollama image to an exact version."""
import re
import unittest
from pathlib import Path

COMPOSE = Path(__file__).resolve().parents[2] / "embedding/docker-compose.yml"


class OllamaPin(unittest.TestCase):
    def test_the_image_is_an_exact_release(self):
        images = re.findall(r"^\s*image:\s*(\S+)", COMPOSE.read_text(), re.M)
        self.assertEqual(len(images), 1)
        self.assertRegex(images[0], r"^ollama/ollama:\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
