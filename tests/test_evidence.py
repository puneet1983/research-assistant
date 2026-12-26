from server.evidence import register_evidence, validate_research_package


def test_evidence_registration_and_valid_traceability(tmp_path, monkeypatch):
    monkeypatch.setenv("EVIDENCE_DB_PATH", str(tmp_path / "evidence.db"))
    stored = register_evidence(
        source_title="Example paper",
        source_url="https://example.org/paper",
        evidence_text="The study surveyed 500 participants in 2025.",
        published_date="2025-10-01",
    )
    result = validate_research_package("Survey research", [{
        "id": "F1",
        "claim": "The study surveyed 500 participants.",
        "evidence_ids": [stored["evidence_id"]],
        "evidence_quote": "surveyed 500 participants",
    }])
    assert result["validation_status"] == "passed_with_warnings"
    assert result["findings"][0]["status"] == "pass"
    assert result["findings"][0]["resolved_sources"][0]["source_url"] == "https://example.org/paper"


def test_validation_fails_for_missing_evidence_reference(tmp_path, monkeypatch):
    monkeypatch.setenv("EVIDENCE_DB_PATH", str(tmp_path / "evidence.db"))
    result = validate_research_package("Topic", [{
        "id": "F1", "claim": "A claim", "evidence_ids": ["E-DOESNOTEXIST"]
    }])
    assert result["validation_status"] == "failed"
    assert result["findings"][0]["status"] == "fail"


def test_validation_fails_when_quote_not_in_source(tmp_path, monkeypatch):
    monkeypatch.setenv("EVIDENCE_DB_PATH", str(tmp_path / "evidence.db"))
    stored = register_evidence("Title", "https://example.org", "Original source text")
    result = validate_research_package("Topic", [{
        "claim": "A claim", "evidence_ids": [stored["evidence_id"]],
        "evidence_quote": "This quote is absent",
    }])
    assert result["validation_status"] == "failed"
    assert result["findings"][0]["quote_check"] == "failed"
