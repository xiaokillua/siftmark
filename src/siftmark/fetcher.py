from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import Message
from pathlib import Path
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .models import Page
from .parser import parse_html
from .utils import normalize_url

DEFAULT_USER_AGENT = "SiftMark/0.1 (+https://github.com/xiaokillua/siftmark)"


@dataclass(frozen=True)
class FetchOptions:
    timeout: float = 20.0
    max_bytes: int = 1_500_000
    user_agent: str = DEFAULT_USER_AGENT
    verify_tls: bool = True


class FetchError(RuntimeError):
    pass


def fetch_page(url: str, options: FetchOptions | None = None) -> Page:
    options = options or FetchOptions()
    normalized = normalize_url(url)
    parsed = urlparse(normalized)
    if parsed.scheme == "file":
        return _fetch_file(normalized, options)
    if parsed.scheme not in {"http", "https"}:
        raise FetchError(f"Unsupported URL scheme: {parsed.scheme or '(missing)'}")

    request = Request(
        normalized,
        headers={
            "User-Agent": options.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )

    try:
        context = None if options.verify_tls else ssl._create_unverified_context()
        with urlopen(request, timeout=options.timeout, context=context) as response:
            body, truncated = _read_limited(response, options.max_bytes)
            final_url = response.geturl()
            status = getattr(response, "status", 200)
            headers = response.headers
    except HTTPError as exc:
        body, truncated = _read_limited(exc, options.max_bytes)
        final_url = exc.geturl()
        status = exc.code
        headers = exc.headers
    except URLError as exc:
        raise FetchError(f"Could not fetch {normalized}: {exc.reason}") from exc

    content_type = headers.get("content-type", "")
    charset = _charset(headers)
    html = body.decode(charset, errors="replace")
    return parse_html(
        html,
        url=normalized,
        final_url=final_url,
        status=status,
        content_type=content_type,
        fetched_at=_now_iso(),
        truncated=truncated,
    )


def _fetch_file(url: str, options: FetchOptions) -> Page:
    path = Path(urlparse(url).path)
    body = path.read_bytes()
    truncated = len(body) > options.max_bytes
    if truncated:
        body = body[: options.max_bytes]
    return parse_html(
        body.decode("utf-8", errors="replace"),
        url=url,
        final_url=url,
        status=200,
        content_type="text/html; charset=utf-8",
        fetched_at=_now_iso(),
        truncated=truncated,
    )


def _read_limited(response, max_bytes: int) -> tuple[bytes, bool]:
    body = response.read(max_bytes + 1)
    if len(body) > max_bytes:
        return body[:max_bytes], True
    return body, False


def _charset(headers: Message) -> str:
    charset = headers.get_content_charset()
    return charset or "utf-8"


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
