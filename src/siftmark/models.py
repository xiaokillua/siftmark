from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Link:
    text: str
    url: str
    internal: bool = False
    rel: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Image:
    alt: str
    url: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Page:
    url: str
    final_url: str
    status: int
    content_type: str
    fetched_at: str
    title: str = ""
    description: str = ""
    canonical: str = ""
    headings: dict[str, list[str]] = field(default_factory=dict)
    text: str = ""
    markdown: str = ""
    links: list[Link] = field(default_factory=list)
    images: list[Image] = field(default_factory=list)
    json_ld: list[Any] = field(default_factory=list)
    truncated: bool = False

    @property
    def word_count(self) -> int:
        return len(self.text.split())

    def to_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "final_url": self.final_url,
            "status": self.status,
            "content_type": self.content_type,
            "fetched_at": self.fetched_at,
            "title": self.title,
            "description": self.description,
            "canonical": self.canonical,
            "headings": self.headings,
            "text": self.text,
            "markdown": self.markdown,
            "links": [link.to_dict() for link in self.links],
            "images": [image.to_dict() for image in self.images],
            "json_ld": self.json_ld,
            "truncated": self.truncated,
            "word_count": self.word_count,
        }
