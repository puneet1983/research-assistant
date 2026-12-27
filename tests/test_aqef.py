import json
from server.evaluation.discovery_evaluator import evaluate_discovery_output
from server.evaluation.store import get_evaluation


def sample_output():
    return {
        "input_company_name": "Infosys",
        "resolution_status": "pending_verification",
        "discovery_summary": {"query_count": 1, "candidate_source_count": 1, "fetched_source_count": 1, "failed_source_count": 0, "max_sources": 2},
        "search_diagnostics": {"attempted_query_count": 1, "successful_query_count": 1, "failed_query_count": 0,
                               "query_results": [{"query": "Infosys official website", "status": "success", "result_count": 1}]},
        "discovered_sources": [{"source_id": "SRC-1", "url": "https://example.com", "source_type": "other_public_source",
                                "classification_rationale": "test", "retrieval_status": "fetched"}],
        "fetched_documents": [{"evidence_id": "E-1", "url": "https://example.com", "retrieved_at": "2026-01-01T00:00:00Z"}],
        "failed_sources": [],
        "execution_metadata": {"execution_id": "TEST-EXEC-1"},
    }


def test_discovery_evaluator_passes_structurally_valid_output(tmp_path, monkeypatch):
    monkeypatch.setenv("EVALUATION_DB_PATH", str(tmp_path / "eval.db"))
    result = evaluate_discovery_output(sample_output())
    assert result["status"] == "passed"
    assert result["score"] == 100
    assert result["evaluation_id"]
    assert get_evaluation(result["evaluation_id"])["execution_id"] == "TEST-EXEC-1"


def test_discovery_evaluator_fails_when_search_provider_has_no_success(tmp_path, monkeypatch):
    monkeypatch.setenv("EVALUATION_DB_PATH", str(tmp_path / "eval.db"))
    output = sample_output()
    output["search_diagnostics"]["successful_query_count"] = 0
    output["search_diagnostics"]["failed_query_count"] = 1
    output["search_diagnostics"]["query_results"] = [{"query": "x", "status": "error", "error": "timeout"}]
    result = evaluate_discovery_output(output, persist=False)
    assert result["status"] == "failed"
    assert result["retryable"] is True


def test_discovery_evaluator_detects_missing_provenance():
    output = sample_output()
    output["fetched_documents"][0].pop("evidence_id")
    result = evaluate_discovery_output(output, persist=False)
    assert result["status"] in {"conditional_pass", "failed"}
    check = next(c for c in result["checks"] if c["check_id"] == "evidence_provenance")
    assert check["status"] == "failed"
