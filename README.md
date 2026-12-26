---
title: Data Research Assistant
emoji: 📈
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.34.0
python_version: '3.12'
app_file: app.py
pinned: false
short_description: AI-powered research assistant for discovering sources
---

Check out the configuration reference at https://huggingface.co/docs/hub/spaces-config-reference

# Data Research Assistant

A learning project demonstrating a portable ChatGPT plugin package with:
- an Agent Plugin manifest (`plugin.json`)
- a reusable workflow skill (`skills/research/SKILL.md`)
- a Python MCP server exposing research tools
- local tests and ZIP packaging

## Architecture

- **Skill**: tells the model how to conduct a repeatable research workflow.
- **MCP server**: performs deterministic operations and returns structured results.
- **ChatGPT Web**: connects to a reachable HTTPS MCP endpoint ending in `/mcp`.
- **ChatGPT Desktop**: can also connect to an MCP server; local stdio is useful for local host integrations, while this starter uses Streamable HTTP to keep the Web and Desktop integration consistent.

> Important: `mcp.json` is a distributable connection descriptor, not a mechanism that deploys your Python process. You must host the MCP server yourself. Do not publish the placeholder URL.

## Requirements

- Python 3.11+
- VS Code
- Internet access for source retrieval
- An HTTPS tunnel or hosted HTTPS endpoint for ChatGPT Web

## 1. Setup

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation, use:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### macOS / Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

## 2. Run the MCP server locally

```bash
python -m server.main
```

The server listens on `http://127.0.0.1:8787/mcp`.

The MCP endpoint is not a normal browser page. Use the MCP Inspector or a compatible MCP client to inspect it.

## 3. Test with MCP Inspector

Install and run the inspector using Node.js:

```bash
npx @modelcontextprotocol/inspector
```

Choose Streamable HTTP and enter:
`http://127.0.0.1:8787/mcp`

Verify that these tools are listed:
- `search_research_sources`
- `fetch_source`
- `summarize_findings`
- `create_research_report`

Example:
1. Call `search_research_sources` with query `renewable energy grid integration`.
2. Copy a returned URL.
3. Call `fetch_source` with that URL.
4. Pass the extracted text to `summarize_findings`.
5. Call `create_research_report` with the topic and findings.

## 4. Run automated tests

```bash
pytest -q
```

Tests cover report generation and safe URL validation. The web search tool intentionally uses a small configurable set of public search endpoints and may be blocked by some networks. Replace it with a licensed search API for production.

## 5. Expose the server to ChatGPT Web

For local development, expose port 8787 through an HTTPS tunnel. Example with ngrok:

```bash
ngrok http 8787
```

Use the HTTPS hostname shown by ngrok, with `/mcp` appended, for example:
`https://YOUR-SUBDOMAIN.ngrok-free.app/mcp`

Update `mcp.json` with that exact URL, then package the project.

For production, deploy the MCP server to a managed HTTPS host. Add authentication before exposing private or sensitive data. This starter has no authentication and should only be used with public research sources.

## 6. Connect in ChatGPT

In ChatGPT, open Settings → Apps & Connectors (wording may vary) and use the option to add a custom MCP server/app. Enable Developer Mode if your account UI requires it. Provide the HTTPS MCP URL ending in `/mcp`, select no authentication only for this public demo, and save the connection.

After the connection is created, test in a new chat:
- "Research the latest public evidence on grid-scale battery storage."
- "Use the research tools, cite the sources, and create a concise report."

Refresh/reconnect the app after changing tool names, schemas, or descriptions.

## 7. Desktop local testing

The same Streamable HTTP endpoint can be used by Desktop when it supports custom MCP connections. Keep the server running locally for local-only testing. For the most consistent Web + Desktop experience, use the same HTTPS tunnel URL in both.

A packaged plugin does not automatically start or deploy the Python server. If you want a self-contained local `stdio` package for a desktop host, that is a separate transport configuration and is not automatically usable by ChatGPT Web.

## 8. Package ZIP

From the project parent directory:

```powershell
# Windows PowerShell
Compress-Archive -Path .\data-research-assistant\* -DestinationPath .\data-research-assistant.zip -Force
```

```bash
# macOS / Linux
cd ..
zip -r data-research-assistant.zip data-research-assistant \
  -x "*/.venv/*" "*/__pycache__/*" "*/.pytest_cache/*" "*/.env"
```

Include `plugin.json`, `mcp.json`, `skills/`, and the server source. Do not include `.venv`, `.env`, credentials, or cache files.

## 9. Before production

- Replace the demo search implementation with an approved search API.
- Add authentication and authorization.
- Add rate limits, timeouts, retries, logging, and observability.
- Restrict outbound URL fetching to prevent SSRF.
- Add content provenance and source timestamps.
- Add tests for malformed responses, timeouts, redirects, and oversized pages.
- Review current OpenAI plugin submission and installation requirements.

## Project structure

```text
data-research-assistant/
├── plugin.json
├── mcp.json
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── server/
│   ├── __init__.py
│   ├── main.py
│   ├── research.py
│   └── safety.py
├── skills/
│   └── research/
│       └── SKILL.md
└── tests/
    ├── test_research.py
    └── test_safety.py
```
