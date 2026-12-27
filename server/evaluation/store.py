"""SQLite persistence for versioned AQEF evaluation records."""
from __future__ import annotations
import json
import os
import sqlite3
from pathlib import Path
from typing import Any
from server.config import config_value


def _db_path() -> Path:
    default = Path(__file__).resolve().parents[2] / "data" / "evaluation.db"
    configured = os.getenv("EVALUATION_DB_PATH", str(config_value("evaluation", "database_path", str(default))))
    return Path(configured).expanduser().resolve()


def _connect() -> sqlite3.Connection:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS agent_evaluations (
        evaluation_id TEXT PRIMARY KEY,
        execution_id TEXT NOT NULL,
        agent_name TEXT NOT NULL,
        evaluator_version TEXT NOT NULL,
        status TEXT NOT NULL,
        score REAL NOT NULL,
        threshold REAL NOT NULL,
        evaluated_at TEXT NOT NULL,
        result_json TEXT NOT NULL
    )""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_evaluations_execution ON agent_evaluations(execution_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_agent_evaluations_agent ON agent_evaluations(agent_name, evaluated_at)")
    return conn


def save_evaluation(result: dict[str, Any]) -> str:
    """Persist an evaluation result and return its evaluation ID."""
    import uuid
    evaluation_id = result.get("evaluation_id") or "EVAL-" + str(uuid.uuid4())
    payload = dict(result)
    payload["evaluation_id"] = evaluation_id
    with _connect() as conn:
        conn.execute("""INSERT INTO agent_evaluations
            (evaluation_id, execution_id, agent_name, evaluator_version, status, score, threshold, evaluated_at, result_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", (
                evaluation_id, payload["execution_id"], payload["agent_name"],
                payload["evaluator_version"], payload["status"], float(payload["score"]),
                float(payload["threshold"]), payload["evaluated_at"],
                json.dumps(payload, ensure_ascii=False, default=str),
            ))
    return evaluation_id


def get_evaluation(evaluation_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT result_json FROM agent_evaluations WHERE evaluation_id = ?", (evaluation_id,)).fetchone()
    return json.loads(row["result_json"]) if row else None
