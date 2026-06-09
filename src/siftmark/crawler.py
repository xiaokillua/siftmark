from __future__ import annotations

import csv
import json
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from .fetcher import DEFAULT_USER_AGENT, FetchError, FetchOptions, fetch_page
from .models import Page
from .robots import RobotsCache
from .utils import is_http_url, same_domain, slug_for_url, write_text


@dataclass(frozen=True)
class CrawlOptions:
    max_pages: int = 10
    depth: int = 1
    same_domain_only: bool = True
    delay: float = 0.5
    respect_robots: bool = True
    fetch: FetchOptions = FetchOptions()


@dataclass
class CrawlResult:
    pages: list[Page]
    skipped: list[dict[str, str]]
    errors: list[dict[str, str]]

    def to_dict(self) -> dict[str, object]:
        return {
            "pages": [page.to_dict() for page in self.pages],
            "skipped": self.skipped,
            "errors": self.errors,
        }


def crawl(start_url: str, options: CrawlOptions | None = None) -> CrawlResult:
    options = options or CrawlOptions()
    queue: deque[tuple[str, int]] = deque([(start_url, 0)])
    seen: set[str] = set()
    pages: list[Page] = []
    skipped: list[dict[str, str]] = []
    errors: list[dict[str, str]] = []
    robots = RobotsCache(options.fetch.user_agent or DEFAULT_USER_AGENT)

    while queue and len(pages) < options.max_pages:
        url, current_depth = queue.popleft()
        if url in seen:
            continue
        seen.add(url)

        if options.respect_robots:
            decision = robots.allowed(url)
            if not decision.allowed:
                skipped.append({"url": url, "reason": decision.reason, "robots_url": decision.robots_url})
                continue

        try:
            page = fetch_page(url, options.fetch)
        except FetchError as exc:
            errors.append({"url": url, "error": str(exc)})
            continue

        pages.append(page)
        if current_depth < options.depth:
            for link in page.links:
                target = link.url
                if not is_http_url(target):
                    continue
                if options.same_domain_only and not same_domain(start_url, target):
                    continue
                if target not in seen:
                    queue.append((target, current_depth + 1))

        if queue and options.delay > 0:
            time.sleep(options.delay)

    return CrawlResult(pages=pages, skipped=skipped, errors=errors)


def write_bundle(result: CrawlResult, output_dir: str | Path) -> Path:
    output_path = Path(output_dir)
    pages_dir = output_path / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)

    used_slugs: set[str] = set()
    jsonl_lines: list[str] = []
    for index, page in enumerate(result.pages, start=1):
        slug = slug_for_url(page.final_url, fallback=f"page-{index}")
        if slug in used_slugs:
            slug = f"{slug}-{index}"
        used_slugs.add(slug)

        write_text(pages_dir / f"{slug}.md", page.markdown)
        write_text(pages_dir / f"{slug}.json", json.dumps(page.to_dict(), ensure_ascii=False, indent=2))
        jsonl_lines.append(json.dumps(page.to_dict(), ensure_ascii=False))

    write_text(output_path / "pages.jsonl", "\n".join(jsonl_lines) + ("\n" if jsonl_lines else ""))
    write_text(output_path / "index.json", json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    _write_links_csv(result, output_path / "links.csv")
    write_text(output_path / "README.md", _bundle_readme(result))
    return output_path


def _write_links_csv(result: CrawlResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["source", "text", "url", "internal"])
        writer.writeheader()
        for page in result.pages:
            for link in page.links:
                writer.writerow(
                    {
                        "source": page.final_url,
                        "text": link.text,
                        "url": link.url,
                        "internal": str(link.internal).lower(),
                    }
                )


def _bundle_readme(result: CrawlResult) -> str:
    lines = [
        "# SiftMark Bundle",
        "",
        f"- Pages: {len(result.pages)}",
        f"- Skipped: {len(result.skipped)}",
        f"- Errors: {len(result.errors)}",
        "",
        "## Files",
        "",
        "- `pages/*.md`: clean Markdown for humans and LLM prompts",
        "- `pages/*.json`: full extracted page metadata",
        "- `pages.jsonl`: one page per line for pipelines",
        "- `links.csv`: source-to-link map",
        "- `index.json`: complete crawl result",
    ]
    return "\n".join(lines) + "\n"
