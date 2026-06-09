"""SiftMark public API."""

from .crawler import CrawlOptions, crawl, write_bundle
from .fetcher import FetchOptions, fetch_page
from .models import Image, Link, Page
from .parser import parse_html

__all__ = [
    "CrawlOptions",
    "FetchOptions",
    "Image",
    "Link",
    "Page",
    "crawl",
    "fetch_page",
    "parse_html",
    "write_bundle",
]

__version__ = "0.1.0"
