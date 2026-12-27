"""Small, dependency-light AQEF result models and serialization helpers."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class EvaluationCheck:
    check_id: str
    status: str
    weight: float
    score: float
    severity: str = "info"
    reason: str = ""
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class EvaluationResult:
    agent_name: str
    execution_id: str
    evaluator_version: str
    status: str
    score: float
    threshold: float
    checks: list[EvaluationCheck] = field(default_factory=list)
    critical_findings: list[str] = field(default_factory=list)
    remediation: list[str] = field(default_factory=list)
    retryable: bool = False
    evaluated_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def new_evaluation_id() -> str:
    return "EVAL-" + str(uuid.uuid4())
