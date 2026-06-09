from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse


def clean_text(value: str) -> str:
    return " ".join(value.replace("\x00", "").split()).strip()


def unique_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result


def normalize_url(url: str, base_url: str | None = None) -> str:
    candidate = urljoin(base_url or "", url.strip())
    candidate, _fragment = urldefrag(candidate)
    parsed = urlparse(candidate)
    if parsed.scheme in {"http", "https"}:
        netloc = parsed.netloc.lower()
        path = parsed.path or "/"
        return urlunparse((parsed.scheme.lower(), netloc, path, "", parsed.query, ""))
    return candidate


def is_http_url(url: str) -> bool:
    return urlparse(url).scheme in {"http", "https"}


def same_domain(left: str, right: str) -> bool:
    return urlparse(left).netloc.lower() == urlparse(right).netloc.lower()


def slug_for_url(url: str, fallback: str = "page") -> str:
    parsed = urlparse(url)
    raw = f"{parsed.netloc}{parsed.path}".strip("/") or fallback
    raw = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-._")
    return raw[:96] or fallback


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
