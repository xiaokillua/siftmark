import tempfile
import unittest
from pathlib import Path

from siftmark.skill import generate_skill


class SkillTests(unittest.TestCase):
    def test_generate_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = generate_skill("openclaw", Path(tmp) / "skill")

            text = path.read_text(encoding="utf-8")
            self.assertIn("SiftMark Web Research", text)
            self.assertIn("siftmark fetch", text)
            self.assertIn("siftmark mcp", text)
            self.assertIn("siftmark ui", text)
            self.assertIn("Target compatibility: openclaw", text)


if __name__ == "__main__":
    unittest.main()
