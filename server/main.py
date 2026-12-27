from mcp.server.fastmcp import FastMCP
from .company_discovery import discover_company as run_company_discovery

from .research import (
    create_research_report as build_report,
    fetch_source as fetch_page,
    search_research_sources as search_sources,
    summarize_findings as summarize,
)
from .evidence import register_evidence as save_evidence
from .evidence import validate_research_package as validate_package
from .skill_registry import list_skills as get_skill_catalog
from .skill_registry import load_skill as get_skill_instructions

from .observability import (
    execute_sync,
    execute_async
)

import os
from mcp.server.fastmcp import FastMCP

from dotenv import load_dotenv

load_dotenv()

MCP_HOST = os.getenv("MCP_HOST", "127.0.0.1")
MCP_PORT = int(
    os.getenv("PORT", os.getenv("MCP_PORT", "8787"))
)

mcp = FastMCP(
    "Data Research Assistant",
    host=MCP_HOST,
    port=MCP_PORT,
)
# mcp = FastMCP(
#     "Data Research Assistant",
#     host="0.0.0.0",
#     port=8787,
# )


@mcp.tool()
def list_skills() -> dict:

    return execute_sync(
        tool_name="list_skills",
        operation=get_skill_catalog
    )


@mcp.tool()
def load_skill(name: str) -> dict:
    """Load a Skill's Markdown instructions."""
    return get_skill_instructions(name)

# @mcp.tool()
# async def search_research_sources(query: str, limit: int = 5) -> dict:
#     """Search the public web for research leads. Returns titles, URLs, and snippets."""
#     return await search_sources(query=query, limit=limit)

@mcp.tool()
async def search_research_sources(
    query: str,
    limit: int = 5
) -> dict:

    return await execute_async(
        tool_name="search_research_sources",
        operation=search_sources,
        source_system="DuckDuckGo HTML",
        query=query,
        limit=limit
    )

@mcp.tool()
async def fetch_source(url: str) -> dict:
    """Fetch a public HTTP(S) webpage and extract its readable text."""
    return await fetch_page(url=url)


# @mcp.tool()
# def register_evidence(
#     source_title: str,
#     source_url: str,
#     evidence_text: str,
#     published_date: str = "",
#     metadata: dict | None = None,
# ) -> dict:
#     """Persist extracted source text and return a traceable evidence ID."""
#     return save_evidence(
#         source_title=source_title, source_url=source_url,
#         evidence_text=evidence_text, published_date=published_date, metadata=metadata,
#     )

@mcp.tool()
def register_evidence(
    source_title: str,
    source_url: str,
    evidence_text: str,
    published_date: str = "",
    metadata: dict | None = None
) -> dict:

    return execute_sync(
        tool_name="register_evidence",
        operation=save_evidence,
        source_system="User supplied source",
        source_title=source_title,
        source_url=source_url,
        evidence_text=evidence_text,
        published_date=published_date,
        metadata=metadata
    )


@mcp.tool()
def validate_research_package(topic: str, findings: list[dict]) -> dict:
    """Validate finding completeness, evidence ID resolution, and optional quote matches."""
    return validate_package(topic=topic, findings=findings)


@mcp.tool()
def summarize_findings(topic: str, findings: list[dict]) -> dict:
    """Organize supplied claims, evidence, source URLs, dates, and confidence labels."""
    return summarize(topic=topic, findings=findings)


@mcp.tool()
def create_research_report(
    topic: str,
    findings: list[dict],
    audience: str = "general",
) -> dict:
    """Generate a structured Markdown report from supplied research findings."""
    return build_report(topic=topic, findings=findings, audience=audience)


@mcp.tool()
async def discover_company(
    company_name: str,
    jurisdiction: str = "",
    max_sources: int = 12,
) -> dict:
    """
    Discover company information using public sources.

    Args:
        company_name: Company name.
        jurisdiction: Optional country or jurisdiction.
        max_sources: Maximum unique sources to fetch.
    """

    return await execute_async(
        tool_name="discover_company",
        operation=run_company_discovery,
        source_system="Company Discovery",
        company_name=company_name,
        jurisdiction=jurisdiction,
        max_sources=max_sources,
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
