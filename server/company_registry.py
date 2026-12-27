from __future__ import annotations

import json
import os
import re
import sqlite3
import unicodedata
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "platform.db"
VALID_RESOLUTION_STATUSES = {"pending_verification", "verified", "ambiguous", "rejected"}


def _db_path() -> Path:
    return Path(os.getenv("PLATFORM_DB_PATH", str(DEFAULT_DB))).expanduser().resolve()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return re.sub(r"\\s+", " ", normalized).strip()


def _connect() -> sqlite3.Connection:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            company_id TEXT PRIMARY KEY,
            input_name TEXT NOT NULL,
            normalized_name TEXT NOT NULL,
            legal_name TEXT,
            jurisdiction TEXT NOT NULL,
            website_url TEXT,
            identifiers_json TEXT NOT NULL,
            metadata_json TEXT NOT NULL,
            resolution_status TEXT NOT NULL,
            resolution_notes TEXT,
            verification_evidence_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(normalized_name, jurisdiction)
        )
    """)
    return conn


def _row_to_company(row: sqlite3.Row) -> dict[str, Any]:
    result = dict(row)
    result["identifiers"] = json.loads(result.pop("identifiers_json"))
    result["metadata"] = json.loads(result.pop("metadata_json"))
    result["verification_evidence"] = json.loads(
        result.pop("verification_evidence_json")
    )
    return result


def register_company(
    company_name: str,
    jurisdiction: str = "unspecified",
    legal_name: str = "",
    website_url: str = "",
    identifiers: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Register a company intake request.

    Registration is not identity verification. User-supplied names, URLs and
    identifiers remain unverified until checked against authoritative sources.
    """
    if not isinstance(company_name, str) or not company_name.strip():
        raise ValueError("company_name is required")
    if len(company_name.strip()) > 300:
        raise ValueError("company_name must be 300 characters or fewer")

    jurisdiction_value = (jurisdiction or "unspecified").strip().upper()
    if not jurisdiction_value:
        jurisdiction_value = "UNSPECIFIED"
    if len(jurisdiction_value) > 80:
        raise ValueError("jurisdiction must be 80 characters or fewer")

    normalized_name = _normalize_name(company_name)
    now = _utc_now()
    company_id = str(uuid.uuid4())
    identifiers_json = json.dumps(identifiers or {}, ensure_ascii=False, sort_keys=True)
    metadata_json = json.dumps(metadata or {}, ensure_ascii=False, sort_keys=True)

    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO companies (
                company_id, input_name, normalized_name, legal_name,
                jurisdiction, website_url, identifiers_json, metadata_json,
                resolution_status, resolution_notes, verification_evidence_json,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending_verification', NULL, '[]', ?, ?)
            ON CONFLICT(normalized_name, jurisdiction) DO NOTHING
            """,
            (
                company_id,
                company_name.strip(),
                normalized_name,
                legal_name.strip() or None,
                jurisdiction_value,
                website_url.strip() or None,
                identifiers_json,
                metadata_json,
                now,
                now,
            ),
        )

        row = conn.execute(
            """
            SELECT * FROM companies
            WHERE normalized_name = ? AND jurisdiction = ?
            """,
            (normalized_name, jurisdiction_value),
        ).fetchone()

        if row is None:
            raise RuntimeError("Company registration did not produce a record")

        existing = _row_to_company(row)
        created = existing["company_id"] == company_id

        # Enrich an existing intake record only with explicitly supplied values.
        if not created:
            merged_identifiers = {**existing["identifiers"], **(identifiers or {})}
            merged_metadata = {**existing["metadata"], **(metadata or {})}
            conn.execute(
                """
                UPDATE companies
                SET legal_name = COALESCE(?, legal_name),
                    website_url = COALESCE(?, website_url),
                    identifiers_json = ?,
                    metadata_json = ?,
                    updated_at = ?
                WHERE company_id = ?
                """,
                (
                    legal_name.strip() or None,
                    website_url.strip() or None,
                    json.dumps(merged_identifiers, ensure_ascii=False, sort_keys=True),
                    json.dumps(merged_metadata, ensure_ascii=False, sort_keys=True),
                    now,
                    existing["company_id"],
                ),
            )
            row = conn.execute(
                "SELECT * FROM companies WHERE company_id = ?",
                (existing["company_id"],),
            ).fetchone()

        result = _row_to_company(row)
        result["created"] = created
        result["identity_verified"] = result["resolution_status"] == "verified"
        result["notice"] = (
            "Company intake registered. Identity, identifiers and supplied website "
            "have not yet been independently verified."
        )
        return result


def get_company(company_id: str) -> dict[str, Any] | None:
    if not company_id or not company_id.strip():
        raise ValueError("company_id is required")
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM companies WHERE company_id = ?",
            (company_id.strip(),),
        ).fetchone()
    return _row_to_company(row) if row else None


def list_companies(limit: int = 50) -> dict[str, Any]:
    limit = max(1, min(int(limit), 200))
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM companies
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    companies = [_row_to_company(row) for row in rows]
    return {"count": len(companies), "companies": companies}
