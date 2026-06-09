from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .crawler import CrawlOptions, crawl, write_bundle
from .fetcher import DEFAULT_USER_AGENT, FetchError, FetchOptions, fetch_page
from .mcp import run_stdio
from .robots import RobotsCache
from .skill import TARGETS, generate_skill
from .ui import run_ui


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "fetch":
        return _fetch(args)
    if args.command == "crawl":
        return _crawl(args)
    if args.command == "skill":
        return _skill(args)
    if args.command == "mcp":
        return run_stdio()
    if args.command == "ui":
        return _ui(args)
    if args.command == "version":
        print(__version__)
        return 0

    parser.print_help()
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="siftmark",
        description="Turn public web pages into Markdown/JSON bundles for AI agents.",
    )
    subparsers = parser.add_subparsers(dest="command")

    fetch_parser = subparsers.add_parser("fetch", help="Fetch one URL and print Markdown or JSON.")
    fetch_parser.add_argument("url")
    fetch_parser.add_argument("-f", "--format", choices=["markdown", "json"], default="markdown")
    fetch_parser.add_argument("-o", "--output", help="Write output to a file instead of stdout.")
    fetch_parser.add_argument("--timeout", type=float, default=20.0)
    fetch_parser.add_argument("--max-bytes", type=int, default=1_500_000)
    fetch_parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT)
    fetch_parser.add_argument("--ignore-robots", action="store_true", help="Skip robots.txt check.")
    fetch_parser.add_argument("--insecure", action="store_true", help="Disable TLS verification.")

    crawl_parser = subparsers.add_parser("crawl", help="Crawl a small same-domain bundle.")
    crawl_parser.add_argument("url")
    crawl_parser.add_argument("-o", "--output", default="siftmark-bundle")
    crawl_parser.add_argument("--depth", type=int, default=1)
    crawl_parser.add_argument("--max-pages", type=int, default=10)
    crawl_parser.add_argument("--delay", type=float, default=0.5)
    crawl_parser.add_argument("--timeout", type=float, default=20.0)
    crawl_parser.add_argument("--max-bytes", type=int, default=1_500_000)
    crawl_parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT)
    crawl_parser.add_argument("--external", action="store_true", help="Allow crawling off-domain links.")
    crawl_parser.add_argument("--ignore-robots", action="store_true", help="Skip robots.txt check.")
    crawl_parser.add_argument("--insecure", action="store_true", help="Disable TLS verification.")

    skill_parser = subparsers.add_parser("skill", help="Generate an agent skill that teaches agents SiftMark.")
    skill_parser.add_argument("--target", choices=sorted(TARGETS), default="generic")
    skill_parser.add_argument("-o", "--output", default="skills/siftmark-web-research")

    subparsers.add_parser("mcp", help="Run a stdio MCP server for agent clients.")

    ui_parser = subparsers.add_parser("ui", help="Run a local browser research console.")
    ui_parser.add_argument("--host", default="127.0.0.1")
    ui_parser.add_argument("--port", type=int, default=8765)
    ui_parser.add_argument("--no-open", action="store_true", help="Do not open the browser automatically.")

    subparsers.add_parser("version", help="Print the SiftMark version.")
    return parser


def _fetch(args: argparse.Namespace) -> int:
    options = FetchOptions(
        timeout=args.timeout,
        max_bytes=args.max_bytes,
        user_agent=args.user_agent,
        verify_tls=not args.insecure,
    )
    if not args.ignore_robots:
        decision = RobotsCache(args.user_agent).allowed(args.url)
        if not decision.allowed:
            print(f"Blocked by robots.txt: {args.url} ({decision.robots_url})", file=sys.stderr)
            return 2

    try:
        page = fetch_page(args.url, options)
    except FetchError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.format == "json":
        output = json.dumps(page.to_dict(), ensure_ascii=False, indent=2) + "\n"
    else:
        output = page.markdown
    _emit(output, args.output)
    return 0


def _crawl(args: argparse.Namespace) -> int:
    options = CrawlOptions(
        max_pages=args.max_pages,
        depth=args.depth,
        same_domain_only=not args.external,
        delay=args.delay,
        respect_robots=not args.ignore_robots,
        fetch=FetchOptions(
            timeout=args.timeout,
            max_bytes=args.max_bytes,
            user_agent=args.user_agent,
            verify_tls=not args.insecure,
        ),
    )
    result = crawl(args.url, options)
    output = write_bundle(result, args.output)
    print(f"Wrote {len(result.pages)} pages to {output}")
    if result.skipped:
        print(f"Skipped {len(result.skipped)} URL(s)", file=sys.stderr)
    if result.errors:
        print(f"Errors: {len(result.errors)} URL(s)", file=sys.stderr)
        for error in result.errors[:5]:
            print(f"- {error['url']}: {error['error']}", file=sys.stderr)
        return 1
    return 0


def _skill(args: argparse.Namespace) -> int:
    path = generate_skill(args.target, args.output)
    print(f"Wrote {path}")
    return 0


def _ui(args: argparse.Namespace) -> int:
    run_ui(args.host, args.port, open_browser=not args.no_open)
    return 0


def _emit(output: str, destination: str | None) -> None:
    if destination:
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
