
"""
Company Intake and Registry
Phase 1 of the Enterprise Agentic Data Acquisition Platform.

Responsibilities:
- Register a company from user input.
- Normalize company names.
- Maintain a unique company identifier.
- Store optional identifiers and metadata.
- Track company identity verification status.

Important:
Registration does not mean identity verification.
"""

import json
import os
import re
import sqlite3
import uuid
import unicodedata

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "platform.db"

DB_PATH = Path(
    os.getenv("PLATFORM_DB_PATH", str(DEFAULT_DB_PATH))
)


# ---------------------------------------------------------
# Database connection
# ---------------------------------------------------------

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row

    return conn


# ---------------------------------------------------------
# Utility functions
# ---------------------------------------------------------

def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


def normalize_company_name(company_name: str) -> str:
    if not company_name or not company_name.strip():
        raise ValueError("Company name is required.")

    normalized = unicodedata.normalize("NFKC", company_name)
    normalized = normalized.casefold()
    normalized = re.sub(r"\s+", " ", normalized)

    return normalized.strip()


def serialize_json(value):
    return json.dumps(value or {}, ensure_ascii=False)


def deserialize_json(value):
    if not value:
        return {}

    return json.loads(value)


# ---------------------------------------------------------
# Database initialization
# ---------------------------------------------------------

def initialize_database():
    conn = get_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                company_id TEXT PRIMARY KEY,
                input_name TEXT NOT NULL,
                normalized_name TEXT NOT NULL,
                legal_name TEXT,
                jurisdiction TEXT NOT NULL,
                website_url TEXT,
                identifiers_json TEXT,
                metadata_json TEXT,
                resolution_status TEXT NOT NULL,
                resolution_notes TEXT,
                verification_evidence_json TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,

                UNIQUE(normalized_name, jurisdiction)
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_companies_resolution_status
            ON companies(resolution_status)
        """)

        conn.commit()

    finally:
        conn.close()


# ---------------------------------------------------------
# Company registration
# ---------------------------------------------------------

def register_company(
    company_name: str,
    jurisdiction: str = "unspecified",
    legal_name: Optional[str] = None,
    website_url: Optional[str] = None,
    identifiers: Optional[dict] = None,
    metadata: Optional[dict] = None
):
    """
    Register a company.

    The company is created with pending_verification status.
    User-supplied information is not independently verified.
    """

    normalized_name = normalize_company_name(company_name)

    jurisdiction = (jurisdiction or "unspecified").strip().upper()

    if not jurisdiction:
        jurisdiction = "UNSPECIFIED"

    if identifiers is not None and not isinstance(identifiers, dict):
        raise ValueError("Identifiers must be a dictionary.")

    if metadata is not None and not isinstance(metadata, dict):
        raise ValueError("Metadata must be a dictionary.")

    now = current_timestamp()
    proposed_id = str(uuid.uuid4())

    conn = get_connection()

    try:
        existing = conn.execute("""
            SELECT *
            FROM companies
            WHERE normalized_name = ?
              AND jurisdiction = ?
        """, (normalized_name, jurisdiction)).fetchone()

        if existing:
            return {
                "success": True,
                "created": False,
                "company": dict(existing),
                "message": "Company already exists."
            }

        conn.execute("""
            INSERT INTO companies (
                company_id,
                input_name,
                normalized_name,
                legal_name,
                jurisdiction,
                website_url,
                identifiers_json,
                metadata_json,
                resolution_status,
                resolution_notes,
                verification_evidence_json,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            proposed_id,
            company_name.strip(),
            normalized_name,
            legal_name,
            jurisdiction,
            website_url,
            serialize_json(identifiers),
            serialize_json(metadata),
            "pending_verification",
            "Awaiting company identity resolution.",
            serialize_json({}),
            now,
            now
        ))

        conn.commit()

        company = conn.execute("""
            SELECT *
            FROM companies
            WHERE company_id = ?
        """, (proposed_id,)).fetchone()

        return {
            "success": True,
            "created": True,
            "identity_verified": False,
            "company": dict(company),
            "message": "Company registered and awaiting verification."
        }

    finally:
        conn.close()


# ---------------------------------------------------------
# Retrieve company
# ---------------------------------------------------------

def get_company(company_id: str):
    conn = get_connection()

    try:
        row = conn.execute("""
            SELECT *
            FROM companies
            WHERE company_id = ?
        """, (company_id,)).fetchone()

        if not row:
            return {
                "success": False,
                "message": "Company not found."
            }

        return {
            "success": True,
            "company": dict(row)
        }

    finally:
        conn.close()


# ---------------------------------------------------------
# List companies
# ---------------------------------------------------------

def list_companies(limit: int = 50):
    limit = max(1, min(int(limit), 200))

    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT *
            FROM companies
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return {
            "success": True,
            "count": len(rows),
            "companies": [dict(row) for row in rows]
        }

    finally:
        conn.close()


# ---------------------------------------------------------
# Update verification status
# ---------------------------------------------------------

def update_resolution_status(
    company_id: str,
    status: str,
    resolution_notes: str = "",
    verification_evidence: Optional[dict] = None
):
    """
    Update the company identity resolution result.

    This function should be called by the identity-resolution
    workflow after validating authoritative evidence.
    """

    allowed_statuses = {
        "pending_verification",
        "verified",
        "ambiguous",
        "rejected"
    }

    if status not in allowed_statuses:
        raise ValueError(
            f"Invalid status. Allowed values: {allowed_statuses}"
        )

    if verification_evidence is not None and not isinstance(
        verification_evidence, dict
    ):
        raise ValueError("Verification evidence must be a dictionary.")

    conn = get_connection()

    try:
        cursor = conn.execute("""
            UPDATE companies
            SET
                resolution_status = ?,
                resolution_notes = ?,
                verification_evidence_json = ?,
                updated_at = ?
            WHERE company_id = ?
        """, (
            status,
            resolution_notes,
            serialize_json(verification_evidence),
            current_timestamp(),
            company_id
        ))

        conn.commit()

        if cursor.rowcount == 0:
            return {
                "success": False,
                "message": "Company not found."
            }

        return {
            "success": True,
            "company_id": company_id,
            "resolution_status": status
        }

    finally:
        conn.close()


def update_company_profile(
    company_id: str,
    profile: dict,
    verification_evidence: dict,
    resolution_status: str = "pending_verification"
):
    """
    Update a registered company using discovered information.

    Only non-empty discovered fields are applied.
    Existing information is preserved when a new value is absent.
    """

    allowed_statuses = {
        "pending_verification",
        "verified",
        "ambiguous",
        "rejected"
    }

    if resolution_status not in allowed_statuses:
        raise ValueError("Invalid resolution status.")

    if not isinstance(profile, dict):
        raise ValueError("Profile must be a dictionary.")

    if not isinstance(verification_evidence, dict):
        raise ValueError("Verification evidence must be a dictionary.")

    conn = get_connection()

    try:
        row = conn.execute(
            "SELECT * FROM companies WHERE company_id = ?",
            (company_id,)
        ).fetchone()

        if not row:
            return {
                "success": False,
                "message": "Company not found."
            }

        # Never overwrite existing information with null or blanks.
        def usable(value):
            return value is not None and value != "" and value != []

        legal_name = (
            profile.get("legal_name")
            if usable(profile.get("legal_name"))
            else row["legal_name"]
        )

        website_url = (
            profile.get("website_url")
            if usable(profile.get("website_url"))
            else row["website_url"]
        )

        identifiers = deserialize_json(row["identifiers_json"])
        metadata = deserialize_json(row["metadata_json"])

        for key in ("cin", "lei", "ticker", "isin", "registration_number"):
            value = profile.get(key)
            if usable(value):
                identifiers[key] = value

        metadata["company_profile"] = {
            **metadata.get("company_profile", {}),
            **{
                key: value
                for key, value in profile.items()
                if usable(value)
            }
        }

        conn.execute("""
            UPDATE companies
            SET
                legal_name = ?,
                website_url = ?,
                identifiers_json = ?,
                metadata_json = ?,
                resolution_status = ?,
                verification_evidence_json = ?,
                resolution_notes = ?,
                updated_at = ?
            WHERE company_id = ?
        """, (
            legal_name,
            website_url,
            serialize_json(identifiers),
            serialize_json(metadata),
            resolution_status,
            serialize_json(verification_evidence),
            "Company profile enriched through discovery workflow.",
            current_timestamp(),
            company_id
        ))

        conn.commit()

        return {
            "success": True,
            "company_id": company_id,
            "resolution_status": resolution_status,
            "updated_fields": [
                key for key, value in profile.items() if usable(value)
            ]
        }

    finally:
        conn.close()

# ---------------------------------------------------------
# Initialize database on module import
# ---------------------------------------------------------

initialize_database()
