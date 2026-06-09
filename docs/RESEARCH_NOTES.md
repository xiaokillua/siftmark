# SiftMark Design Notes

Date: 2026-06-10

These notes summarize the public GitHub research behind SiftMark's positioning and the choices that make the repository easier to understand, try, and maintain.

## Reference Projects

### D4Vinci/Scrapling

Repository: https://github.com/D4Vinci/Scrapling

Observed strengths:

- strong one-line promise: adaptive web scraping from one request to full crawls
- quick examples near the top of the README
- broad feature surface: fetchers, spiders, adaptive selectors, proxy rotation, MCP
- multilingual documentation
- visible topics for scraping, AI, MCP, selectors, and automation

SiftMark takeaway:

Do not compete head-on with a full scraping framework on day one. Win a smaller job: public page to clean AI context with zero runtime dependencies.

### NousResearch/hermes-agent

Repository: https://github.com/NousResearch/hermes-agent

Observed strengths:

- clear agent narrative: "the agent that grows with you"
- migration path from OpenClaw
- rich CLI surface and documentation
- platform compatibility and persistent workflows

SiftMark takeaway:

Agent users care about portability. A project should not be only a Python library; it should explain how an agent actually uses it.

### browser-act/skills and OpenClaw skill topic

Repository: https://github.com/browser-act/skills

Topic page: https://github.com/topics/openclaw-skill

Observed strengths:

- fast install prompt for agents
- compatibility list across Claude Code, Cursor, OpenClaw, Codex, and other shell-capable agents
- practical quickstart commands
- topic selection aligned with discovery

SiftMark takeaway:

Ship a checked-in `SKILL.md`, plus a generator command, so users can adopt the tool from multiple agent ecosystems.

### Scrapling OpenClaw documentation issue

Issue: https://github.com/D4Vinci/Scrapling/issues/290

Observed gap:

- users are sensitive to broken install or registry links
- skill documentation needs to work even if a registry page changes

SiftMark takeaway:

Keep the skill instructions local in the repository and make the CLI generator deterministic.

## Positioning

SiftMark should be described as:

> A zero-runtime-dependency web-to-Markdown/JSON distiller for AI agents.

Avoid overclaiming:

- do not claim anti-bot bypass
- do not claim JavaScript rendering without the future Playwright adapter
- do not claim a full crawler framework

Lean into the wedge:

- public webpages
- agent context
- citation-ready Markdown
- small polite crawls
- portable skills

## Release Checklist

1. Publish with a clear README in English and Chinese.
2. Set the recommended GitHub topics from the README.
3. Add a short demo GIF or terminal recording showing `siftmark fetch`, `siftmark ui`, and `siftmark mcp`.
4. Publish to PyPI after the first GitHub release.
5. Add MCP client setup examples and keep them tested against real clients where possible.
6. Post to communities that care about agent tooling, RAG prep, OSINT, and scraping ethics.
7. Keep issues enabled and label good first issues around parser improvements, output templates, and integrations.

Current demo asset:

- `docs/assets/siftmark-ui.jpg`

## Suggested First Issues

- Add `--template report` for automatic research brief output.
- Add optional `siftmark mcp` server mode.
- Add an optional Playwright renderer.
- Add sitemap discovery.
- Add per-domain crawl budget configuration.
- Add docs examples for OpenClaw, Hermes, Codex, and Claude Code.
