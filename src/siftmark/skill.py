from __future__ import annotations

from pathlib import Path

from .utils import write_text

TARGETS = {"generic", "openclaw", "hermes", "codex", "claude-code"}


def generate_skill(target: str, output_dir: str | Path) -> Path:
    normalized = target.lower()
    if normalized not in TARGETS:
        raise ValueError(f"Unknown target '{target}'. Choose one of: {', '.join(sorted(TARGETS))}")
    destination = Path(output_dir)
    skill_path = destination / "SKILL.md"
    write_text(skill_path, skill_markdown(normalized))
    return skill_path


def skill_markdown(target: str) -> str:
    if target not in TARGETS:
        raise ValueError(f"Unknown target '{target}'. Choose one of: {', '.join(sorted(TARGETS))}")
    title = "SiftMark Web Research"
    return f"""# {title}

Use this skill when the user asks you to research public web pages, turn URLs into clean Markdown, create citation-friendly context, or build a small crawl bundle for an AI workflow.

Target compatibility: {target}

## What SiftMark Does

SiftMark is a local CLI that fetches public HTML pages and emits:

- clean Markdown for reading and prompting
- JSON with title, description, headings, links, images, and JSON-LD
- JSONL and CSV bundles for crawls

It is not an anti-bot bypass tool. Respect robots.txt, site terms, privacy rules, and rate limits.

## Commands

Fetch one page as Markdown:

```bash
siftmark fetch https://example.com --format markdown
```

Fetch one page as JSON:

```bash
siftmark fetch https://example.com --format json --output page.json
```

Crawl a small same-domain bundle:

```bash
siftmark crawl https://example.com --depth 1 --max-pages 10 --output ./siftmark-bundle
```

Start the local research console:

```bash
siftmark ui
```

Run the MCP server for compatible agent clients:

```bash
siftmark mcp
```

Create another skill copy:

```bash
siftmark skill --target {target} --output ./skills/siftmark-web-research
```

## Agent Workflow

1. Start with the smallest useful scope: one URL or a shallow same-domain crawl.
2. Prefer Markdown output when the next step is summarization or answer drafting.
3. Prefer JSON/JSONL output when the next step is extraction, filtering, or comparison.
4. Include source URLs from the bundle in final answers.
5. Do not use SiftMark for paywalled, private, login-only, or disallowed pages.
"""
