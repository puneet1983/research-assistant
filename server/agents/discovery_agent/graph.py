"""LangGraph-based company discovery agent.

The LLM plans bounded searches. Python controls search, URL retrieval and evidence writes.
"""
from __future__ import annotations

import asyncio
import hashlib
import uuid
from datetime import datetime, timezone
from typing import TypedDict, Any
from urllib.parse import urlparse

from langgraph.graph import StateGraph, START, END

from server.llm.huggingface_provider import chat_json, model_name
from server.config import config_value
from server.research import search_research_sources, fetch_source
from server.evidence import register_evidence
from server.evaluation.discovery_evaluator import evaluate_discovery_output

MAX_QUERIES = int(config_value("discovery", "max_queries", 10))
MAX_RESULTS_PER_QUERY = int(config_value("discovery", "max_results_per_query", 5))
MAX_CONCURRENT_FETCHES = int(config_value("discovery", "max_concurrent_fetches", 3))
MAX_FETCHES = int(config_value("discovery", "max_sources", 12))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _source_id(url: str) -> str:
    return "SRC-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:12].upper()


def _domain_class(url: str) -> tuple[str, str]:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    if host.endswith((".gov", ".gov.in", ".gov.uk")) or host in {"sec.gov", "mca.gov.in", "nseindia.com", "bseindia.com", "gleif.org", "companieshouse.gov.uk"}:
        return "government_or_regulatory", "Government or recognized registry domain heuristic; page authority still requires review."
    if any(x in host for x in ("investor", "ir.")):
        return "official_company_candidate", "Investor-relations hostname heuristic; ownership is not yet verified."
    return "other_public_source", "No authoritative domain match from the initial heuristic."


class DiscoveryState(TypedDict, total=False):
    company_name: str
    jurisdiction: str
    max_sources: int
    execution_id: str
    queries: list[str]
    planner_mode: str
    planner_error: str
    search_results: list[dict]
    search_diagnostics: dict
    candidates: list[dict]
    fetched_documents: list[dict]
    failures: list[dict]
    output: dict


def _fallback_queries(company: str, jurisdiction: str) -> list[str]:
    topics = [
        "official website", "legal entity name company registration", "company registry registration number",
        "LEI legal entity identifier", "stock exchange ticker ISIN listing", "industry business activities products services",
        "annual report regulatory filings", "directors board leadership", "parent company subsidiaries",
        "registered office incorporation date company status",
    ]
    suffix = f" {jurisdiction}" if jurisdiction else ""
    return [f'"{company}" {topic}{suffix}' for topic in topics]


async def plan_node(state: DiscoveryState) -> dict:
    company = state["company_name"]
    jurisdiction = state.get("jurisdiction", "")
    prompt = (
        "Create focused web search queries to discover a company's legal identity and authoritative public sources. "
        "Return JSON only: {\\\"queries\\\":[string,...]}. Use no more than 10 concise queries. "
        "Do not invent facts or URLs."
    )
    try:
        planned = await asyncio.to_thread(
            chat_json, prompt,
            f"Company: {company}\\nJurisdiction: {jurisdiction or 'not specified'}\\n"
            "Cover official website, legal registration, LEI, exchange listing, business activities, filings, ownership and leadership.",
        )
        queries = planned.get("queries", [])
        if not isinstance(queries, list):
            raise ValueError("Planner queries must be a list.")
        queries = [str(q).strip() for q in queries if str(q).strip()][:MAX_QUERIES]
        if not queries:
            raise ValueError("Planner returned no usable queries.")
        return {"queries": queries, "planner_mode": "huggingface_llm", "planner_error": ""}
    except Exception as exc:
        return {"queries": _fallback_queries(company, jurisdiction), "planner_mode": "deterministic_fallback", "planner_error": f"{type(exc).__name__}: {exc}"}


async def search_node(state: DiscoveryState) -> dict:
    async def one(query: str) -> dict:
        try:
            return await search_research_sources(query=query, limit=MAX_RESULTS_PER_QUERY)
        except Exception as exc:
            return {"query": query, "results": [], "error": f"{type(exc).__name__}: {exc}"}
    results = await asyncio.gather(*(one(q) for q in state["queries"]))
    unique: dict[str, dict] = {}
    for result in results:
        for item in result.get("results", []):
            url = str(item.get("url", "")).strip()
            if not url or url in unique:
                continue
            kind, rationale = _domain_class(url)
            unique[url] = {
                "source_id": _source_id(url), "title": item.get("title", ""), "url": url,
                "snippet": item.get("snippet", ""), "search_query": result.get("query", ""),
                "source_type": kind, "classification_rationale": rationale,
                "retrieval_status": "not_fetched",
            }
    candidates = sorted(unique.values(), key=lambda x: x["source_type"] != "government_or_regulatory")
    diagnostics = {
        "attempted_query_count": len(results),
        "successful_query_count": sum(1 for item in results if not item.get("error")),
        "failed_query_count": sum(1 for item in results if item.get("error")),
        "query_results": [
            {"query": item.get("query", ""), "status": "error" if item.get("error") else "success",
             "result_count": len(item.get("results", [])), "error": item.get("error", "")}
            for item in results
        ],
    }
    return {"search_results": results, "search_diagnostics": diagnostics,
            "candidates": candidates[:state.get("max_sources", MAX_FETCHES)]}


async def acquire_node(state: DiscoveryState) -> dict:
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_FETCHES)
    async def one(candidate: dict) -> tuple[dict, dict | None, dict | None]:
        async with semaphore:
            try:
                fetched = await fetch_source(candidate["url"])
                evidence = register_evidence(
                    source_title=fetched.get("title") or candidate["title"] or candidate["url"],
                    source_url=fetched["url"], evidence_text=fetched.get("text", ""),
                    metadata={"company_name": state["company_name"], "source_id": candidate["source_id"],
                              "source_type": candidate["source_type"], "discovery_query": candidate["search_query"],
                              "discovery_method": "langgraph_company_discovery", "execution_id": state["execution_id"]},
                )
                enriched = {**candidate, "retrieval_status": "fetched", "evidence_id": evidence["evidence_id"],
                            "retrieved_at": fetched.get("retrieved_at"), "content_sha256": evidence["content_sha256"]}
                document = {"source_id": candidate["source_id"], "evidence_id": evidence["evidence_id"],
                            "title": fetched.get("title"), "url": fetched.get("url"),
                            "source_type": candidate["source_type"], "retrieved_at": fetched.get("retrieved_at"),
                            "text": fetched.get("text", ""), "characters": fetched.get("characters", 0),
                            "truncated": fetched.get("truncated", False)}
                return enriched, document, None
            except Exception as exc:
                failed = {**candidate, "retrieval_status": "failed", "error": f"{type(exc).__name__}: {exc}"}
                return failed, None, {"source_id": candidate["source_id"], "url": candidate["url"], "error": failed["error"]}
    results = await asyncio.gather(*(one(c) for c in state.get("candidates", [])))
    return {"candidates": [x[0] for x in results],
            "fetched_documents": [x[1] for x in results if x[1]],
            "failures": [x[2] for x in results if x[2]]}


def package_node(state: DiscoveryState) -> dict:
    sources = state.get("candidates", [])
    docs = state.get("fetched_documents", [])
    return {"output": {
        "input_company_name": state["company_name"],
        "resolution_status": "pending_verification",
        "identity_candidates": [],
        "discovered_sources": sources,
        "fetched_documents": docs,
        "field_evidence": [],
        "missing_fields": ["legal_name", "jurisdiction", "registration_number", "website_url", "LEI", "ticker", "ISIN"],
        "confidence": "low",
        "discovery_summary": {"query_count": len(state.get("queries", [])), "candidate_source_count": len(sources),
                              "fetched_source_count": len(docs), "failed_source_count": len(state.get("failures", [])),
                              "max_sources": state.get("max_sources", MAX_FETCHES)},
        "search_diagnostics": state.get("search_diagnostics", {}),
        "execution_metadata": {"agent": "company_discovery", "execution_id": state["execution_id"],
                               "model": model_name(), "planner_mode": state.get("planner_mode"),
                               "planner_error": state.get("planner_error", ""), "completed_at": _now()},
        "failed_sources": state.get("failures", []),
        "limitations": ["Search results are discovery leads, not verified facts.",
                        "Domain classifications are heuristics and do not prove source authority.",
                        "Identity resolution and profile extraction are not performed in this agent stage.",
                        "Search coverage depends on the configured provider and its permitted access."]
    }}


def evaluate_node(state: DiscoveryState) -> dict:
    """Run the independent AQEF gate after packaging the discovery result."""
    output = state.get("output", {})
    evaluation = evaluate_discovery_output(output)
    return {"output": {**output, "evaluation": evaluation}}

def _build_graph():
    graph = StateGraph(DiscoveryState)
    graph.add_node("plan", plan_node)
    graph.add_node("search", search_node)
    graph.add_node("acquire", acquire_node)
    graph.add_node("package", package_node)
    graph.add_node("evaluate", evaluate_node)
    graph.add_edge(START, "plan")
    graph.add_edge("plan", "search")
    graph.add_edge("search", "acquire")
    graph.add_edge("acquire", "package")
    graph.add_edge("package", "evaluate")
    graph.add_edge("evaluate", END)
    return graph.compile()


_DISCOVERY_GRAPH = _build_graph()


async def discover_company_with_agent(company_name: str, jurisdiction: str = "", max_sources: int = 12) -> dict:
    company = (company_name or "").strip()
    if not company:
        raise ValueError("company_name is required.")
    bounded = max(1, min(int(max_sources), MAX_FETCHES))
    state: DiscoveryState = {"company_name": company, "jurisdiction": (jurisdiction or "").strip(),
                             "max_sources": bounded, "execution_id": str(uuid.uuid4())}
    result = await _DISCOVERY_GRAPH.ainvoke(state)
    return result["output"]
