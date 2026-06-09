from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path
from typing import Any, BinaryIO

from . import __version__
from .crawler import CrawlOptions, crawl, write_bundle
from .fetcher import DEFAULT_USER_AGENT, FetchError, FetchOptions, fetch_page
from .robots import RobotsCache
from .skill import TARGETS, skill_markdown

PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "siftmark_fetch",
        "description": "Fetch one public HTML page and return clean Markdown or extracted JSON.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Public http(s) or file URL to fetch."},
                "format": {"type": "string", "enum": ["markdown", "json"], "default": "markdown"},
                "ignore_robots": {"type": "boolean", "default": False},
                "insecure": {"type": "boolean", "default": False},
                "timeout": {"type": "number", "default": 20},
                "max_bytes": {"type": "integer", "default": 1500000},
            },
            "required": ["url"],
        },
    },
    {
        "name": "siftmark_crawl",
        "description": "Crawl a small public same-domain site bundle for agent research.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Starting public URL."},
                "depth": {"type": "integer", "default": 1, "minimum": 0},
                "max_pages": {"type": "integer", "default": 10, "minimum": 1},
                "same_domain_only": {"type": "boolean", "default": True},
                "delay": {"type": "number", "default": 0.5},
                "ignore_robots": {"type": "boolean", "default": False},
                "insecure": {"type": "boolean", "default": False},
                "timeout": {"type": "number", "default": 20},
                "max_bytes": {"type": "integer", "default": 1500000},
                "output_dir": {
                    "type": "string",
                    "description": "Optional directory to write Markdown, JSON, JSONL, and CSV files.",
                },
            },
            "required": ["url"],
        },
    },
    {
        "name": "siftmark_skill",
        "description": "Return a portable SiftMark agent skill for OpenClaw, Hermes, Codex, or Claude Code.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "enum": sorted(TARGETS), "default": "generic"},
            },
        },
    },
]


def handle_message(message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    request_id = message.get("id")

    if method == "initialize":
        return _response(
            request_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "siftmark", "version": __version__},
            },
        )
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return _response(request_id, {"tools": TOOLS})
    if method == "tools/call":
        params = message.get("params") or {}
        try:
            return _response(request_id, _call_tool(params))
        except Exception as exc:  # pragma: no cover - defensive stdio boundary
            return _response(request_id, _text_result(str(exc), is_error=True))

    if request_id is None:
        return None
    return _error(request_id, -32601, f"Method not found: {method}")


def run_stdio(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    input_stream = stdin or sys.stdin.buffer
    output_stream = stdout or sys.stdout.buffer
    while True:
        try:
            message = read_message(input_stream)
        except EOFError:
            return 0
        except Exception:
            traceback.print_exc(file=sys.stderr)
            return 1
        response = handle_message(message)
        if response is not None:
            write_message(output_stream, response)


def read_message(stream: BinaryIO) -> dict[str, Any]:
    first_line = stream.readline()
    if not first_line:
        raise EOFError
    if first_line.lstrip().startswith(b"{"):
        return json.loads(first_line.decode("utf-8"))

    headers: dict[str, str] = {}
    line = first_line
    while line not in {b"\r\n", b"\n", b""}:
        name, _sep, value = line.decode("ascii").partition(":")
        headers[name.strip().lower()] = value.strip()
        line = stream.readline()
    if not line:
        raise EOFError

    content_length = int(headers.get("content-length", "0"))
    if content_length <= 0:
        raise ValueError("Missing Content-Length header")
    body = stream.read(content_length)
    return json.loads(body.decode("utf-8"))


def write_message(stream: BinaryIO, message: dict[str, Any]) -> None:
    body = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
    stream.write(header + body)
    stream.flush()


def _call_tool(params: dict[str, Any]) -> dict[str, Any]:
    name = params.get("name")
    arguments = params.get("arguments") or {}
    if name == "siftmark_fetch":
        return _tool_fetch(arguments)
    if name == "siftmark_crawl":
        return _tool_crawl(arguments)
    if name == "siftmark_skill":
        target = str(arguments.get("target", "generic")).lower()
        return _text_result(skill_markdown(target))
    raise ValueError(f"Unknown tool: {name}")


def _tool_fetch(arguments: dict[str, Any]) -> dict[str, Any]:
    url = _required(arguments, "url")
    options = _fetch_options(arguments)
    if not bool(arguments.get("ignore_robots", False)):
        decision = RobotsCache(options.user_agent).allowed(url)
        if not decision.allowed:
            return _text_result(f"Blocked by robots.txt: {url} ({decision.robots_url})", is_error=True)
    try:
        page = fetch_page(url, options)
    except FetchError as exc:
        return _text_result(str(exc), is_error=True)

    if arguments.get("format", "markdown") == "json":
        return _text_result(json.dumps(page.to_dict(), ensure_ascii=False, indent=2))
    return _text_result(page.markdown)


def _tool_crawl(arguments: dict[str, Any]) -> dict[str, Any]:
    url = _required(arguments, "url")
    options = CrawlOptions(
        max_pages=int(arguments.get("max_pages", 10)),
        depth=int(arguments.get("depth", 1)),
        same_domain_only=bool(arguments.get("same_domain_only", True)),
        delay=float(arguments.get("delay", 0.5)),
        respect_robots=not bool(arguments.get("ignore_robots", False)),
        fetch=_fetch_options(arguments),
    )
    result = crawl(url, options)
    output_dir = arguments.get("output_dir")
    bundle_path: Path | None = write_bundle(result, output_dir) if output_dir else None
    summary = {
        "pages": len(result.pages),
        "skipped": result.skipped,
        "errors": result.errors,
        "bundle_path": str(bundle_path) if bundle_path else "",
        "items": [
            {
                "url": page.final_url,
                "title": page.title,
                "word_count": page.word_count,
                "markdown": page.markdown,
            }
            for page in result.pages
        ],
    }
    return _text_result(json.dumps(summary, ensure_ascii=False, indent=2), is_error=bool(result.errors))


def _fetch_options(arguments: dict[str, Any]) -> FetchOptions:
    return FetchOptions(
        timeout=float(arguments.get("timeout", 20.0)),
        max_bytes=int(arguments.get("max_bytes", 1_500_000)),
        user_agent=str(arguments.get("user_agent", DEFAULT_USER_AGENT)),
        verify_tls=not bool(arguments.get("insecure", False)),
    )


def _required(arguments: dict[str, Any], key: str) -> str:
    value = str(arguments.get(key, "")).strip()
    if not value:
        raise ValueError(f"Missing required argument: {key}")
    return value


def _text_result(text: str, *, is_error: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {"content": [{"type": "text", "text": text}]}
    if is_error:
        result["isError"] = True
    return result


def _response(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}
