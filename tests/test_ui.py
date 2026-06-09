import unittest

from siftmark import ui


class UiTests(unittest.TestCase):
    def test_html_contains_console_hooks(self):
        self.assertIn("SiftMark Research Console", ui.HTML)
        self.assertIn("/api/${mode}", ui.HTML)
        self.assertIn("fetchBtn", ui.HTML)
        self.assertIn("crawlBtn", ui.HTML)

    def test_api_fetch_requires_url(self):
        with self.assertRaises(ValueError) as error:
            ui._api_fetch({})

        self.assertIn("Missing required field", str(error.exception))


if __name__ == "__main__":
    unittest.main()
