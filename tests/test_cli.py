import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from siftmark.cli import main


class CliTests(unittest.TestCase):
    def test_cli_fetch_file_url(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / "page.html"
            html.write_text(
                "<title>Hello</title><p>This is a long enough paragraph for SiftMark output.</p>",
                encoding="utf-8",
            )

            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = main(["fetch", html.as_uri(), "--ignore-robots"])

            self.assertEqual(code, 0)
            self.assertIn("# Hello", stdout.getvalue())

    def test_cli_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = main(["skill", "--target", "codex", "--output", str(Path(tmp) / "skill")])

            self.assertEqual(code, 0)
            self.assertTrue(Path(tmp, "skill", "SKILL.md").exists())
            self.assertIn("Wrote", stdout.getvalue())

    def test_cli_version(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = main(["version"])

        self.assertEqual(code, 0)
        self.assertIn("0.2.0", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
