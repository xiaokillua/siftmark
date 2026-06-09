# SiftMark MCP Server

SiftMark includes a zero-dependency stdio MCP server:

```bash
siftmark mcp
```

It exposes three tools:

- `siftmark_fetch`: fetch one public page as Markdown or JSON
- `siftmark_crawl`: create a small same-domain research bundle
- `siftmark_skill`: return a portable agent skill prompt

## Generic Client Config

Use this shape for MCP clients that support stdio servers:

```json
{
  "mcpServers": {
    "siftmark": {
      "command": "siftmark",
      "args": ["mcp"]
    }
  }
}
```

If `siftmark` is not on the client's PATH, use Python directly from the repository:

```json
{
  "mcpServers": {
    "siftmark": {
      "command": "python3",
      "args": ["-m", "siftmark", "mcp"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/siftmark/src"
      }
    }
  }
}
```

## Responsible Use

The MCP server follows the same boundaries as the CLI. Use it for public pages you are allowed to access, respect robots.txt by default, and avoid private, paywalled, login-only, or protected pages unless you have explicit permission and configure the tool accordingly.
