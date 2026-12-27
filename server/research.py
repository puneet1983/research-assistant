from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from urllib.parse import quote_plus
import re

import httpx
from bs4 import BeautifulSoup

from .safety import validate_public_http_url
from .config import config_value

TIMEOUT = float(config_value("search", "timeout_seconds", 20))
FETCH_TIMEOUT = float(config_value("retrieval", "timeout_seconds", 20))
MAX_PAGE_CHARS = int(config_value("retrieval", "max_page_chars", 20_000))
USER_AGENT = config_value("search", "user_agent", "DataResearchAssistant/0.1")


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str
    source: str


async def search_research_sources(query: str, limit: int = 5) -> dict:
    """Demo search using DuckDuckGo's public HTML endpoint.

    For production, replace this with a supported/licensed search API.
    """
    query = query.strip()
    if not query:
        raise ValueError("query must not be empty")
    limit = max(1, min(int(limit), 10))
    endpoint = "https://html.duckduckgo.com/html/?q=" + quote_plus(query)
    headers = {"User-Agent": USER_AGENT}

    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True, headers=headers) as client:
        response = await client.get(endpoint)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    results: list[SearchResult] = []
    for item in soup.select(".result"):
        link = item.select_one(".result__a")
        snippet = item.select_one(".result__snippet")
        if not link or not link.get("href"):
            continue
        url = link["href"]
        try:
            validate_public_http_url(url)
        except ValueError:
            continue
        results.append(
            SearchResult(
                title=link.get_text(" ", strip=True),
                url=url,
                snippet=snippet.get_text(" ", strip=True) if snippet else "",
                source="DuckDuckGo HTML",
            )
        )
        if len(results) >= limit:
            break

    return {
        "query": query,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "count": len(results),
        "results": [asdict(item) for item in results],
        "note": "Search results are discovery leads; open and verify sources before relying on them.",
    }


async def fetch_source(url: str) -> dict:
    """Fetch a public webpage and extract readable text."""
    validate_public_http_url(url)
    headers = {"User-Agent": USER_AGENT}
    async with httpx.AsyncClient(timeout=FETCH_TIMEOUT, follow_redirects=bool(config_value("retrieval", "follow_redirects", False)), headers=headers) as client:
        response = await client.get(url)
        response.raise_for_status()

    # Re-check the final URL even though redirects are disabled.
    final_url = str(response.url)
    validate_public_http_url(final_url)

    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type and "text/plain" not in content_type:
        raise ValueError(f"Unsupported content type: {content_type}")

    if "text/html" in content_type:
        soup = BeautifulSoup(response.text, "html.parser")
        for node in soup(["script", "style", "nav", "footer", "header", "noscript"]):
            node.decompose()
        title = soup.title.get_text(" ", strip=True) if soup.title else final_url
        text = soup.get_text(" ", strip=True)
    else:
        title = final_url
        text = response.text

    text = re.sub(r"\s+", " ", text).strip()[:MAX_PAGE_CHARS]
    return {
        "title": title,
        "url": final_url,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "text": text,
        "characters": len(text),
        "truncated": len(text) >= MAX_PAGE_CHARS,
    }


def summarize_findings(topic: str, findings: list[dict]) -> dict:
    """Create a transparent structured digest from user/model-supplied findings."""
    if not topic.strip():
        raise ValueError("topic must not be empty")
    normalized = []
    for index, finding in enumerate(findings, start=1):
        normalized.append({
            "id": finding.get("id", f"F{index}"),
            "claim": str(finding.get("claim", "")).strip(),
            "evidence": str(finding.get("evidence", "")).strip(),
            "source_url": str(finding.get("source_url", "")).strip(),
            "published_date": str(finding.get("published_date", "Not provided")).strip(),
            "confidence": str(finding.get("confidence", "Unassessed")).strip(),
        })
    return {
        "topic": topic,
        "finding_count": len(normalized),
        "findings": normalized,
        "limitations": [
            "This tool organizes supplied findings; it does not independently verify factual accuracy.",
            "Publication dates and confidence should be checked against the original sources.",
        ],
    }


def create_research_report(topic: str, findings: list[dict], audience: str = "general") -> dict:
    if not topic.strip():
        raise ValueError("topic must not be empty")
    lines = [
        f"# Research Report: {topic.strip()}",
        "",
        f"**Audience:** {audience}",
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## Executive summary",
        "",
        f"This report organizes {len(findings)} supplied findings about {topic.strip()}. "
        "Claims should be checked against their original sources before consequential use.",
        "",
        "## Findings",
        "",
    ]
    if not findings:
        lines.append("No findings were supplied.")
    for i, item in enumerate(findings, start=1):
        claim = str(item.get("claim", "Unspecified finding")).strip()
        evidence = str(item.get("evidence", "")).strip()
        source = str(item.get("source_url", "")).strip()
        date = str(item.get("published_date", "Not provided")).strip()
        lines.extend([
            f"### {i}. {claim}",
            "",
            evidence or "Evidence summary not provided.",
            "",
            f"- Published: {date}",
            f"- Source: {source or 'Not provided'}",
            "",
        ])
    lines.extend([
        "## Evidence gaps and limitations",
        "",
        "- Verify source authority, publication date, methodology, and whether the source supports each claim.",
        "- Distinguish reported facts, estimates, opinions, and model-generated interpretations.",
        "- This report is a research aid, not a substitute for primary-source review.",
        "",
    ])
    return {
        "topic": topic,
        "format": "markdown",
        "report": "\n".join(lines),
        "finding_count": len(findings),
    }
