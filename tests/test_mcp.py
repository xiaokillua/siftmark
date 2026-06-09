import json
import unittest

from siftmark.mcp import handle_message


class McpTests(unittest.TestCase):
    def test_initialize(self):
        response = handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"})

        self.assertEqual(response["result"]["serverInfo"]["name"], "siftmark")
        self.assertIn("tools", response["result"]["capabilities"])

    def test_tools_list(self):
        response = handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tool_names = {tool["name"] for tool in response["result"]["tools"]}

        self.assertIn("siftmark_fetch", tool_names)
        self.assertIn("siftmark_crawl", tool_names)
        self.assertIn("siftmark_skill", tool_names)

    def test_skill_tool(self):
        response = handle_message(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "siftmark_skill", "arguments": {"target": "codex"}},
            }
        )

        text = response["result"]["content"][0]["text"]
        self.assertIn("Target compatibility: codex", text)
        self.assertIn("siftmark mcp", text)

    def test_fetch_tool_file_url(self):
        response = handle_message(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "siftmark_fetch",
                    "arguments": {
                        "url": "file:///tmp/siftmark-missing.html",
                        "ignore_robots": True,
                    },
                },
            }
        )

        self.assertTrue(response["result"]["isError"])
        self.assertTrue(json.dumps(response))


if __name__ == "__main__":
    unittest.main()
