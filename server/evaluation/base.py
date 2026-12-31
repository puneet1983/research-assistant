"""Shared AQEF scoring and decision policy."""
from __future__ import annotations
from typing import Iterable
from server.config import config_value
from .models import EvaluationCheck, EvaluationResult

EVALUATOR_VERSION = "0.2.0"


def build_result(agent_name: str, execution_id: str, checks: Iterable[EvaluationCheck],
                 critical_findings: list[str] | None = None,
                 remediation: list[str] | None = None,
                 retryable: bool = False) -> dict:
    checks = list(checks)
    applicable = [c for c in checks if c.status != "not_applicable"]
    total_weight = sum(max(0.0, c.weight) for c in applicable)
    score = round(100.0 * sum(c.score for c in applicable) / total_weight, 2) if total_weight else 0.0
    pass_threshold = float(config_value("evaluation", "pass_threshold", 85))
    conditional_threshold = float(config_value("evaluation", "conditional_threshold", 70))
    critical = list(critical_findings or [])
    if critical:
        status = "failed"
    elif score >= pass_threshold:
        status = "passed"
    elif score >= conditional_threshold:
        status = "conditional_pass"
    else:
        status = "failed"
    result = EvaluationResult(
        agent_name=agent_name, execution_id=execution_id,
        evaluator_version=EVALUATOR_VERSION, status=status, score=score,
        threshold=pass_threshold, checks=checks, critical_findings=critical,
        remediation=list(remediation or []),
        retryable=bool(retryable and not critical and status == "failed"),
    )
    return result.to_dict()


def check(check_id: str, passed: bool, weight: float, reason: str,
          severity: str = "medium", details: dict | None = None) -> EvaluationCheck:
    return EvaluationCheck(check_id, "passed" if passed else "failed", weight,
                           weight if passed else 0.0, "info" if passed else severity,
                           reason, details or {})


def not_applicable(check_id: str, weight: float, reason: str,
                   details: dict | None = None) -> EvaluationCheck:
    return EvaluationCheck(check_id, "not_applicable", weight, 0.0, "info",
                           reason, details or {})
