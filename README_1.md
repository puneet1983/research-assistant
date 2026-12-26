# Data Research Assistant — Option A (ChatGPT-driven Skills)

This learning project demonstrates a modular Skill-driven research workflow with a Python MCP server.

## Architecture

- **Skills** are Markdown instructions that describe how the assistant should perform each stage.
- **Skill Registry** exposes `list_skills` and `load_skill` MCP tools. ChatGPT retrieves a specialist Skill's instructions when needed.
- **Research MCP tools** execute source discovery, retrieval, finding normalization, and report formatting.
- **ChatGPT** chooses the sequence and reasons over the returned content (Option A).

Important: `load_skill` retrieves instructions; it does not execute a Skill or invoke an LLM. A Skill is not a Python function. This is a lightweight MCP-based Skill-loading pattern for this project, not a claim that arbitrary local `SKILL.md` folders are automatically installed as native ChatGPT Skills.

## Project structure

```text
data-research-assistant/
├── skills/
│   ├── research-orchestrator/SKILL.md
│   ├── discovery/SKILL.md
│   ├── fetch-extraction/SKILL.md
│   ├── summarization/SKILL.md
│   ├── validation/SKILL.md
│   └── report-generation/SKILL.md
├── server/
│   ├── main.py
│   ├── research.py
│   ├── safety.py
│   └── skill_registry.py
└── tests/
    ├── test_research.py
    ├── test_safety.py
    └── test_skill_registry.py
```

## Setup (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run the MCP server

```powershell
python -m server.main
```

The Streamable HTTP endpoint is `http://127.0.0.1:8787/mcp`.

## Test with MCP Inspector

```powershell
npx @modelcontextprotocol/inspector
```

Connect using Streamable HTTP and the URL `http://127.0.0.1:8787/mcp`.

### Test Skill loading

1. Call `list_skills`.
2. Call `load_skill` with `name` set to `discovery`.
3. Inspect the returned `instructions` Markdown.
4. Call `search_research_sources`.
5. Load `fetch-extraction`, then call `fetch_source`.
6. Load `summarization`; ChatGPT should synthesize the extracted evidence. The current `summarize_findings` tool only normalizes supplied findings; it is not an LLM summarizer.
7. Load `validation` and check the findings against the source text. A dedicated deterministic validation MCP tool is a future enhancement.
8. Load `report-generation`, then call `create_research_report`.

## Current MCP tools

- `list_skills`
- `load_skill`
- `search_research_sources`
- `fetch_source`
- `summarize_findings`
- `create_research_report`

## Run tests

```powershell
pytest -q
```

## Connect to ChatGPT

For a remote ChatGPT Web connection, the MCP server must be reachable at a supported HTTPS endpoint and configured through the custom MCP app/connector workflow available to your account. A ZIP file does not deploy or install the server. For local development, use MCP Inspector first. Check current OpenAI documentation for the supported connection and Skill packaging process for your client/account.

## Known limitations

- The demo search uses DuckDuckGo HTML and may be blocked; use a licensed search provider for production.
- `summarize_findings` currently normalizes data; it does not run an LLM.
- Validation is currently guided by the Skill instructions; a deterministic validation tool is not yet implemented.
- Add authentication, rate limiting, observability, and stronger outbound URL protections before production.