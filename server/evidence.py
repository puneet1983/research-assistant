from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path\nfrom .config import config_value
from typing import Any

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "evidence.db"
MAX_EVIDENCE_CHARS = 20_000


def _db_path() -> Path:
    return Path(os.getenv("EVIDENCE_DB_PATH", str(config_value("evidence", "database_path", str(DEFAULT_DB))))).expanduser().resolve()


def _connect() -> sqlite3.Connection:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS evidence (
            evidence_id TEXT PRIMARY KEY,
            source_title TEXT NOT NULL,
            source_url TEXT NOT NULL,
            published_date TEXT,
            retrieved_at TEXT NOT NULL,
            evidence_text TEXT NOT NULL,
            content_sha256 TEXT NOT NULL,
            metadata_json TEXT NOT NULL
        )
    """)
    return conn


def register_evidence(
    source_title: str,
    source_url: str,
    evidence_text: str,
    published_date: str = "",
    metadata: dict[str, Any] | None = None,
) -> dict:
    """Persist source-backed text and return a stable evidence identifier."""
    title = source_title.strip()
    url = source_url.strip()
    text = evidence_text.strip()
    if not title or not url or not text:
        raise ValueError("source_title, source_url, and evidence_text are required")
    if len(text) > MAX_EVIDENCE_CHARS:
        text = text[:MAX_EVIDENCE_CHARS]
    digest = hashlib.sha256((url + "\n" + text).encode("utf-8")).hexdigest()
    evidence_id = "E-" + digest[:12].upper()
    retrieved_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO evidence
            (evidence_id, source_title, source_url, published_date, retrieved_at,
             evidence_text, content_sha256, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (evidence_id, title, url, published_date.strip(), retrieved_at,
             text, digest, json.dumps(metadata or {}, ensure_ascii=False)),
        )
    return {
        "evidence_id": evidence_id,
        "source_title": title,
        "source_url": url,
        "published_date": published_date.strip() or None,
        "retrieved_at": retrieved_at,
        "stored_characters": len(text),
        "content_sha256": digest,
    }


def get_evidence(evidence_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM evidence WHERE evidence_id = ?", (evidence_id,)).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["metadata"] = json.loads(result.pop("metadata_json"))
    return result


def validate_research_package(topic: str, findings: list[dict]) -> dict:
    """Run deterministic traceability/completeness checks, not semantic fact-checking."""
    if not topic.strip():
        raise ValueError("topic must not be empty")

    checks: list[dict] = []
    issues: list[dict] = []
    validated_findings: list[dict] = []
    all_refs_resolve = True
    all_findings_have_claims = True
    all_findings_have_refs = True
    quote_checks_pass = True

    for index, finding in enumerate(findings, start=1):
        finding_id = str(finding.get("id") or f"F{index}")
        claim = str(finding.get("claim") or "").strip()
        refs = finding.get("evidence_ids") or []
        if isinstance(refs, str):
            refs = [refs]
        refs = [str(ref).strip() for ref in refs if str(ref).strip()]
        quote = str(finding.get("evidence_quote") or "").strip()
        resolved = [get_evidence(ref) for ref in refs]
        missing = [ref for ref, item in zip(refs, resolved) if item is None]

        finding_issues = []
        if not claim:
            all_findings_have_claims = False
            finding_issues.append("Finding has no claim text.")
        if not refs:
            all_findings_have_refs = False
            finding_issues.append("Finding has no evidence_ids reference.")
        if missing:
            all_refs_resolve = False
            finding_issues.append("Unknown evidence IDs: " + ", ".join(missing))

        quote_matched = None
        if quote and resolved and not missing:
            quote_matched = any(quote.casefold() in item["evidence_text"].casefold() for item in resolved if item)
            if not quote_matched:
                quote_checks_pass = False
                finding_issues.append("Evidence quote was not found verbatim in the registered source text.")

        status = "fail" if (not claim or not refs or missing or quote_matched is False) else "pass"
        if finding_issues:
            issues.append({"finding_id": finding_id, "issues": finding_issues})
        validated_findings.append({
            "id": finding_id,
            "claim": claim,
            "evidence_ids": refs,
            "resolved_sources": [
                {"evidence_id": item["evidence_id"], "source_title": item["source_title"],
                 "source_url": item["source_url"], "published_date": item["published_date"],
                 "retrieved_at": item["retrieved_at"]}
                for item in resolved if item
            ],
            "quote_check": "not_requested" if not quote else ("passed" if quote_matched else "failed"),
            "status": status,
        })

    checks.extend([
        {"name": "claim_completeness", "status": "pass" if all_findings_have_claims else "fail",
         "detail": "Every finding must contain non-empty claim text."},
        {"name": "evidence_traceability", "status": "pass" if all_findings_have_refs and all_refs_resolve else "fail",
         "detail": "Every finding must reference registered evidence IDs."},
        {"name": "quoted_text_match", "status": "pass" if quote_checks_pass else "fail",
         "detail": "When evidence_quote is supplied, it must occur verbatim in at least one referenced source text."},
    ])

    if any(c["status"] == "fail" for c in checks):
        validation_status = "failed"
    elif not findings:
        validation_status = "passed_with_warnings"
        issues.append({"finding_id": None, "issues": ["No findings were supplied for validation."]})
    else:
        validation_status = "passed_with_warnings"
        issues.append({"finding_id": None, "issues": [
            "Structural checks passed. Semantic claim support, source authority, freshness, and contradictory evidence require human/AI review."
        ]})

    return {
        "topic": topic.strip(),
        "validation_status": validation_status,
        "finding_count": len(findings),
        "checks": checks,
        "issues": issues,
        "findings": validated_findings,
        "limitations": [
            "This tool validates evidence references and optional verbatim quotes; it does not prove that a source logically supports a claim.",
            "Source credibility, publication date accuracy, bias, completeness, and conflicting evidence require further review.",
        ],
    }
