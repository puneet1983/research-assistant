# Modular Research Skills Pack

This pack separates the research workflow into one coordinator Skill and five specialist Skills.

## Structure

```text
research-skills-pack/
├── research-orchestrator/
│   └── SKILL.md
├── discovery/
│   └── SKILL.md
├── fetch-extraction/
│   └── SKILL.md
├── summarization/
│   └── SKILL.md
├── validation/
│   └── SKILL.md
└── report-generation/
    └── SKILL.md
```

## How the workflow is intended to run

1. The Research Orchestrator interprets the request and coordinates the stages.
2. Discovery identifies candidate sources.
3. Fetch & Extraction retrieves accessible sources and creates evidence records.
4. Summarization creates findings linked to evidence IDs.
5. Validation checks findings against the evidence.
6. Report Generation produces the final report from validated findings.

## Important host/integration distinction

A `SKILL.md` is an instruction package, not an executable MCP function. Whether ChatGPT can automatically load a Skill or invoke another Skill depends on the host's supported Skill integration and packaging.

Do not assume that placing several folders in a local project automatically registers them with ChatGPT. If the host does not support direct Skill-to-Skill invocation, the orchestrator can follow the specialist instructions as a coordinated workflow, or the integration can expose a Skill-loading mechanism. MCP tools remain the executable capabilities.

## Suggested MCP tool contracts

The connected MCP server can expose tools such as:

- `search_research_sources(query, limit)` — discovery
- `fetch_source(url)` — retrieval
- `store_evidence(source_id, evidence)` — optional persistence
- `validate_research_package(findings, evidence, sources)` — deterministic checks
- `create_research_report(topic, validated_findings, sources, format)` — report formatting

The actual names and schemas must match the server implementation. Do not claim a tool exists until it is implemented and connected.

## Option A: ChatGPT-driven orchestration

ChatGPT decides which specialist methodology and MCP capability to use at each stage. The Python MCP server executes individual tools. This keeps planning flexible while allowing deterministic validation to be implemented in code.
