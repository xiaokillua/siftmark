# SiftMark

[English README](README.md) | [MCP](docs/MCP.md) | [设计笔记](docs/RESEARCH_NOTES.md) | [Agent Skill](skills/siftmark-web-research/SKILL.md)

SiftMark 是一个零运行时依赖的 Python 命令行工具，可以把公开网页整理成适合 AI agent 使用的 Markdown、JSON、JSONL 和链接地图。

它适合 OpenClaw、Hermes、Codex、Claude Code、Cursor，或者任何可以执行 shell 命令的 agent。目标是让 agent 快速拿到干净、可引用、可复用的网页上下文，而不需要启动浏览器自动化环境。

![SiftMark 本地研究控制台](docs/assets/siftmark-ui.jpg)

## 为什么做这个项目

AI agent 经常需要一种紧凑、可引用、可检查、可复用的网页上下文。完整浏览器自动化适合复杂流程，但很多研究任务只需要一个礼貌抓取公开页面、到处都能运行的小工具。

SiftMark 专注做这件窄但完整的事：

- 一个 URL 转成干净 Markdown，方便放进 LLM 上下文
- 小规模同域名 crawl，生成可复用研究包
- 同时提取标题、描述、正文、标题层级、链接、图片和 JSON-LD
- 可以生成兼容 OpenClaw、Hermes、Codex、Claude Code 的 `SKILL.md`
- 零运行时依赖，不需要 API key，不需要浏览器

SiftMark 不是反爬绕过工具。它默认尊重 robots.txt，定位是公开网页资料整理工具。

## 安装

从仓库安装：

```bash
git clone https://github.com/xiaokillua/siftmark.git
cd siftmark
python3 -m pip install -e .
```

直接从 GitHub 安装：

```bash
python3 -m pip install "git+https://github.com/xiaokillua/siftmark.git"
```

检查版本：

```bash
siftmark version
```

## 快速开始

抓取一个网页，输出 Markdown：

```bash
siftmark fetch https://example.com
```

抓取一个网页，输出 JSON：

```bash
siftmark fetch https://example.com --format json --output example.json
```

生成一个小型 crawl 研究包：

```bash
siftmark crawl https://example.com --depth 1 --max-pages 10 --output ./example-bundle
```

研究包结构：

```text
example-bundle/
  README.md
  index.json
  links.csv
  pages.jsonl
  pages/
    example.com.md
    example.com.json
```

生成 agent skill：

```bash
siftmark skill --target openclaw --output ./skills/siftmark-web-research
siftmark skill --target hermes --output ./skills/siftmark-web-research
siftmark skill --target codex --output ./skills/siftmark-web-research
```

打开本地研究控制台：

```bash
siftmark ui
```

运行兼容 agent 客户端的 stdio MCP server：

```bash
siftmark mcp
```

## Demo

本地控制台提供一个直观的试用流程：

```bash
siftmark ui
```

打开页面，输入公开 URL。使用 `Fetch` 抓取单页 Markdown/JSON，或使用 `Crawl` 生成小型同域名研究包。

对于支持 MCP 的 agent 客户端，可以这样配置 stdio server：

```json
{
  "mcpServers": {
    "siftmark": {
      "command": "siftmark",
      "args": ["mcp"]
    }
  }
}
```

更多说明见 [docs/MCP.md](docs/MCP.md)。

## Python API

```python
from siftmark import CrawlOptions, FetchOptions, crawl, fetch_page, write_bundle

page = fetch_page("https://example.com")
print(page.markdown)

result = crawl(
    "https://example.com",
    CrawlOptions(max_pages=5, depth=1, fetch=FetchOptions(timeout=10)),
)
write_bundle(result, "example-bundle")
```

## 命令参考

```bash
siftmark fetch URL [--format markdown|json] [--output PATH]
siftmark crawl URL [--depth N] [--max-pages N] [--output DIR]
siftmark skill [--target generic|openclaw|hermes|codex|claude-code] [--output DIR]
siftmark ui [--host 127.0.0.1] [--port 8765] [--no-open]
siftmark mcp
siftmark version
```

常用参数：

- `--ignore-robots`：在你确认有权限时跳过 robots.txt 检查
- `--user-agent`：设置自定义爬虫身份
- `--max-bytes`：限制单页读取大小
- `--external`：允许 crawl 跳出当前域名
- `--delay`：设置页面之间的抓取延迟
- `--insecure`：仅在本机 Python 证书链异常且你信任目标站点时关闭 TLS 校验

## 合规使用

只抓取你有权访问的公开网页。请尊重 robots.txt、网站条款、版权、隐私、频率限制和当地法律。对于需要登录、付费墙、强保护或 JavaScript 深度渲染的页面，请在明确授权下使用浏览器自动化工具。

## 后续路线图

- MCP 客户端配置示例，方便 Claude Desktop、Cursor、Codex、OpenClaw 等工具调用
- 可选 Playwright 适配器，处理 JavaScript 渲染页面
- 选择器记忆能力，支持重复数据抽取任务
- 研究报告和 dataset card 输出模板
- 面向 OSINT、文档迁移、竞品研究、RAG 准备的示例包

## 推荐 GitHub Topics

发布后建议设置这些 topics：

```text
ai-agents web-scraping markdown python openclaw hermes-agent codex claude-code research llm jsonl
```

## 开发

```bash
python3 -m pip install -e .
python3 -m unittest discover -s tests
```

发布和 PyPI 准备说明见 [docs/PUBLISHING.md](docs/PUBLISHING.md)。

## 支持 SiftMark

如果 SiftMark 帮到了你的研究工作，可以在 [Ko-fi 提供一次性赞助](https://ko-fi.com/templatepilotco/?hidefeed=true&widget=true&embed=true)，支持项目维护。

## License

MIT
