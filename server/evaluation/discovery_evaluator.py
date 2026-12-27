"""Deterministic first-pass evaluator for Discovery Agent output.

Semantic relevance and true legal-entity resolution are deliberately marked as
not independently proven by this deterministic evaluator.
"""
from __future__ import annotations
from typing import Any
from .base import build_result, check
from .store import save_evaluation


def evaluate_discovery_output(output: dict[str, Any], persist: bool = True) -> dict[str, Any]:
    summary = output.get("discovery_summary") or {}
    metadata = output.get("execution_metadata") or {}
    sources = output.get("discovered_sources") or []
    documents = output.get("fetched_documents") or []
    failures = output.get("failed_sources") or []
    diagnostics = output.get("search_diagnostics") or {}
    execution_id = str(metadata.get("execution_id") or "missing-execution-id")
    company = str(output.get("input_company_name") or "").strip()
    queries = int(summary.get("query_count") or 0)
    attempted = int(diagnostics.get("attempted_query_count") or 0)
    succeeded = int(diagnostics.get("successful_query_count") or 0)
    errored = int(diagnostics.get("failed_query_count") or 0)

    checks = [
        check("input_contract", bool(company), 5, "A non-empty company name is required.", "critical"),
        check("search_execution", attempted > 0 and succeeded > 0, 10,
              "At least one search query must return a provider response.", "high",
              {"attempted": attempted, "succeeded": succeeded, "failed": errored}),
        check("discovery_coverage", len(sources) > 0, 15,
              "At least one candidate source should be discovered; zero results require investigation.", "high",
              {"candidate_count": len(sources)}),
        check("candidate_metadata", bool(sources) and all(
            bool(str(s.get("url") or "").strip()) and bool(str(s.get("source_id") or "").strip())
            and bool(str(s.get("source_type") or "").strip()) for s in sources), 15,
            "Candidates must include URL, stable source ID, and source classification.", "high"),
        check("authority_signals", bool(sources) and all(bool(s.get("classification_rationale")) for s in sources), 10,
              "Each candidate must include a classification rationale; this is a signal, not proof of authority.", "medium"),
        check("identity_handoff", output.get("resolution_status") == "pending_verification", 15,
              "Discovery must explicitly defer identity verification rather than assert an unsupported identity.", "critical"),
        check("acquisition_outcomes", len(documents) + len(failures) == len(sources), 10,
              "Every candidate should have a recorded fetched or failed acquisition outcome.", "high",
              {"candidates": len(sources), "fetched": len(documents), "failed": len(failures)}),
        check("evidence_provenance", not documents or all(
            bool(d.get("evidence_id")) and bool(d.get("url")) and bool(d.get("retrieved_at"))
            for d in documents), 10,
            "When documents are fetched, each must link to an evidence ID, URL, and retrieval timestamp. No fetched documents makes this check not applicable.", "critical"),
        check("source_limit", len(sources) <= int(summary.get("max_sources") or max(len(sources), 1)), 5,
              "Candidate count must not exceed the configured source limit.", "critical"),
        check("search_diagnostics", len(diagnostics.get("query_results") or []) == queries, 5,
              "Search diagnostics must retain one outcome per planned query.", "medium"),
    ]

    critical = []
    if not company:
        critical.append("Missing company name in Discovery Agent output.")
    if output.get("resolution_status") not in {"pending_verification", "ambiguous", "verified"}:
        critical.append("Unexpected or missing identity resolution state.")
    # A failed critical check must override a numerically high aggregate score.
    critical.extend(
        f"Critical evaluation check failed: {item.check_id}."
        for item in checks
        if item.status == "failed" and item.severity == "critical"
    )
    remediation = []
    if succeeded == 0:
        remediation.append("Inspect search provider errors and verify provider availability before changing query strategy.")
    if not sources:
        remediation.append("Check query quality, provider response content, jurisdiction terms, and candidate filtering.")
    if sources and not documents:
        remediation.append("Inspect retrieval failures, URL safety decisions, content types, and evidence registration.")
    if output.get("resolution_status") == "pending_verification":
        remediation.append("Pass candidates to a dedicated identity/source-validation stage; do not treat the company as verified.")

    result = build_result("discovery_agent", execution_id, checks, critical, remediation,
                          retryable=(succeeded == 0 or (not sources and succeeded > 0)))
    if succeeded == 0:
        # A provider outage is a hard failure, but it is recoverable on retry.
        result["status"] = "failed"
        result["retryable"] = True
    result["semantic_evaluation"] = {
        "status": "deferred",
        "reason": "This initial AQEF release performs deterministic checks only. Semantic source relevance and legal-entity identity require a separately grounded evaluator and labeled test data."
    }
    if persist:
        result["evaluation_id"] = save_evaluation(result)
    return result
