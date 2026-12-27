import json
import os
import sqlite3
import time
import uuid

from datetime import datetime, timezone
from pathlib import Path
from .config import config_value

DB_PATH = Path(os.getenv("AUDIT_DB_PATH", str(config_value("observability", "database_path", Path(__file__).resolve().parent.parent / "data" / "audit.db")))).expanduser().resolve()


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def initialize_audit_db():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tool_execution_audit (
                execution_id TEXT PRIMARY KEY,
                application TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                status TEXT NOT NULL,
                started_at TEXT NOT NULL,
                completed_at TEXT NOT NULL,
                duration_ms REAL NOT NULL,
                source_system TEXT,
                error_type TEXT
            )
        """)


def log_execution(event):

    initialize_audit_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO tool_execution_audit (
                execution_id,
                application,
                tool_name,
                status,
                started_at,
                completed_at,
                duration_ms,
                source_system,
                error_type
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event["execution_id"],
            event["application"],
            event["tool"],
            event["status"],
            event["started_at"],
            event["completed_at"],
            event["duration_ms"],
            event["source_system"],
            event["error_type"]
        ))


def execute_sync(tool_name, operation, source_system=None, **kwargs):

    execution_id = str(uuid.uuid4())
    started_at = utc_now()
    start = time.perf_counter()

    try:
        result = operation(**kwargs)
        status = "success"
        error_type = None

    except Exception as exc:
        status = "failed"
        error_type = type(exc).__name__

        log_execution({
            "execution_id": execution_id,
            "application": "Data Research Assistant",
            "tool": tool_name,
            "status": status,
            "started_at": started_at,
            "completed_at": utc_now(),
            "duration_ms": round(
                (time.perf_counter() - start) * 1000, 2
            ),
            "source_system": source_system,
            "error_type": error_type
        })

        raise

    completed_at = utc_now()

    provenance = {
        "application": "Data Research Assistant",
        "provider": "Custom MCP Server",
        "execution_id": execution_id,
        "tool": tool_name,
        "source_system": source_system,
        "started_at": started_at,
        "completed_at": completed_at,
        "duration_ms": round(
            (time.perf_counter() - start) * 1000, 2
        ),
        "execution_status": status
    }

    log_execution({
        **provenance,
        "status": status,
        "error_type": error_type
    })

    return {
        "status": status,
        "provenance": provenance,
        "data": result
    }


async def execute_async(
    tool_name, operation, source_system=None, **kwargs
):

    execution_id = str(uuid.uuid4())
    started_at = utc_now()
    start = time.perf_counter()

    try:
        result = await operation(**kwargs)
        status = "success"
        error_type = None

    except Exception as exc:
        status = "failed"
        error_type = type(exc).__name__

        log_execution({
            "execution_id": execution_id,
            "application": "Data Research Assistant",
            "tool": tool_name,
            "status": status,
            "started_at": started_at,
            "completed_at": utc_now(),
            "duration_ms": round(
                (time.perf_counter() - start) * 1000, 2
            ),
            "source_system": source_system,
            "error_type": error_type
        })

        raise

    completed_at = utc_now()

    provenance = {
        "application": "Data Research Assistant",
        "provider": "Custom MCP Server",
        "execution_id": execution_id,
        "tool": tool_name,
        "source_system": source_system,
        "started_at": started_at,
        "completed_at": completed_at,
        "duration_ms": round(
            (time.perf_counter() - start) * 1000, 2
        ),
        "execution_status": status
    }

    log_execution({
        **provenance,
        "status": status,
        "error_type": error_type
    })

    return {
        "status": status,
        "provenance": provenance,
        "data": result
    }