
"""
Company Discovery Orchestrator.

Uses the existing research search, fetch and evidence components.
Returns source-backed material for the company-discovery skill.
"""

from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import urlparse
import asyncio
import hashlib

from .research import (
    search_research_sources,
    fetch_source,
)
from .evidence import register_evidence


MAX_SEARCH_RESULTS_PER_QUERY = 5
MAX_SOURCES_TO_FETCH = 12
MAX_CONCURRENT_FETCHES = 3


def _timestamp():
    return datetime.now(timezone.utc).isoformat()


def _source_id(url: str) -> str:
    return "SRC-" + hashlib.sha256(
        url.encode("utf-8")
    ).hexdigest()[:12].upper()


def _classify_source(url: str) -> str:
    """
    Initial domain-based classification.
    This is a discovery hint, not proof of authority.
    """

    domain = urlparse(url).netloc.lower()
    domain = domain.removeprefix("www.")

    official_domains = (
        ".gov",
        ".gov.in",
        ".gov.uk",
        ".sec.gov",
        "mca.gov.in",
        "nseindia.com",
        "bseindia.com",
        "gleif.org",
        "companieshouse.gov.uk",
    )

    if any(domain.endswith(item) for item in official_domains):
        return "government_or_regulatory"

    return "other_public_source"


def _build_queries(company_name: str) -> list[str]:
    """
    Generate search queries across company profile dimensions.
    """

    topics = [
        "official company website",
        "legal name company registration country headquarters",
        "company registration number corporate registry",
        "LEI legal entity identifier",
        "stock exchange listing ticker symbol ISIN",
        "industry sector business activities products services",
        "annual report financial statements revenue",
        "directors board of directors leadership",
        "parent company subsidiaries corporate structure",
        "registered office address company status incorporation date",
    ]

    return [
        f'"{company_name}" {topic}'
        for topic in topics
    ]



async def _search_one(query: str) -> dict:
    try:
        result = await search_research_sources(
            query=query,
            limit=5,
        )

        return {
            "query": query,
            "status": "success",
            "results_returned": result.get("count", 0),
            "results": result.get("results", []),
            "provider": result.get("provider"),
            "diagnostics": result.get("diagnostics", {}),
        }

    except Exception as exc:
        return {
            "query": query,
            "status": "failed",
            "results_returned": 0,
            "results": [],
            "error": str(exc),
        }



async def _fetch_one(url: str, semaphore: asyncio.Semaphore):
    async with semaphore:
        try:
            return await fetch_source(url)
        except Exception as exc:
            return {
                "url": url,
                "error": str(exc),
            }


async def discover_company(
    company_name: str,
    jurisdiction: str = "",
    max_sources: int = MAX_SOURCES_TO_FETCH,
) -> dict:
    """
    Discover public company information from a company name.

    Args:
        company_name: Required company name.
        jurisdiction: Optional country or jurisdiction.
        max_sources: Maximum number of unique sources to fetch.

    Returns:
        Search results, fetched documents, evidence IDs,
        source metadata and discovery limitations.
    """

    company_name = company_name.strip()

    if not company_name:
        raise ValueError("company_name is required.")

    max_sources = max(
        1,
        min(int(max_sources), MAX_SOURCES_TO_FETCH)
    )

    queries = _build_queries(company_name)

    if jurisdiction:
        queries = [
            f"{query} {jurisdiction}"
            for query in queries
        ]

    # -------------------------------------------------
    # 1. Search multiple company information categories
    # -------------------------------------------------

    search_results = await asyncio.gather(
        *[_search_one(query, limit=5) for query in queries]
    )

    # Aggregate search execution metrics
    successful_searches = sum(
        1 for result in search_results
        if result.get("status") == "success"
    )

    failed_searches = sum(
        1 for result in search_results
        if result.get("status") != "success"
    )

    total_results_returned = sum(
        result.get("results_returned", 0)
        for result in search_results
    )

    unique_urls = {
        item["url"]
        for result in search_results
        for item in result.get("results", [])
        if item.get("url")
    }

    search_metrics = {
        "queries_generated": len(queries),
        "successful_searches": successful_searches,
        "failed_searches": failed_searches,
        "total_results_returned": total_results_returned,
        "unique_candidate_urls": len(unique_urls),
    }

    # -------------------------------------------------
    # 2. Deduplicate URLs
    # -------------------------------------------------

    unique_sources = {}

    for result in search_results:
        for item in result.get("results", []):
            url = item.get("url", "").strip()

            if not url:
                continue

            if url not in unique_sources:
                unique_sources[url] = {
                    "source_id": _source_id(url),
                    "title": item.get("title", ""),
                    "url": url,
                    "snippet": item.get("snippet", ""),
                    "search_query": result.get("query", ""),
                    "source_type": _classify_source(url),
                    "retrieval_status": "not_fetched",
                }

    candidates = list(unique_sources.values())

    # Prioritize apparent government/regulatory domains.
    candidates.sort(
        key=lambda x: (
            x["source_type"] != "government_or_regulatory"
        )
    )

    candidates = candidates[:max_sources]

    # -------------------------------------------------
    # 3. Fetch public source content
    # -------------------------------------------------

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_FETCHES)

    fetched_results = await asyncio.gather(
        *[
            _fetch_one(item["url"], semaphore)
            for item in candidates
        ]
    )

    # -------------------------------------------------
    # 4. Register fetched source evidence
    # -------------------------------------------------

    documents = []
    failures = []

    for candidate, fetched in zip(candidates, fetched_results):

        if fetched.get("error"):
            candidate["retrieval_status"] = "failed"
            candidate["error"] = fetched["error"]
            failures.append({
                "source_id": candidate["source_id"],
                "url": candidate["url"],
                "error": fetched["error"],
            })
            continue

        evidence = register_evidence(
            source_title=fetched.get("title") or candidate["title"],
            source_url=fetched["url"],
            evidence_text=fetched.get("text", ""),
            metadata={
                "company_name": company_name,
                "source_id": candidate["source_id"],
                "source_type": candidate["source_type"],
                "discovery_query": candidate["search_query"],
                "retrieved_at": fetched.get("retrieved_at"),
                "discovery_method": "company_discovery",
            },
        )

        candidate["retrieval_status"] = "fetched"
        candidate["evidence_id"] = evidence["evidence_id"]
        candidate["retrieved_at"] = fetched.get("retrieved_at")
        candidate["content_sha256"] = evidence["content_sha256"]

        documents.append({
            "source_id": candidate["source_id"],
            "evidence_id": evidence["evidence_id"],
            "title": fetched.get("title"),
            "url": fetched.get("url"),
            "source_type": candidate["source_type"],
            "retrieved_at": fetched.get("retrieved_at"),
            "text": fetched.get("text", ""),
            "characters": fetched.get("characters", 0),
            "truncated": fetched.get("truncated", False),
        })

    # -------------------------------------------------
    # 5. Return discovery package
    # -------------------------------------------------

    return {
         "status": "success",
        "company_name": company_name,

        "search_metrics": search_metrics,

        "candidate_sources": len(unique_urls),
        "sources_fetched": len(fetched_results),
        "evidence_registered": len(evidence),

    "query_execution": search_results,


        "execution": {
            "workflow": "company_discovery",
            "company_name": company_name,
            "jurisdiction": jurisdiction or None,
            "started_or_completed_at": _timestamp(),
        },

        "discovery_summary": {
            "query_count": len(queries),
            "candidate_source_count": len(candidates),
            "fetched_source_count": len(documents),
            "failed_source_count": len(failures),
        },

        "search_queries": queries,

        "discovered_sources": candidates,

        "fetched_documents": documents,

        "failed_sources": failures,

        "company_profile": {
            "legal_name": None,
            "website_url": None,
            "jurisdiction": jurisdiction or None,
            "registration_number": None,
            "cin": None,
            "lei": None,
            "ticker": None,
            "isin": None,
            "industry": None,
            "sector": None,
            "business_description": None,
            "registered_address": None,
            "headquarters": None,
            "parent_company": None,
            "subsidiaries": [],
            "leadership": [],
            "revenue": None,
            "employee_count": None,
        },

        "resolution_status": "pending_verification",

        "next_agent_action": (
            "Load company-discovery skill and extract "
            "company profile fields from fetched_documents. "
            "Attach evidence IDs and source URLs to each field."
        ),

        "limitations": [
            "Search results are discovery leads, not verified facts.",
            "Domain classification is heuristic and does not prove source authority.",
            "A fetched webpage does not prove company identity.",
            "The company profile has not yet been extracted or verified.",
            "Search availability and coverage depend on the search provider.",
        ],
    }
