from __future__ import annotations

import json
from html import escape
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

from .models import Image, Link, Page
from .utils import clean_text, normalize_url, same_domain, unique_preserve_order

SKIP_TAGS = {"style", "noscript", "template", "svg", "canvas"}
BLOCK_TAGS = {
    "article",
    "blockquote",
    "dd",
    "div",
    "dt",
    "figcaption",
    "li",
    "p",
    "pre",
    "section",
    "td",
    "th",
}


class ReadableHTMLParser(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title_parts: list[str] = []
        self.description = ""
        self.canonical = ""
        self.headings: dict[str, list[str]] = {f"h{i}": [] for i in range(1, 7)}
        self.blocks: list[str] = []
        self.links: list[Link] = []
        self.images: list[Image] = []
        self.json_ld_raw: list[str] = []

        self._skip_depth = 0
        self._in_title = False
        self._json_ld_depth = 0
        self._json_ld_parts: list[str] = []
        self._current_heading: tuple[str, list[str]] | None = None
        self._current_block: tuple[str, list[str]] | None = None
        self._current_link: tuple[str, str | None, list[str]] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attr_map = {key.lower(): value or "" for key, value in attrs}

        if tag == "script" and attr_map.get("type", "").lower() == "application/ld+json":
            self._json_ld_depth += 1
            self._json_ld_parts = []
            return

        if tag in SKIP_TAGS or tag == "script":
            self._skip_depth += 1
            return

        if self._skip_depth:
            return

        if tag == "title":
            self._in_title = True
            return

        if tag == "meta":
            name = attr_map.get("name", "").lower() or attr_map.get("property", "").lower()
            if name in {"description", "og:description", "twitter:description"}:
                self.description = self.description or clean_text(attr_map.get("content", ""))
            return

        if tag == "link" and "canonical" in attr_map.get("rel", "").lower():
            self.canonical = normalize_url(attr_map.get("href", ""), self.base_url)
            return

        if tag in self.headings:
            self._flush_block()
            self._current_heading = (tag, [])
            return

        if tag == "a":
            href = attr_map.get("href", "")
            if href:
                self._current_link = (normalize_url(href, self.base_url), attr_map.get("rel") or None, [])
            return

        if tag == "img":
            src = attr_map.get("src", "")
            if src:
                self.images.append(
                    Image(
                        alt=clean_text(attr_map.get("alt", "")),
                        url=normalize_url(src, self.base_url),
                    )
                )
            return

        if tag == "br" and self._current_block:
            self._current_block[1].append("\n")
            return

        if tag in BLOCK_TAGS and self._current_block is None:
            self._current_block = (tag, [])

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()

        if self._json_ld_depth and tag == "script":
            raw = "".join(self._json_ld_parts).strip()
            if raw:
                self.json_ld_raw.append(raw)
            self._json_ld_depth -= 1
            self._json_ld_parts = []
            return

        if tag in SKIP_TAGS or tag == "script":
            self._skip_depth = max(0, self._skip_depth - 1)
            return

        if self._skip_depth:
            return

        if tag == "title":
            self._in_title = False
            return

        if self._current_heading and tag == self._current_heading[0]:
            heading_tag, parts = self._current_heading
            text = clean_text(" ".join(parts))
            if text:
                self.headings[heading_tag].append(text)
            self._current_heading = None
            return

        if self._current_link and tag == "a":
            href, rel, parts = self._current_link
            text = clean_text(" ".join(parts))
            self.links.append(
                Link(
                    text=text or href,
                    url=href,
                    rel=rel,
                    internal=same_domain(self.base_url, href) if urlparse(href).scheme else False,
                )
            )
            self._current_link = None
            return

        if self._current_block and tag == self._current_block[0]:
            self._flush_block()

    def handle_data(self, data: str) -> None:
        if self._json_ld_depth:
            self._json_ld_parts.append(data)
            return
        if self._skip_depth:
            return

        text = data.strip()
        if not text:
            return

        if self._in_title:
            self.title_parts.append(text)
        if self._current_heading:
            self._current_heading[1].append(text)
        if self._current_link:
            self._current_link[2].append(text)
        if self._current_block:
            self._current_block[1].append(text)

    def close(self) -> None:
        self._flush_block()
        super().close()

    def _flush_block(self) -> None:
        if not self._current_block:
            return
        _tag, parts = self._current_block
        text = clean_text(" ".join(parts))
        if len(text) >= 24:
            self.blocks.append(text)
        self._current_block = None


def parse_html(
    html: str,
    *,
    url: str,
    final_url: str | None = None,
    status: int = 200,
    content_type: str = "text/html",
    fetched_at: str = "",
    truncated: bool = False,
) -> Page:
    parser = ReadableHTMLParser(final_url or url)
    parser.feed(html)
    parser.close()

    title = clean_text(" ".join(parser.title_parts))
    headings = {key: unique_preserve_order(values) for key, values in parser.headings.items() if values}
    blocks = unique_preserve_order(parser.blocks)
    text = "\n\n".join(blocks)
    json_ld = _parse_json_ld(parser.json_ld_raw)

    page = Page(
        url=url,
        final_url=final_url or url,
        status=status,
        content_type=content_type,
        fetched_at=fetched_at,
        title=title or _first_heading(headings) or final_url or url,
        description=parser.description,
        canonical=parser.canonical,
        headings=headings,
        text=text,
        links=_dedupe_links(parser.links),
        images=_dedupe_images(parser.images),
        json_ld=json_ld,
        truncated=truncated,
    )
    page.markdown = page_to_markdown(page)
    return page


def page_to_markdown(page: Page, *, link_limit: int = 40) -> str:
    lines: list[str] = [f"# {escape(page.title)}", ""]
    lines.append(f"> Source: {page.final_url}")
    if page.fetched_at:
        lines.append(f"> Fetched: {page.fetched_at}")
    if page.description:
        lines.extend(["", f"> {escape(page.description)}"])
    if page.truncated:
        lines.extend(["", "> Note: response was truncated at the configured byte limit."])

    if page.headings:
        lines.extend(["", "## Outline"])
        for level in sorted(page.headings):
            for heading in page.headings[level]:
                depth = int(level[1])
                lines.append(f"{'  ' * (depth - 1)}- {escape(heading)}")

    if page.text:
        lines.extend(["", "## Content", ""])
        lines.append(page.text)

    if page.json_ld:
        lines.extend(["", "## Structured Data", ""])
        lines.append("```json")
        lines.append(json.dumps(page.json_ld[:5], ensure_ascii=False, indent=2))
        lines.append("```")

    if page.links:
        lines.extend(["", "## Links"])
        for link in page.links[:link_limit]:
            label = escape(link.text[:120])
            lines.append(f"- [{label}]({link.url})")
        if len(page.links) > link_limit:
            lines.append(f"- ... {len(page.links) - link_limit} more links omitted")

    return "\n".join(lines).strip() + "\n"


def _first_heading(headings: dict[str, list[str]]) -> str:
    for level in ("h1", "h2", "h3"):
        if headings.get(level):
            return headings[level][0]
    return ""


def _parse_json_ld(raw_blocks: list[str]) -> list[Any]:
    parsed: list[Any] = []
    for raw in raw_blocks:
        try:
            parsed.append(json.loads(raw))
        except json.JSONDecodeError:
            parsed.append({"raw": raw})
    return parsed


def _dedupe_links(links: list[Link]) -> list[Link]:
    seen: set[str] = set()
    result: list[Link] = []
    for link in links:
        key = f"{link.url}\0{link.text}"
        if link.url and key not in seen:
            seen.add(key)
            result.append(link)
    return result


def _dedupe_images(images: list[Image]) -> list[Image]:
    seen: set[str] = set()
    result: list[Image] = []
    for image in images:
        if image.url and image.url not in seen:
            seen.add(image.url)
            result.append(image)
    return result
