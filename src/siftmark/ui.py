from __future__ import annotations

import json
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from . import __version__
from .crawler import CrawlOptions, crawl
from .fetcher import FetchError, FetchOptions, fetch_page
from .robots import RobotsCache


def run_ui(host: str = "127.0.0.1", port: int = 8765, *, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer((host, port), SiftMarkHandler)
    url = f"http://{host}:{server.server_port}"
    print(f"SiftMark UI running at {url}")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSiftMark UI stopped")
    finally:
        server.server_close()


class SiftMarkHandler(BaseHTTPRequestHandler):
    server_version = f"SiftMarkUI/{__version__}"

    def do_GET(self) -> None:
        if self.path in {"/", "/index.html"}:
            self._send_text(HTML, "text/html; charset=utf-8")
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:
        try:
            payload = self._read_json()
            if self.path == "/api/fetch":
                self._send_json(_api_fetch(payload))
                return
            if self.path == "/api/crawl":
                self._send_json(_api_crawl(payload))
                return
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("content-length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, text: str, content_type: str) -> None:
        body = text.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("content-type", content_type)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _api_fetch(payload: dict[str, Any]) -> dict[str, Any]:
    url = _required(payload, "url")
    options = _fetch_options(payload)
    if not bool(payload.get("ignore_robots", False)):
        decision = RobotsCache(options.user_agent).allowed(url)
        if not decision.allowed:
            return {"ok": False, "error": f"Blocked by robots.txt: {decision.robots_url}"}
    try:
        page = fetch_page(url, options)
    except FetchError as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "page": page.to_dict()}


def _api_crawl(payload: dict[str, Any]) -> dict[str, Any]:
    url = _required(payload, "url")
    result = crawl(
        url,
        CrawlOptions(
            max_pages=int(payload.get("max_pages", 5)),
            depth=int(payload.get("depth", 1)),
            same_domain_only=not bool(payload.get("external", False)),
            delay=float(payload.get("delay", 0.3)),
            respect_robots=not bool(payload.get("ignore_robots", False)),
            fetch=_fetch_options(payload),
        ),
    )
    return {
        "ok": not bool(result.errors),
        "pages": [page.to_dict() for page in result.pages],
        "skipped": result.skipped,
        "errors": result.errors,
    }


def _fetch_options(payload: dict[str, Any]) -> FetchOptions:
    return FetchOptions(
        timeout=float(payload.get("timeout", 20)),
        max_bytes=int(payload.get("max_bytes", 1_500_000)),
        verify_tls=not bool(payload.get("insecure", False)),
    )


def _required(payload: dict[str, Any], key: str) -> str:
    value = str(payload.get(key, "")).strip()
    if not value:
        raise ValueError(f"Missing required field: {key}")
    return value


HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SiftMark Research Console</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f7f8f3;
      --ink: #1f2933;
      --muted: #667085;
      --line: #d9ded2;
      --panel: #ffffff;
      --panel-2: #eef4ef;
      --accent: #0f766e;
      --danger: #b42318;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--sans);
    }
    .shell {
      display: grid;
      grid-template-columns: 360px minmax(0, 1fr);
      min-height: 100vh;
    }
    aside {
      border-right: 1px solid var(--line);
      background: #fbfcf7;
      padding: 22px;
    }
    main { padding: 22px; }
    h1, h2 { margin: 0; letter-spacing: 0; }
    h1 { font-size: 24px; line-height: 1.2; }
    h2 { font-size: 15px; }
    .subhead { margin: 8px 0 22px; color: var(--muted); font-size: 14px; line-height: 1.45; }
    .field { display: grid; gap: 7px; margin-bottom: 14px; }
    label { color: #344054; font-size: 13px; font-weight: 650; }
    input {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      color: var(--ink);
      font: inherit;
      min-height: 38px;
      padding: 8px 10px;
    }
    input[type="checkbox"] {
      width: 16px;
      min-height: 16px;
      margin: 0;
      accent-color: var(--accent);
    }
    .row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
    .check {
      display: flex;
      gap: 9px;
      align-items: center;
      margin: 10px 0;
      color: #344054;
      font-size: 13px;
    }
    .actions {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin-top: 18px;
    }
    button {
      border: 1px solid transparent;
      border-radius: 8px;
      min-height: 40px;
      padding: 8px 12px;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
    }
    .primary { background: var(--accent); color: white; }
    .secondary { background: #fff; color: var(--ink); border-color: var(--line); }
    button:disabled { cursor: wait; opacity: .65; }
    .tabs {
      display: flex;
      gap: 8px;
      border-bottom: 1px solid var(--line);
      margin-bottom: 14px;
    }
    .tab {
      border: 0;
      border-bottom: 3px solid transparent;
      border-radius: 0;
      background: transparent;
      color: var(--muted);
      min-height: 42px;
      padding: 8px 4px;
    }
    .tab.active { color: var(--ink); border-bottom-color: var(--accent); }
    .status {
      min-height: 24px;
      color: var(--muted);
      font-size: 13px;
      margin-bottom: 12px;
    }
    .status.error { color: var(--danger); }
    .workspace {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 280px;
      gap: 16px;
      align-items: start;
    }
    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      overflow: hidden;
    }
    .panel-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      min-height: 46px;
      padding: 10px 12px;
      border-bottom: 1px solid var(--line);
      background: var(--panel-2);
    }
    .panel-head span { color: var(--muted); font-size: 12px; }
    pre {
      margin: 0;
      min-height: calc(100vh - 148px);
      max-height: calc(100vh - 148px);
      overflow: auto;
      padding: 16px;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      font-family: var(--mono);
      font-size: 13px;
      line-height: 1.55;
    }
    .meta { display: grid; gap: 10px; padding: 12px; }
    .metric {
      display: grid;
      gap: 2px;
      padding: 10px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
    }
    .metric strong { font-size: 18px; }
    .metric span { color: var(--muted); font-size: 12px; }
    .links {
      display: grid;
      gap: 8px;
      max-height: 330px;
      overflow: auto;
    }
    .links a {
      color: var(--accent);
      text-decoration: none;
      overflow-wrap: anywhere;
      font-size: 13px;
    }
    .crawl-list {
      display: grid;
      gap: 8px;
      max-height: 420px;
      overflow: auto;
    }
    .crawl-item {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 9px;
      background: white;
      cursor: pointer;
      text-align: left;
    }
    .crawl-item strong { display: block; font-size: 13px; margin-bottom: 4px; }
    .crawl-item span { color: var(--muted); font-size: 12px; overflow-wrap: anywhere; }
    @media (max-width: 880px) {
      .shell, .workspace { grid-template-columns: 1fr; }
      aside { border-right: 0; border-bottom: 1px solid var(--line); }
      pre { min-height: 360px; max-height: 520px; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <aside>
      <h1>SiftMark</h1>
      <p class="subhead">Turn public web pages into clean Markdown, JSON, and small research bundles for AI agents.</p>
      <div class="field">
        <label for="url">URL</label>
        <input id="url" value="http://example.com" spellcheck="false">
      </div>
      <div class="row">
        <div class="field">
          <label for="depth">Depth</label>
          <input id="depth" type="number" min="0" max="3" value="1">
        </div>
        <div class="field">
          <label for="maxPages">Max pages</label>
          <input id="maxPages" type="number" min="1" max="50" value="5">
        </div>
      </div>
      <div class="row">
        <label class="check"><input id="ignoreRobots" type="checkbox"> Ignore robots</label>
        <label class="check"><input id="insecure" type="checkbox"> Insecure TLS</label>
      </div>
      <div class="actions">
        <button class="primary" id="fetchBtn" title="Fetch one page">Fetch</button>
        <button class="secondary" id="crawlBtn" title="Crawl a small same-domain bundle">Crawl</button>
      </div>
    </aside>
    <main>
      <div class="tabs">
        <button class="tab active" data-view="markdown">Markdown</button>
        <button class="tab" data-view="json">JSON</button>
        <button class="tab" data-view="crawl">Crawl</button>
      </div>
      <div id="status" class="status">Ready.</div>
      <section class="workspace">
        <div class="panel">
          <div class="panel-head">
            <h2 id="resultTitle">Output</h2>
            <span id="source"></span>
          </div>
          <pre id="output">Click Fetch to distill the example page.</pre>
        </div>
        <div class="panel">
          <div class="panel-head"><h2>Page Data</h2><span id="pageStatus"></span></div>
          <div class="meta">
            <div class="metric"><strong id="words">0</strong><span>words</span></div>
            <div class="metric"><strong id="links">0</strong><span>links</span></div>
            <div class="metric"><strong id="images">0</strong><span>images</span></div>
            <div class="links" id="linkList"></div>
            <div class="crawl-list" id="crawlList"></div>
          </div>
        </div>
      </section>
    </main>
  </div>
  <script>
    const state = { view: "markdown", page: null, crawl: null };
    const $ = (id) => document.getElementById(id);
    const status = $("status");
    const output = $("output");
    const source = $("source");
    const resultTitle = $("resultTitle");

    document.querySelectorAll(".tab").forEach((button) => {
      button.addEventListener("click", () => {
        document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
        button.classList.add("active");
        state.view = button.dataset.view;
        render();
      });
    });

    $("fetchBtn").addEventListener("click", () => run("fetch"));
    $("crawlBtn").addEventListener("click", () => run("crawl"));

    async function run(mode) {
      setBusy(true);
      setStatus(mode === "fetch" ? "Fetching page..." : "Crawling small bundle...");
      try {
        const payload = commonPayload();
        if (mode === "crawl") {
          payload.depth = numberValue("depth", 1);
          payload.max_pages = numberValue("maxPages", 5);
        }
        const response = await fetch(`/api/${mode}`, {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await response.json();
        if (!data.ok) throw new Error(data.error || (data.errors || []).map((item) => item.error).join("\n") || "Request failed");
        if (mode === "fetch") {
          state.page = data.page;
          state.crawl = null;
          state.view = "markdown";
        } else {
          state.crawl = data;
          state.page = data.pages[0] || null;
          state.view = "crawl";
        }
        syncTabs();
        setStatus("Done.");
        render();
      } catch (error) {
        setStatus(error.message, true);
      } finally {
        setBusy(false);
      }
    }

    function commonPayload() {
      return {
        url: $("url").value.trim(),
        ignore_robots: $("ignoreRobots").checked,
        insecure: $("insecure").checked,
      };
    }

    function numberValue(id, fallback) {
      const value = Number($(id).value);
      return Number.isFinite(value) ? value : fallback;
    }

    function render() {
      const page = state.page;
      $("crawlList").innerHTML = "";
      if (!page) {
        output.textContent = "Click Fetch to distill the example page.";
        source.textContent = "";
        setMetrics(null);
        return;
      }
      resultTitle.textContent = page.title || "Output";
      source.textContent = page.final_url || page.url || "";
      if (state.view === "json") {
        output.textContent = JSON.stringify(page, null, 2);
      } else if (state.view === "crawl") {
        output.textContent = page.markdown || "";
        renderCrawlList();
      } else {
        output.textContent = page.markdown || "";
      }
      setMetrics(page);
    }

    function renderCrawlList() {
      const list = $("crawlList");
      list.innerHTML = "";
      if (!state.crawl) return;
      state.crawl.pages.forEach((page, index) => {
        const item = document.createElement("button");
        item.type = "button";
        item.className = "crawl-item";
        item.innerHTML = `<strong>${escapeHtml(page.title || `Page ${index + 1}`)}</strong><span>${escapeHtml(page.final_url || page.url)}</span>`;
        item.addEventListener("click", () => {
          state.page = page;
          render();
        });
        list.appendChild(item);
      });
    }

    function setMetrics(page) {
      $("words").textContent = page ? page.word_count : "0";
      $("links").textContent = page ? page.links.length : "0";
      $("images").textContent = page ? page.images.length : "0";
      $("pageStatus").textContent = page ? String(page.status) : "";
      const linkList = $("linkList");
      linkList.innerHTML = "";
      if (!page) return;
      page.links.slice(0, 12).forEach((link) => {
        const anchor = document.createElement("a");
        anchor.href = link.url;
        anchor.target = "_blank";
        anchor.rel = "noreferrer";
        anchor.textContent = link.text || link.url;
        linkList.appendChild(anchor);
      });
    }

    function syncTabs() {
      document.querySelectorAll(".tab").forEach((button) => {
        button.classList.toggle("active", button.dataset.view === state.view);
      });
    }

    function setBusy(busy) {
      $("fetchBtn").disabled = busy;
      $("crawlBtn").disabled = busy;
    }

    function setStatus(message, error = false) {
      status.textContent = message;
      status.classList.toggle("error", error);
    }

    function escapeHtml(value) {
      return String(value).replace(/[&<>"']/g, (char) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
      }[char]));
    }
  </script>
</body>
</html>
"""
