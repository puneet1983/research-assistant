
import os
import gradio as gr

from server.company_discovery import discover_company as run_company_discovery

from server.research import (
    search_research_sources as search_sources,
    fetch_source as fetch_page,
    summarize_findings as summarize,
    create_research_report as build_report,
)

from server.evidence import (
    register_evidence as save_evidence,
    validate_research_package as validate_package,
)

from server.skill_registry import (
    list_skills as get_skill_catalog,
    load_skill as get_skill_instructions,
)

from server.observability import execute_sync, execute_async

import spaces

@spaces.GPU(duration=10)
def zerogpu_startup_check():
    """Registered ZeroGPU handler; not used by research tools."""
    return "ZeroGPU handler registered."

# --------------------------------------------------
# MCP TOOL 1: List Skills
# --------------------------------------------------

def list_skills() -> dict:
    """List all available research skills and their descriptions."""
    return execute_sync(
        tool_name="list_skills",
        operation=get_skill_catalog,
    )


# --------------------------------------------------
# MCP TOOL 2: Load Skill
# --------------------------------------------------

def load_skill(name: str) -> dict:
    """
    Load the full instructions for a research skill.

    Args:
        name: Skill name, such as discovery or validation.
    """
    return get_skill_instructions(name)


# --------------------------------------------------
# MCP TOOL 3: Search Research Sources
# --------------------------------------------------

async def search_research_sources(
    query: str,
    limit: int = 5,
) -> dict:
    """
    Search the public web for research sources.

    Args:
        query: Research topic or search query.
        limit: Maximum number of results, between 1 and 10.
    """
    return await execute_async(
        tool_name="search_research_sources",
        operation=search_sources,
        source_system="DuckDuckGo HTML",
        query=query,
        limit=limit,
    )


# --------------------------------------------------
# MCP TOOL 4: Fetch Source
# --------------------------------------------------

async def fetch_source(url: str) -> dict:
    """
    Fetch a public webpage and extract readable text.

    Args:
        url: Public HTTP or HTTPS webpage URL.
    """
    return await fetch_page(url=url)


# --------------------------------------------------
# MCP TOOL 5: Register Evidence
# --------------------------------------------------

def register_evidence(
    source_title: str,
    source_url: str,
    evidence_text: str,
    published_date: str = "",
    metadata: dict | None = None,
) -> dict:
    """
    Register extracted research evidence in the evidence database.

    Args:
        source_title: Title of the source.
        source_url: Original source URL.
        evidence_text: Extracted evidence text.
        published_date: Publication date, if known.
        metadata: Optional source metadata.
    """
    return execute_sync(
        tool_name="register_evidence",
        operation=save_evidence,
        source_system="User supplied source",
        source_title=source_title,
        source_url=source_url,
        evidence_text=evidence_text,
        published_date=published_date,
        metadata=metadata,
    )


# --------------------------------------------------
# MCP TOOL 6: Validate Research Package
# --------------------------------------------------

def validate_research_package(
    topic: str,
    findings: list[dict],
) -> dict:
    """
    Validate research findings and their evidence references.

    Args:
        topic: Research topic.
        findings: List of findings with claims and evidence IDs.
    """
    return validate_package(
        topic=topic,
        findings=findings,
    )


# --------------------------------------------------
# MCP TOOL 7: Summarize Findings
# --------------------------------------------------

def summarize_findings(
    topic: str,
    findings: list[dict],
) -> dict:
    """
    Organize supplied research findings into a structured summary.

    Args:
        topic: Research topic.
        findings: List of research findings.
    """
    return summarize(
        topic=topic,
        findings=findings,
    )


# --------------------------------------------------
# MCP TOOL 8: Create Research Report
# --------------------------------------------------

def create_research_report(
    topic: str,
    findings: list[dict],
    audience: str = "general",
) -> dict:
    """
    Generate a structured Markdown research report.

    Args:
        topic: Research topic.
        findings: List of research findings.
        audience: Intended report audience.
    """
    return build_report(
        topic=topic,
        findings=findings,
        audience=audience,
    )


# --------------------------------------------------
# MCP TOOL 9: Discover Company
# --------------------------------------------------

async def discover_company(
    company_name: str,
    jurisdiction: str = "",
    max_sources: int = 12,
) -> dict:
    """
    Discover company information from a company name.

    Searches for legal identity, official website, registration,
    exchange listing, business profile, leadership and financial sources.

    Args:
        company_name: Company name supplied by the user.
        jurisdiction: Optional country or jurisdiction.
        max_sources: Maximum unique public sources to fetch.
    """

    return await execute_async(
        tool_name="discover_company",
        operation=run_company_discovery,
        source_system="Company Discovery",
        company_name=company_name,
        jurisdiction=jurisdiction,
        max_sources=max_sources,
    )

# --------------------------------------------------
# Gradio Application and MCP Registration
# --------------------------------------------------

with gr.Blocks(title="Data Research Assistant") as demo:

    gr.Markdown(
        """
        # Data Research Assistant

        MCP-powered research and evidence management platform.

        **Available capabilities**
        - Research source discovery
        - Source extraction
        - Evidence registration
        - Research validation
        - Findings summarization
        - Report generation
        - Research skill management
        """
    )

    # Register all eight functions as Gradio API endpoints.
    gr.api(list_skills)
    gr.api(load_skill)
    gr.api(search_research_sources)
    gr.api(fetch_source)
    gr.api(register_evidence)
    gr.api(validate_research_package)
    gr.api(summarize_findings)
    gr.api(create_research_report)
    gr.api(discover_company)

    # ZeroGPU startup compatibility
    hidden_button = gr.Button(visible=False)
    hidden_output = gr.Textbox(visible=False)

    hidden_button.click(
        fn=zerogpu_startup_check,
        inputs=[],
        outputs=hidden_output,
    )


if __name__ == "__main__":

    port = int(os.getenv("PORT", "7860"))

    demo.launch(
        server_name="0.0.0.0",
        server_port=port,
        mcp_server=True,
    )
