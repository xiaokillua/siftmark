from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse, urlunparse
from urllib.robotparser import RobotFileParser

from .fetcher import DEFAULT_USER_AGENT


@dataclass
class RobotsDecision:
    allowed: bool
    robots_url: str
    reason: str = ""


class RobotsCache:
    def __init__(self, user_agent: str = DEFAULT_USER_AGENT):
        self.user_agent = user_agent
        self._cache: dict[str, RobotFileParser | None] = {}

    def allowed(self, url: str) -> RobotsDecision:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            return RobotsDecision(True, "", "Non-HTTP URL")
        origin = urlunparse((parsed.scheme, parsed.netloc, "", "", "", ""))
        robots_url = f"{origin}/robots.txt"
        parser = self._cache.get(origin)
        if origin not in self._cache:
            parser = RobotFileParser(robots_url)
            try:
                parser.read()
            except OSError:
                parser = None
            self._cache[origin] = parser
        if parser is None:
            return RobotsDecision(True, robots_url, "robots.txt unavailable")
        allowed = parser.can_fetch(self.user_agent, url)
        return RobotsDecision(allowed, robots_url, "Allowed" if allowed else "Blocked by robots.txt")
