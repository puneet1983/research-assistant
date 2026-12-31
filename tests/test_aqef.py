from server.evaluation.discovery_evaluator import evaluate_discovery_output
from server.evaluation.store import get_evaluation


def sample_output():
    return {
        "input_company_name": "Infosys", "resolution_status": "pending_verification",
        "discovery_summary": {"query_count": 1, "candidate_source_count": 1, "fetched_source_count": 1, "failed_source_count": 0, "max_sources": 2},
        "search_diagnostics": {"attempted_query_count": 1, "successful_query_count": 1, "failed_query_count": 0,
            "query_results": [{"query": "Infosys official website", "status": "success", "result_count": 1}]},
        "discovered_sources": [{"source_id": "SRC-1", "url": "https://example.com", "source_type": "other_public_source",
            "classification_rationale": "test", "retrieval_status": "fetched"}],
        "fetched_documents": [{"evidence_id": "E-1", "url": "https://example.com", "retrieved_at": "2026-01-01T00:00:00Z"}],
        "failed_sources": [], "execution_metadata": {"execution_id": "TEST-EXEC-1"},
        "stage_trace": [
            {"stage_id": "planning", "execution_status": "completed", "fallback_used": False, "metrics": {"query_count": 1}},
            {"stage_id": "search", "execution_status": "completed", "metrics": {"candidate_count": 1}},
            {"stage_id": "acquisition", "execution_status": "completed", "metrics": {"candidate_count": 1}},
            {"stage_id": "packaging", "execution_status": "completed", "metrics": {"document_count": 1}},
        ],
    }


def test_discovery_evaluator_passes_structurally_valid_output(tmp_path, monkeypatch):
    monkeypatch.setenv("EVALUATION_DB_PATH", str(tmp_path / "eval.db"))
    result = evaluate_discovery_output(sample_output())
    assert result["status"] == "passed"
    assert result["score"] == 100
    assert result["evaluation_id"]
    assert get_evaluation(result["evaluation_id"])["execution_id"] == "TEST-EXEC-1"


def test_zero_candidates_marks_dependent_checks_not_applicable():
    output = sample_output()
    output["discovered_sources"] = []
    output["fetched_documents"] = []
    output["failed_sources"] = []
    result = evaluate_discovery_output(output, persist=False)
    statuses = {item["check_id"]: item["status"] for item in result["checks"]}
    assert statuses["discovery_coverage"] == "failed"
    assert statuses["candidate_metadata"] == "not_applicable"
    assert statuses["authority_signals"] == "not_applicable"
    assert statuses["acquisition_outcomes"] == "not_applicable"
    assert statuses["evidence_provenance"] == "not_applicable"


def test_stage_evaluations_expose_fallback_and_zero_results():
    output = sample_output()
    output["stage_trace"][0]["fallback_used"] = True
    output["stage_trace"][0]["execution_status"] = "fallback_used"
    output["stage_trace"][1]["metrics"]["candidate_count"] = 0
    result = evaluate_discovery_output(output, persist=False)
    stages = {item["stage_id"]: item["quality_evaluation"]["status"] for item in result["stage_evaluations"]}
    assert stages["planning"] == "degraded"
    assert stages["search"] == "failed"


def test_discovery_evaluator_fails_when_search_provider_has_no_success():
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
    check = next(c for c in result["checks"] if c["check_id"] == "evidence_provenance")
    assert check["status"] == "failed"
