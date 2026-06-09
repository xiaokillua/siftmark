import json
import unittest

from siftmark.parser import parse_html


HTML = """
<!doctype html>
<html>
  <head>
    <title>Example Research Page</title>
    <meta name="description" content="A tiny page for parser tests.">
    <link rel="canonical" href="/canonical">
    <script type="application/ld+json">{"@type": "Article", "headline": "Example"}</script>
  </head>
  <body>
    <h1>Main Heading</h1>
    <p>This paragraph contains enough text to become a readable block for an agent.</p>
    <a href="/next">Next page</a>
    <img src="/image.png" alt="Sample image">
  </body>
</html>
"""


class ParserTests(unittest.TestCase):
    def test_parse_html_extracts_agent_context(self):
        page = parse_html(HTML, url="https://example.com/start", final_url="https://example.com/start")

        self.assertEqual(page.title, "Example Research Page")
        self.assertEqual(page.description, "A tiny page for parser tests.")
        self.assertEqual(page.canonical, "https://example.com/canonical")
        self.assertEqual(page.headings["h1"], ["Main Heading"])
        self.assertIn("readable block", page.text)
        self.assertEqual(page.links[0].url, "https://example.com/next")
        self.assertTrue(page.links[0].internal)
        self.assertEqual(page.images[0].url, "https://example.com/image.png")
        self.assertEqual(page.json_ld[0]["@type"], "Article")
        self.assertIn("# Example Research Page", page.markdown)

    def test_page_dict_is_json_serializable(self):
        page = parse_html(HTML, url="https://example.com/start")
        payload = json.dumps(page.to_dict())
        self.assertIn("Example Research Page", payload)


if __name__ == "__main__":
    unittest.main()
